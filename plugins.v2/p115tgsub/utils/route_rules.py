"""转发消息分流规则：纯函数，无网络、无写盘、无 MoviePilot 依赖。

设计依据来自真实频道转发样本（见 test_route_rules.py 的 golden corpus）：

1. 类型判定只输出 ``tv`` / ``movie`` 二值，用于选择接收根目录；不识别片名、
   不改名、不碰外部整理负责的命名。
2. 文本信号按权重累加，先剥离 URL 与日期再匹配——真实样本里的
   ``https://telegra.ph/风生水起-2026-12-06`` 会让「集数区间」规则误命中日期。
3. 频道模板把集数固定写在标题行（``名称：xxx【6集全】``），因此
   「标题行带年份且全文无集数标记」可作为电影的弱信号。
4. 分享目录名是免费的第二信源：调用方转存前本来就要列顶层，故它只能
   **确认或覆盖**弱文本判定，不能作为额外请求的理由。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
from urllib.parse import parse_qs, urlsplit

# ---------------------------------------------------------------------------
# 链接识别
# ---------------------------------------------------------------------------

#: 115 分享域名（与 clients/p115.py、handlers/manual.py 的校验保持一致）
P115_HOSTS = frozenset({"115.com", "115cdn.com", "anxia.com"})
#: 夸克分享域名
QUARK_HOSTS = frozenset({"pan.quark.cn"})
#: Telegraph 中转页：正文只给中转链接，需二次抓取才能拿到网盘地址
TELEGRAPH_HOSTS = frozenset({"telegra.ph", "telegra.ph"})
#: 已知的资源站但本插件不支持，回复中要点名忽略，避免用户以为已转存
UNSUPPORTED_PLATFORMS: Dict[str, str] = {
    "pan.baidu.com": "百度",
    "eyun.baidu.com": "百度",
    "pan.xunlei.com": "迅雷",
    "www.aliyundrive.com": "阿里云盘",
    "www.alipan.com": "阿里云盘",
    "www.guangyapan.com": "光鸭",
    "www.123pan.com": "123云盘",
    "cloud.189.cn": "天翼云盘",
    "caiyun.139.com": "移动云盘",
}

_URL_RE = re.compile(r"(?:https?://|magnet:\?|ed2k://)[^\s<>\"'，。；;】」]+", re.IGNORECASE)
#: URL 尾部常见标点：真实转发里出现过 ``...?password=mf78#`` 与 ``...2026-12-06)``
_URL_TRAILING = ".,，。；;:：!！?？)]}〉》\"'#】」>"
#: 日期串必须先剔除，否则会被「集数区间」规则当成 ``12-06``
_DATE_RE = re.compile(r"(?:19|20)\d{2}\s*[-/.年]\s*\d{1,2}\s*[-/.月]\s*\d{1,2}\s*日?")
#: 文本里的访问码，用于链接自身不带 pwd/password 参数时兜底
_TEXT_PASSWORD_RE = re.compile(
    r"(?:提取码|访问码|密码|提取密码|passcode|password|pwd)\s*[：:=]?\s*([A-Za-z0-9]{4,16})",
    re.IGNORECASE,
)
_QUARK_SHARE_RE = re.compile(r"/s/([A-Za-z0-9]+)", re.IGNORECASE)
P115_SHARE_RE = _QUARK_SHARE_RE


def clean_url(value: Any) -> str:
    """去掉真实文本里黏在 URL 尾部的标点。"""
    return str(value or "").strip().rstrip(_URL_TRAILING)


def _host_of(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def _match_host(host: str, allowed: Iterable[str]) -> bool:
    return any(host == item or host.endswith(f".{item}") for item in allowed)


def extract_text_password(text: Any) -> str:
    """从正文提取访问码，取第一个命中。"""
    match = _TEXT_PASSWORD_RE.search(str(text or ""))
    return match.group(1) if match else ""


@dataclass(frozen=True)
class ShareLink:
    """一条可投递的分享链接。"""

    platform: str            # p115 / quark / magnet / ed2k
    url: str                 # 已清洗尾部标点，必要时已补上文本访问码
    original_url: str        # 原始形态，仅用于日志脱敏前的比对
    password: str = ""
    password_source: str = ""  # url / text / ""
    share_code: str = ""


@dataclass(frozen=True)
class LinkBundle:
    """一次转发正文里抽出的全部链接。"""

    supported: Tuple[ShareLink, ...] = ()
    unsupported: Tuple[Tuple[str, str], ...] = ()   # (平台名, url)
    telegraph: Tuple[str, ...] = ()
    ignored: int = 0                                # 推广/社交链接等噪声数量

    @property
    def is_empty(self) -> bool:
        return not self.supported and not self.telegraph


def _link_from_url(url: str, original: str, password: str, password_source: str) -> Optional[ShareLink]:
    lowered = url.lower()
    if lowered.startswith("magnet:"):
        query = parse_qs(urlsplit(url).query)
        name = next(iter(query.get("dn", [])), "")
        return ShareLink(platform="magnet", url=url, original_url=original,
                         password="", password_source="",
                         share_code=clean_url(name))
    if lowered.startswith("ed2k:"):
        return ShareLink(platform="ed2k", url=url, original_url=original)
    host = _host_of(url)
    if _match_host(host, QUARK_HOSTS):
        share = _QUARK_SHARE_RE.search(urlsplit(url).path or "")
        if not share:
            return None
        return ShareLink(platform="quark", url=url, original_url=original,
                         password=password, password_source=password_source,
                         share_code=share.group(1))
    if _match_host(host, P115_HOSTS):
        share = P115_SHARE_RE.search(urlsplit(url).path or "")
        if not share:
            return None
        return ShareLink(platform="p115", url=url, original_url=original,
                         password=password, password_source=password_source,
                         share_code=share.group(1))
    return None


def _url_password(url: str, platform: str) -> str:
    """读取链接自带的访问码：夸克 pwd/passcode/code，115 password。"""
    query = parse_qs(urlsplit(url).query)
    keys = ("pwd", "passcode", "code") if platform == "quark" else ("password", "pwd")
    for key in keys:
        values = query.get(key) or []
        if values and str(values[0]).strip():
            return str(values[0]).strip()
    return ""


def _with_password(url: str, platform: str, password: str) -> str:
    """把正文访问码拼进链接。115 只认 ``password`` 查询参数（share_extract_payload）。"""
    if not password or "?" in url.split("#", 1)[0]:
        return url
    key = "pwd" if platform == "quark" else "password"
    fragment = ""
    if "#" in url:
        url, fragment = url.split("#", 1)
        fragment = f"#{fragment}"
    return f"{url}?{key}={password}{fragment}"


def extract_links(text: Any) -> LinkBundle:
    """抽取正文里的全部链接，按是否可投递分桶。

    真实样本里同一条帖子会同时出现夸克、百度、迅雷、光鸭和五六个推广链接，
    因此这里不做「全有或全无」校验，只做分类：可投递的进 supported，
    已知资源站进 unsupported（供回复点名），Telegraph 单独一桶待二跳。
    """
    raw_text = str(text or "")
    # 访问码只在剥离 URL 后的正文里找：真实样本里同一条帖会同时出现
    # ``夸克：…/s/xxx`` 与 ``百度：…/s/yyy?pwd=Yu88``，不剥离就会把百度的
    # 访问码错安到夸克链头上，导致转存失败。
    text_password = extract_text_password(strip_noise(raw_text))
    supported: List[ShareLink] = []
    unsupported: List[Tuple[str, str]] = []
    telegraph: List[str] = []
    ignored = 0
    seen = set()

    for match in _URL_RE.finditer(raw_text):
        evaluated = clean_url(match.group(0))
        if not evaluated or evaluated.lower() in seen:
            continue
        seen.add(evaluated.lower())
        host = _host_of(evaluated)
        if evaluated.lower().startswith(("magnet:", "ed2k:")):
            link = _link_from_url(evaluated, evaluated, "", "")
            if link:
                supported.append(link)
            continue
        if _match_host(host, TELEGRAPH_HOSTS):
            telegraph.append(evaluated)
            continue
        platform_name = next(
            (name for domain, name in UNSUPPORTED_PLATFORMS.items() if _match_host(host, (domain,))),
            "",
        )
        if platform_name:
            unsupported.append((platform_name, evaluated))
            continue
        link = _link_from_url(evaluated, evaluated, "", "")
        if not link:
            ignored += 1
            continue
        password = _url_password(evaluated, link.platform)
        source = "url" if password else ""
        final_url = evaluated
        if not password and text_password:
            password = text_password
            source = "text"
            final_url = _with_password(evaluated, link.platform, password)
        supported.append(_link_from_url(final_url, evaluated, password, source) or link)

    return LinkBundle(
        supported=tuple(supported),
        unsupported=tuple(unsupported),
        telegraph=tuple(telegraph),
        ignored=ignored,
    )


def supported_platforms(links: Iterable[ShareLink]) -> Tuple[str, ...]:
    """返回去重后的平台顺序，用于回复展示。"""
    order: List[str] = []
    for link in links:
        if link.platform not in order:
            order.append(link.platform)
    return tuple(order)


# ---------------------------------------------------------------------------
# 类型判定
# ---------------------------------------------------------------------------

TV = "tv"
MOVIE = "movie"

#: 强/弱文本信号：(正则, 名称, 权重)。权重 2 及以上视为可独立定案。
#: 这些信号允许出现在正文任意位置（频道模板会把 ``更新至 S01E12``、``#剧集`` 写在正文里）。
TV_TEXT_SIGNALS: Tuple[Tuple[str, str, int], ...] = (
    (r"S\d{1,2}[ \t]*[Ee][ \t]*\d{1,3}", "SxxExx", 3),
    (r"第[ \t]*\d+[ \t]*[集话話]", "第N集", 3),
    (r"全[ \t]*\d+[ \t]*集", "全N集", 3),
    (r"\d+[ \t]*集全", "N集全", 3),
    # "S01E01-E08" / "E01-E12" / "EP01-EP12"
    (r"(?:[Ss]\d{1,2}[ \t]*)?[Ee][Pp]?[ \t]*\d{1,3}[ \t]*-[ \t]*(?:[Ee][Pp]?[ \t]*)?\d{1,3}(?!\d)", "E区间", 2),
    (r"S\d{1,2}(?!\d)", "S0N", 2),
    (r"第[一二三四五六七八九十\d]+[ \t]*季", "第N季", 2),
    (r"Season[ \t]*\d", "SeasonN", 2),
    (r"更新至", "更新至", 2),
    (r"#(?:剧集|电视剧|影集|动漫|综艺|短剧|纪录片集)", "#剧集类标签", 2),
)
#: emoji 只能看标题行：频道尾部的推广按钮固定带 ``📺 点击投稿`` / ``🎬 进入频道``，
#: 在全文里搜 📺 会把每一条电影都误判成剧集（真实样本 泥面人 就是这样）。
TV_TITLE_SIGNALS: Tuple[Tuple[str, str, int], ...] = (
    (r"📺", "📺", 1),
)
#: 集数区间必须收在行尾（或紧跟「集」），否则 ``10-12bit``、``30-60fps`` 会误命中
TV_INTERVAL_SIGNAL = (
    r"(?<![\d.])\d{1,3}[ \t]*-[ \t]*\d{1,3}[ \t]*(?:集|话)?[ \t]*$",
    "集数区间",
    1,
)
MOVIE_TEXT_SIGNALS: Tuple[Tuple[str, str, int], ...] = (
    (r"#(?:电影|影片|纪录片)", "#电影类标签", 2),
)
#: 同 📺：只看标题行
MOVIE_TITLE_SIGNALS: Tuple[Tuple[str, str, int], ...] = (
    (r"🎥", "🎥", 1),
)
#: 标题行里的年份；缺少集数标记时作为电影的弱信号
_YEAR_RE = re.compile(r"(?:19|20)\d{2}")
#: Telegraph 中转页里的 TMDB 链接：/tv/ 与 /movie/ 是最硬的类型信号
_TMDB_KIND_RE = re.compile(r"themoviedb\.org/(tv|movie)/\d+", re.IGNORECASE)
_TITLE_PREFIX_RE = re.compile(r"^(?:名称|片名|剧名|资源名称)[ \t]*[：:][ \t]*")
#: 展示用标题：去掉 emoji 与修饰符号，保留可读文本
_DISPLAY_DROP_RE = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u2B00-\u2BFF]")
_DISPLAY_SPLIT_RE = re.compile(r"[【\[（(｜|]")
_COMMAND_PREFIX_RE = re.compile(r"^\s*/\S+\s+")
_MAGNET_DN_RE = re.compile(r"[?&]dn=([^&\s]+)", re.IGNORECASE)
STRONG_SCORE = 2

VIDEO_EXTENSIONS = frozenset({".mkv", ".mp4", ".avi", ".ts", ".m2ts", ".rmvb", ".wmv", ".flv", ".mov"})
SHARE_TV_SIGNALS: Tuple[Tuple[str, str, int], ...] = (
    (r"S\d{1,2}[ \t]*[Ee][ \t]*\d{1,3}", "目录含SxxExx", 3),
    (r"第[ \t]*\d+[ \t]*[集话話]", "目录含第N集", 3),
    (r"全[ \t]*\d+[ \t]*集", "目录含全N集", 3),
    (r"\d+[ \t]*集全", "目录含N集全", 3),
    (r"S\d{1,2}(?!\d)", "目录含S0N", 2),
    (r"Season[ \t]*\d", "目录含SeasonN", 2),
    (r"第[一二三四五六七八九十\d]+[ \t]*季", "目录含第N季", 2),
)
_EPISODE_TAIL_RE = re.compile(r"[Ee][Pp]?[ \t]*\d{1,3}(?!\d)")


@dataclass(frozen=True)
class Verdict:
    """单一信源的判定结果。"""

    kind: Optional[str] = None
    score: int = 0
    signals: Tuple[str, ...] = ()

    @property
    def decided(self) -> bool:
        return bool(self.kind)

    @property
    def strong(self) -> bool:
        return bool(self.kind) and self.score >= STRONG_SCORE


EMPTY_VERDICT = Verdict()


def strip_noise(text: Any) -> str:
    """剥离 URL 与日期串，供类型正则匹配。

    真实样本 ``📎 查看资源(https://telegra.ph/风生水起-2026-12-06)`` 里，
    日期 ``12-06`` 会被集数区间规则命中，必须先剔除。
    """
    value = _URL_RE.sub(" ", str(text or ""))
    value = _DATE_RE.sub(" ", value)
    return value


def title_line(text: Any) -> str:
    """取标题行（首个非空行），去掉 ``名称：`` 一类前缀。"""
    for line in str(text or "").split("\n"):
        stripped = line.strip()
        if stripped:
            return _TITLE_PREFIX_RE.sub("", stripped)
    return ""


def _collect(body: str, signals: Sequence[Tuple[str, str, int]], flags: int = 0) -> List[Tuple[str, int]]:
    hits: List[Tuple[str, int]] = []
    for pattern, name, weight in signals:
        if re.search(pattern, body, flags):
            hits.append((name, weight))
    return hits


def classify_text(text: Any) -> Verdict:
    """按正文判定 tv/movie；文本无信号时返回空判定。"""
    body = strip_noise(text)
    title = strip_noise(title_line(text))

    tv_hits = _collect(body, TV_TEXT_SIGNALS)
    tv_hits += _collect(body, (TV_INTERVAL_SIGNAL,), re.MULTILINE)
    tv_hits += _collect(title, TV_TITLE_SIGNALS)
    movie_hits = _collect(body, MOVIE_TEXT_SIGNALS)
    movie_hits += _collect(title, MOVIE_TITLE_SIGNALS)

    tv_score = sum(weight for _, weight in tv_hits)
    movie_score = sum(weight for _, weight in movie_hits)

    # 标题行带年份且全文没有集数信号 → 电影弱信号。
    # 频道模板把集数固定写在标题行（名称：xxx【6集全】），不写集数基本就是单片。
    # 必须要求 tv_score 为 0：否则「集数区间」这类 1 分弱信号会和本规则打平，
    # 把一条真实的区间帖判成未定。
    if not tv_score and _YEAR_RE.search(title) and not _collect(title, TV_TEXT_SIGNALS):
        movie_hits = movie_hits + [("标题行年份且无集数", 1)]
        movie_score += 1

    if tv_score > movie_score:
        return Verdict(TV, tv_score, tuple(name for name, _ in tv_hits))
    if movie_score > tv_score:
        return Verdict(MOVIE, movie_score, tuple(name for name, _ in movie_hits))
    return Verdict(None, tv_score, tuple(name for name, _ in [*tv_hits, *movie_hits]))


def classify_share_names(names: Sequence[str]) -> Verdict:
    """按分享顶层名字判定；信息不足时返回空判定。

    调用方在转存前本来就要列一次分享顶层，因此这里不产生额外请求。
    """
    cleaned = [str(name or "").strip() for name in names or () if str(name or "").strip()]
    if not cleaned:
        return EMPTY_VERDICT

    hits: List[Tuple[str, int]] = []
    for pattern, name, weight in SHARE_TV_SIGNALS:
        if any(re.search(pattern, item) for item in cleaned):
            hits.append((name, weight))
    tv_score = sum(weight for _, weight in hits)
    if tv_score >= STRONG_SCORE:
        return Verdict(TV, tv_score, tuple(name for name, _ in hits))

    videos = [item for item in cleaned if any(item.lower().endswith(ext) for ext in VIDEO_EXTENSIONS)]
    if videos and not hits:
        if len(videos) == 1:
            return Verdict(MOVIE, 1, ("顶层单个视频且无集号",))
        # 多个视频但没有集号：多版本单片
        if not any(_EPISODE_TAIL_RE.search(item) for item in videos):
            return Verdict(MOVIE, 1, ("顶层多个视频且无集号",))
        return Verdict(TV, 2, ("顶层多集视频",))
    return Verdict(None, tv_score, tuple(name for name, _ in hits))


@dataclass(frozen=True)
class RouteDecision:
    """分流结果。

    :param kind: ``tv`` / ``movie`` / ``None``（未定）
    :param confidence: ``strong`` / ``weak`` / ``none`` / ``default``
    :param source: ``text`` / ``share`` / ``default`` / ``undetermined``
    :param reasons: 判定依据，直接用于回复文案
    """

    kind: Optional[str] = None
    confidence: str = "none"
    source: str = "undetermined"
    reasons: Tuple[str, ...] = ()

    @property
    def decided(self) -> bool:
        return self.kind in (TV, MOVIE)

    @property
    def strong(self) -> bool:
        """强判定：不再参考分享结构，也不预留被结构推翻的余地。"""
        return self.confidence == "strong"


def decide(text: Any, share_names: Sequence[str] = (), default_kind: Optional[str] = None,
           strong_hint: Optional[str] = None) -> RouteDecision:
    """综合正文、分享结构与外部强提示给出最终分流。

    优先级：外部强提示（TMDB）→ 强文本信号 → 强分享信号 → 弱文本信号 →
    弱分享信号 → 默认值。弱文本判定允许被分享结构覆盖（例如标题行漏写集数的剧）。

    :param strong_hint: 已知的强制类型（如 Telegraph 页的 TMDB /tv/、/movie/）
    """
    if strong_hint in (TV, MOVIE):
        return RouteDecision(strong_hint, "strong", "tmdb", ("TMDB 类型",))

    text_verdict = classify_text(text)
    if text_verdict.strong:
        return RouteDecision(text_verdict.kind, "strong", "text", text_verdict.signals)

    share_verdict = classify_share_names(share_names)
    if share_verdict.strong:
        return RouteDecision(share_verdict.kind, "strong", "share", share_verdict.signals)

    if text_verdict.decided:
        return RouteDecision(text_verdict.kind, "weak", "text", text_verdict.signals)
    if share_verdict.decided:
        return RouteDecision(share_verdict.kind, "weak", "share", share_verdict.signals)
    if default_kind in (TV, MOVIE):
        return RouteDecision(default_kind, "default", "default", ("未识别，使用默认接收目录",))
    return RouteDecision(None, "none", "undetermined", ("未识别到类型信号",))


def tmdb_kind_hint(text: Any) -> Optional[str]:
    """从正文里找 TMDB 链接并返回类型；未出现返回 None。

    Lsp115 一类频道的正文只给 Telegraph 中转页，中转页里带着
    ``themoviedb.org/tv/339341``，这是比任何文案正则都硬的类型信源。
    """
    match = _TMDB_KIND_RE.search(str(text or ""))
    if not match:
        return None
    return TV if match.group(1).lower() == "tv" else MOVIE


def title_year(text: Any) -> str:
    """取标题行里的年份（用于 TMDB 校验与目录命名）。"""
    match = _YEAR_RE.search(title_line(text))
    if match:
        return match.group(0)
    match = _YEAR_RE.search(str(text or ""))
    return match.group(0) if match else ""


def display_title(text: Any, limit: int = 48) -> str:
    """取一个适合在回复里展示的简短标题，不改名、不承担识别职责。"""
    raw = str(text or "")
    value = _COMMAND_PREFIX_RE.sub("", title_line(raw))
    value = _DISPLAY_DROP_RE.sub("", value)
    value = _URL_RE.sub(" ", value)
    value = _DISPLAY_SPLIT_RE.split(value, 1)[0]
    value = " ".join(value.split()).strip(" -–—:：/")
    if not value:
        # 首行只有链接时（裸链接转发），用磁力的 dn 取名，否则交给调用方呉默认名。
        match = _MAGNET_DN_RE.search(raw)
        if match:
            from urllib.parse import unquote
            value = unquote(match.group(1))
            value = _URL_RE.sub(" ", value)
            value = " ".join(value.split()).strip(" -–—:：/")
    return value[:limit].strip()


def kind_label(kind: Optional[str]) -> str:
    """回复文案用的中文类型名。"""
    return {TV: "剧集", MOVIE: "电影"}.get(kind or "", "未识别")


def platform_label(platform: str) -> str:
    """回复文案用的中文平台名。"""
    return {"p115": "115", "quark": "夸克", "magnet": "磁力", "ed2k": "ED2K"}.get(platform, platform)
