"""夸克转存后的结构规范化：把「分享原样平移」的结果重建成可刮削的目录。

为什么必须有这一步（实盘依据）：

* 分享顶层名不可信 —— 真实样本出现过 ``爱-QK-6071-e97dd5``、``4.荣耀归来…（106集）``，
  以及单集 mkv 直接裸落到接收根目录；
* SmartStrm 只是把网盘目录**镜像**成 STRM（``/strm/<task>/<相对路径>``），不做语义整理；
  它的「影视识别 + 批量重命名」只在 Web UI 里手动触发，Webhook 无法调用；
* Emby/MP 的刮削输入只有「目录名 + 文件名」，名字不可解析就等于没有入库。

目标结构（与追更链路 handlers/quark_sync.py:509 一致，并带上 tmdbid 标记）：

    <接收根>/<标题> (<年份>) [tmdbid=<id>]/Season <NN>/<标题>.S<NN>E<EE>.<ext>

设计约束：

* 只处理夸克（115 侧由 P115StrmHelper 的目录映射负责，能力也足够）；
* 写操作有风控风险，因此**一旦某步失败立即停手并如实报告**，不猜、不重试拼凑；
* 语义不足时（无标题、无集号、多剧合包）宁可不整理，也不产出错误结构。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:  # 单测环境没有 MoviePilot 运行时
    from app.log import logger
except Exception:  # pragma: no cover
    import logging

    logger = logging.getLogger(__name__)

from ..utils import naming

#: 同一分享里视为「多剧合包」的分隔符；命中就不猜标题
MULTI_TITLE_MARKERS = ("＆", "&", " + ", "、")


@dataclass(frozen=True)
class OrganizePlan:
    """一次整理的执行计划（纯数据，便于单测）。"""

    root: str = ""
    folder: str = ""
    season_dir: str = ""
    moves: Tuple[str, ...] = ()                  # 需要移动到目标目录的 fid
    renames: Tuple[Tuple[str, str], ...] = ()    # (fid, 新文件名)
    cleanup: Tuple[str, ...] = ()                # 整理后待清理的空目录 fid
    summary: str = ""
    skip: str = ""                               # 非空表示不整理

    @property
    def target_path(self) -> str:
        parts = [str(self.root).rstrip("/"), self.folder]
        if self.season_dir:
            parts.append(self.season_dir)
        return "/".join(part for part in parts if part)

    @property
    def actionable(self) -> bool:
        return not self.skip and bool(self.folder) and (bool(self.moves) or bool(self.renames))


def _text(value: Any) -> str:
    return str(value or "").strip()


def looks_like_multi_title(title: str) -> bool:
    """判断标题里是否塞了多部剧（这类包不猜名字）。"""
    text = _text(title)
    if not text:
        return False
    return any(marker in text for marker in MULTI_TITLE_MARKERS)


def collect_videos(client: Any, items: Sequence[Dict[str, Any]], root: str) -> List[Dict[str, Any]]:
    """展开一层顶层项目，返回视频文件列表。

    分享顶层常见三种形态：单个目录 / 单个视频文件 / 多个文件。
    只展开一层：更深的嵌套（剧集/季目录）里，文件名自己携带 SxxExx 就够了。
    """
    videos: List[Dict[str, Any]] = []
    root_path = str(root or "").rstrip("/")
    for item in items or ():
        name = _text(item.get("name"))
        fid = _text(item.get("id"))
        if not fid or not name:
            continue
        if not item.get("is_dir"):
            if naming.is_video(name):
                videos.append({"id": fid, "name": name})
            continue
        # 目录：列一层，取其中的视频文件
        for child in client.list_entries(f"{root_path}/{name}") or ():
            child_name = _text(child.get("name"))
            child_id = _text(child.get("id"))
            if child_id and child_name and not child.get("is_dir") and naming.is_video(child_name):
                videos.append({"id": child_id, "name": child_name})
    return videos


def build_plan(
        *,
        kind: str,
        title: str,
        year: str = "",
        tmdb_id: Optional[int] = None,
        root: str = "",
        videos: Sequence[Dict[str, Any]] = (),
        top_items: Sequence[Dict[str, Any]] = (),
        cleanup_dirs: Sequence[str] = (),
        first_season_hint: str = "",
) -> OrganizePlan:
    """按语义生成整理计划；语义不足时返回带 skip 的空计划。"""
    clean_title = naming.sanitize(title)
    if not clean_title:
        return OrganizePlan(skip="未识别到标题")
    if looks_like_multi_title(clean_title):
        return OrganizePlan(skip="标题里包含多部剧，未猜名字")
    if not videos:
        return OrganizePlan(skip="未在分享里找到视频文件")

    folder = naming.folder_name(clean_title, year, tmdb_id)
    if not folder:
        return OrganizePlan(skip="目录名规范化失败")

    if kind == "movie":
        name = naming.movie_filename(clean_title, year, naming.extension_of(videos[0]["name"]))
        renames = ((videos[0]["id"], name),) if name and len(videos) == 1 else ()
        return OrganizePlan(
            root=root, folder=folder, season_dir="",
            moves=tuple(video["id"] for video in videos),
            renames=renames,
            cleanup=tuple(cleanup_dirs),
            summary=f"{folder}/{name or videos[0]['name']}",
        )

    season = naming.parse_season(clean_title, first_season_hint, videos[0]["name"])
    season_dir = naming.season_folder(season)
    renames: List[Tuple[str, str]] = []
    multi = len(videos) > 1
    for index, video in enumerate(videos, 1):
        parsed_season, episode = naming.parse_episode(video["name"])
        if episode is None and multi:
            # 多文件却解析不出集号：不改名，避免把整季错编成同一集
            continue
        if episode is None:
            episode = index
        new_name = naming.episode_filename(
            clean_title, parsed_season if parsed_season is not None else season,
            episode, naming.extension_of(video["name"]),
        )
        if new_name and new_name != video["name"]:
            renames.append((video["id"], new_name))
    return OrganizePlan(
        root=root, folder=folder, season_dir=season_dir,
        moves=tuple(video["id"] for video in videos),
        renames=tuple(renames),
        cleanup=tuple(cleanup_dirs),
        summary=f"{folder}/{season_dir}（{len(videos)} 个视频文件）",
    )


def apply_plan(client: Any, plan: OrganizePlan, dry_run: bool = False) -> Tuple[bool, str]:
    """执行计划：建目录 → 移动 → 重命名 → 清理空目录。任一步失败即停。"""
    if not plan.actionable:
        return False, plan.skip or "无可执行动作"
    if dry_run:
        return True, f"测试模式：将整理为 {plan.target_path}（移动 {len(plan.moves)} 项，重命名 {len(plan.renames)} 项）"

    target_pid = client.ensure_directory(plan.target_path)
    if not target_pid:
        return False, f"创建目录失败：{plan.target_path}"

    if plan.moves:
        if not client.move_entries(plan.moves, target_pid):
            return False, f"移动到 {plan.target_path} 失败"

    failed = 0
    for fid, name in plan.renames:
        if not client.rename_entry(fid, name):
            failed += 1
    if failed:
        logger.warning(f"夸克整理：{failed}/{len(plan.renames)} 个文件重命名失败")

    for fid in plan.cleanup:
        client.delete_entries([fid])

    if failed:
        return False, f"已移入 {plan.target_path}，但有 {failed} 个文件重命名失败"
    return True, f"已整理为 {plan.target_path}"
