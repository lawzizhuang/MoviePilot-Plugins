"""转发自动分流：把一条 Telegram 正文转成投递计划，并复用既有手动接收流程。

设计约束（全部来自真实转发样本与 MoviePilot 源码验证）：

* 只决定「哪个网盘链路 + 哪个接收根目录」，**不识别片名、不改名**；
  媒体身份的最终判定仍由外部整理负责。
* 一条帖子可能同时含夸克、百度、迅雷、光鸭和若干推广链接，因此先分桶再投递，
  不支持的平台必须在回复里点名，避免用户以为已经转存。
* Lsp115 一类频道正文只有 Telegraph 中转页，需要二跳；中转页里的
  ``themoviedb.org/tv|movie`` 是最硬的类型信号。
* 批量转发会在几百毫秒内并发到达，因此调用方必须串行排队；本模块只负责单条执行。
"""
from __future__ import annotations

import queue
import re
import threading
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from ..utils import route_rules
from .manual_batch import run_batch

#: 成人内容不参与自动分流，仍由 /18 显式入口处理
DEFAULT_DENY_KEYWORDS: Tuple[str, ...] = (
    "成人", "无码", "破解直播", "探花", "国产自拍", "里番", "H漫", "成人动画",
)


@dataclass(frozen=True)
class AutoRouteSettings:
    """自动分流的全部可调项；全部来自插件配置，无隐式默认路径。"""

    tv_root: str = ""
    movie_root: str = ""
    quark_tv_root: str = ""
    quark_movie_root: str = ""
    dry_run: bool = True
    max_links: int = 3
    max_top_items: int = 20
    batch_size: int = 10
    default_kind: Optional[str] = None
    deny_keywords: Tuple[str, ...] = DEFAULT_DENY_KEYWORDS
    max_telegraph: int = 2

    def roots_for(self, source: str) -> Dict[str, str]:
        """按 115/夸克 两条链路返回 {kind: 接收根目录}。"""
        if source == "quark":
            return {route_rules.TV: self.quark_tv_root, route_rules.MOVIE: self.quark_movie_root}
        return {route_rules.TV: self.tv_root, route_rules.MOVIE: self.movie_root}

    def missing_paths(self, source: str) -> List[str]:
        """返回该链路里未配置的接收目录。"""
        roots = self.roots_for(source)
        return [route_rules.kind_label(kind) for kind, root in roots.items() if not str(root or "").startswith("/")]


@dataclass(frozen=True)
class RouteOutcome:
    """一条链接的处理结果，直接用于回复文案。"""

    ok: bool
    kind: Optional[str]
    platform: str
    report: str

    @property
    def kind_text(self) -> str:
        return route_rules.kind_label(self.kind)

    @property
    def platform_text(self) -> str:
        return route_rules.platform_label(self.platform)


@dataclass(frozen=True)
class RouteResult:
    """一条转发消息的完整结果。"""

    title: str
    decision: route_rules.RouteDecision
    outcomes: Tuple[RouteOutcome, ...] = ()
    ignored_platforms: Tuple[str, ...] = ()
    telegraph_used: int = 0
    message: str = ""          # 直接可回给用户的整段文案；空串表示保持静默
    #: 成功转存的目标 (平台, 类型, 实际写入目录)，供调用方决定是否触发 STRM 后处理
    strm_targets: Tuple[Tuple[str, str, str], ...] = ()

    @property
    def handled(self) -> bool:
        return bool(self.outcomes)


def _merge_bundle(base: route_rules.LinkBundle, extra: route_rules.LinkBundle) -> route_rules.LinkBundle:
    """合并中转页里抽出的链接，保留首跳的不支持平台提示。"""
    supported = list(base.supported)
    seen = {(link.platform, link.share_code) for link in supported}
    for link in extra.supported:
        key = (link.platform, link.share_code)
        if key in seen:
            continue
        seen.add(key)
        supported.append(link)
    return route_rules.LinkBundle(
        supported=tuple(supported),
        unsupported=base.unsupported + extra.unsupported,
        telegraph=base.telegraph,
        ignored=base.ignored + extra.ignored,
    )


def _denied(text: str, keywords: Sequence[str]) -> bool:
    lowered = str(text or "").lower()
    return any(keyword and keyword.lower() in lowered for keyword in keywords)


def _strip_report_prefix(report: Any) -> str:
    """run_batch 的单条报告形如「第1条：…」，自动分流下序号没有意义。"""
    lines = [re.sub(r"^第\d+条：", "", line) for line in str(report or "").split("\n")]
    return "\n".join(line for line in lines if line.strip())


def _compose(result_title: str, decision: route_rules.RouteDecision,
             outcomes: Sequence[RouteOutcome], ignored: Sequence[str]) -> str:
    if not outcomes:
        return ""
    lines = [f"《{result_title or '未命名'}》 → {route_rules.kind_label(decision.kind)}"
             + ("（未识别，按默认目录）" if decision.confidence == "default" else "")]
    if decision.reasons:
        lines.append("判定依据：" + "/".join(decision.reasons))
    for outcome in outcomes:
        lines.append(f"{outcome.platform_text}链路：{_strip_report_prefix(outcome.report)}")
    if ignored:
        lines.append("已忽略不支持的平台：" + "/".join(dict.fromkeys(ignored)))
    if decision.confidence in ("weak", "default", "none"):
        # 弱判定必须自曝：用户看到的是“依据”，而不是被当成确定结果。
        lines.append("判定不确定，如有误请用 /tv /qtv /qmovie 重新指定")
    return "\n".join(lines)


@dataclass
class AutoRouteJob:
    """队列里的一条待处理转发。"""

    text: str
    userid: str = ""
    channel: Any = None
    chat_id: str = ""
    received_at: float = 0.0


class AutoRouteQueue:
    """串行队列：批量转发会在几百毫秒内并发到达。

    真实样本中一次多选转发 6 条，时间戳相距 235ms，MoviePilot 会并行投递；
    若照搬手动命令的互斥锁，结果是 1 条成功、5 条被拒。串行排队既避免
    夸克风控与 115 熔断，也能保证每条都有结果。
    """

    def __init__(self, handler: Callable[[AutoRouteJob], None], max_pending: int = 30) -> None:
        self._handler = handler
        self._max_pending = max(1, int(max_pending or 1))
        self._queue: "queue.Queue[Optional[AutoRouteJob]]" = queue.Queue(maxsize=self._max_pending)
        self._thread: Optional[threading.Thread] = None
        self._state_lock = threading.Lock()
        self._pending = 0

    @property
    def pending(self) -> int:
        with self._state_lock:
            return self._pending

    def start(self) -> None:
        """首次提交时惰性启动，避免插件未启用时留下空转线程。"""
        with self._state_lock:
            if self._thread and self._thread.is_alive():
                return
            self._thread = threading.Thread(target=self._loop, name="P115AutoRoute", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        with self._state_lock:
            thread = self._thread
            self._thread = None
        if thread and thread.is_alive():
            try:
                self._queue.put_nowait(None)
            except queue.Full:
                pass

    def submit(self, job: AutoRouteJob) -> Tuple[bool, int]:
        """入队；返回 (是否接受, 当前待处理条数)。"""
        self.start()
        with self._state_lock:
            if self._pending >= self._max_pending:
                return False, self._pending
            self._pending += 1
        try:
            self._queue.put_nowait(job)
        except queue.Full:
            with self._state_lock:
                self._pending -= 1
            return False, self.pending
        return True, self.pending

    def _loop(self) -> None:
        while True:
            job = self._queue.get()
            try:
                if job is None:
                    return
                try:
                    self._handler(job)
                except Exception:  # noqa: BLE001 - 单条失败不能拖死队列
                    pass
            finally:
                with self._state_lock:
                    self._pending = max(0, self._pending - 1)
                self._queue.task_done()


def route_message(
        text: Any,
        *,
        settings: AutoRouteSettings,
        manager: Any = None,
        quark: Any = None,
        load: Optional[Callable[[str], Any]] = None,
        save: Optional[Callable[[str, Any], Any]] = None,
        telegraph_fetch: Optional[Callable[[str], str]] = None,
        organizer: Optional[Callable[..., str]] = None,
) -> RouteResult:
    """处理一条转发正文；纯编排，任何异常都交给调用方兜底。

    :param text: MoviePilot UserMessage 事件里的正文（链接已被嵌入）
    :param settings: 分流配置
    :param manager: 115 客户端管理器
    :param quark: 夸克客户端
    :param load/save: 插件 save_data/get_data 兼容的去重存储读写
    :param telegraph_fetch: Telegraph 中转页抓取函数，返回正文文本
    """
    raw_text = str(text or "")
    title = route_rules.display_title(raw_text)

    if _denied(raw_text, settings.deny_keywords):
        return RouteResult(title, route_rules.RouteDecision(None, "none", "denied", ("命中成人内容关键词",)),
                           message="疑似成人内容，自动分流已跳过；如需转存请使用 /18 显式入口。")

    bundle = route_rules.extract_links(raw_text)
    fetched: List[str] = []
    if not bundle.supported and bundle.telegraph and telegraph_fetch and settings.max_telegraph > 0:
        for url in bundle.telegraph[: settings.max_telegraph]:
            try:
                page = telegraph_fetch(url)
            except Exception:
                page = ""
            if not page:
                continue
            fetched.append(page)
            bundle = _merge_bundle(bundle, route_rules.extract_links(page))

    joined = "\n".join([raw_text, *fetched])
    hint = route_rules.tmdb_kind_hint(joined)
    decision = route_rules.decide(joined, (), settings.default_kind, hint)
    if not title and bundle.supported:
        # 裸链接转发时首行没有可读标题，用分享码占位，避免回复信息量过低。
        title = bundle.supported[0].share_code or ""

    if not bundle.supported:
        ignored = tuple(dict.fromkeys(name for name, _ in bundle.unsupported))
        if not ignored:
            # 与本插件无关的闲聊或纯推广消息：保持静默，不打扰用户。
            return RouteResult(title, decision, telegraph_used=len(fetched))
        return RouteResult(
            title, decision, ignored_platforms=ignored, telegraph_used=len(fetched),
            message="识别到 " + "/".join(ignored) + " 链接，本插件只支持 115 与夸克；未执行任何转存。",
        )

    initial_kind = decision.kind or settings.default_kind or route_rules.TV

    def _resolver(names: Sequence[str]) -> Optional[str]:
        # 强判定已经定案，不再让分享结构推翻它。
        if decision.strong:
            return decision.kind
        return route_rules.decide(joined, names, settings.default_kind, hint).kind

    outcomes: List[RouteOutcome] = []
    strm_targets: List[Tuple[str, str, str]] = []
    missing_reported: List[str] = []
    for link in bundle.supported[: max(1, settings.max_links)]:
        source = "quark" if link.platform == "quark" else "p115"
        client = quark if source == "quark" else manager
        roots = settings.roots_for(source)
        if client is None:
            outcomes.append(RouteOutcome(False, initial_kind, link.platform, f"{link.platform} 链路未启用"))
            continue
        missing = settings.missing_paths(source)
        if missing:
            if source not in missing_reported:
                missing_reported.append(source)
            outcomes.append(RouteOutcome(False, initial_kind, link.platform,
                                         f"接收目录未配置（{'/'.join(missing)}），未执行转存"))
            continue
        def _collect(savepath: str) -> None:
            # 只有真正写入成功才会被调用；测试模式不会走到这里。
            if savepath:
                strm_targets.append((source, initial_kind, savepath))

        try:
            report = run_batch(
                client, [link.url], initial_kind, roots[initial_kind],
                settings.dry_run, settings.max_top_items, settings.batch_size,
                load, save,
                source=source,
                kind_resolver=_resolver if not decision.strong else None,
                roots=roots,
                transferred_cb=_collect if not settings.dry_run else None,
                organizer=organizer if not settings.dry_run else None,
            )
            outcomes.append(RouteOutcome(True, initial_kind, link.platform, report))
        except Exception as exc:  # noqa: BLE001 - 回复文案必须可读，不能抛栈给事件总线
            reason = str(exc) if exc.__class__.__name__ == "ManualInputError" else exc.__class__.__name__
            outcomes.append(RouteOutcome(False, initial_kind, link.platform, f"未执行：{reason}"))

    ignored = tuple(dict.fromkeys(name for name, _ in bundle.unsupported))
    return RouteResult(
        title, decision, outcomes=tuple(outcomes), ignored_platforms=ignored,
        telegraph_used=len(fetched), strm_targets=tuple(strm_targets),
        message=_compose(title, decision, outcomes, ignored),
    )
