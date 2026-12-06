"""接收内容的命名规范化：纯函数，无网络、无 MoviePilot 依赖。

分流链路把分享顶层「原样平移」进接收目录，而分享顶层名不可信：
真实样本里出现过 ``爱-QK-6071-e97dd5``（纯编号）、
``4.荣耀归来…（106集）``（序号前缀 + 集数括注）、
以及单集 mkv 直接裸落到接收根目录。Emby/MP 的刮削输入只有
「目录名 + 文件名」，这类名字必然刮不到，因此需要按转发正文的语义重建结构：

    <接收根>/<标题> (<年份>) [tmdbid=<id>]/Season <NN>/<标题>.S<NN>E<EE>.<ext>

参考实现：追更链路早已在做同样的事（handlers/quark_sync.py:509），
SmartStrm 的「影视识别」也是同一目标，但它只在 Web UI 里手动触发、无法通过
Webhook 调用，所以分流链路必须自己完成这一步。
"""
from __future__ import annotations

import re
from typing import Optional, Tuple

#: 视为视频的扩展名（与 SmartStrm 默认 media_ext 对齐）
VIDEO_EXTENSIONS = frozenset({
    ".mp4", ".mkv", ".ts", ".iso", ".rmvb", ".avi", ".mov", ".mpeg", ".mpg",
    ".wmv", ".3gp", ".asf", ".m4v", ".flv", ".m2ts", ".tp", ".f4v",
})
#: 文件系统与 Emby 都不喜欢的字符（参考 SmartStrm 的 filename_fix 插件）
_ILLEGAL_RE = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_MULTI_SPACE_RE = re.compile(r"\s{2,}")

#: 依次尝试的季集解析：SxxExx → 第N集 → EPxx → 裸 E数字 → 结尾数字
_SEASON_EPISODE_PATTERNS = (
    re.compile(r"[Ss](\d{1,2})[\s._-]*[Ee](\d{1,4})"),
    re.compile(r"第\s*(\d{1,4})\s*[集话話]"),
    re.compile(r"(?:^|[^A-Za-z])EP?\s*(\d{1,4})(?!\d)", re.IGNORECASE),
    re.compile(r"(?:^|[^A-Za-z])E\s*(\d{1,4})(?!\d)", re.IGNORECASE),
)
_SEASON_ONLY_RE = re.compile(r"[Ss](\d{1,2})(?!\d)")
_TRAILING_NUMBER_RE = re.compile(r"(?:^|[\s._-])(\d{1,4})(?:v\d)?(?:\.[A-Za-z0-9]{2,5})?$")


def is_video(name: str) -> bool:
    """按扩展名判断是否视频文件。"""
    value = str(name or "")
    dot = value.rfind(".")
    return dot > 0 and value[dot:].lower() in VIDEO_EXTENSIONS


def sanitize(value: str, limit: int = 120) -> str:
    """去掉非法字符并压缩空白；保留中文、空格与全角括号。"""
    text = _ILLEGAL_RE.sub(" ", str(value or ""))
    text = _MULTI_SPACE_RE.sub(" ", text).strip(" .")
    return text[:limit].strip()


def parse_episode(name: str) -> Tuple[Optional[int], Optional[int]]:
    """从文件名解析 (season, episode)；解析不到的部分返回 None。

    优先 SxxExx（同时得到季与集），其次「第N集 / EPxx / Exx」，最后才看结尾数字。
    """
    text = str(name or "")
    for pattern in _SEASON_EPISODE_PATTERNS:
        match = pattern.search(text)
        if match:
            groups = match.groups()
            if len(groups) == 2:
                return int(groups[0]), int(groups[1])
            return None, int(groups[0])
    match = _TRAILING_NUMBER_RE.search(text)
    if match:
        return None, int(match.group(1))
    return None, None


def parse_season(*values: str) -> int:
    """从多个文本里找季号，缺省第 1 季。"""
    for value in values:
        match = _SEASON_ONLY_RE.search(str(value or ""))
        if match:
            number = int(match.group(1))
            if 0 <= number <= 99:
                return number or 1
    return 1


def folder_name(title: str, year: str = "", tmdb_id: Optional[int] = None) -> str:
    """剧集/电影目录名：``标题 (年份) [tmdbid=xxx]``。"""
    name = sanitize(title)
    year_text = str(year or "").strip()
    if year_text:
        name = f"{name} ({year_text})"
    if tmdb_id:
        name = f"{name} [tmdbid={int(tmdb_id)}]"
    return name


def season_folder(season: Optional[int]) -> str:
    """季目录名；电影返回空串。"""
    if season is None:
        return ""
    return f"Season {int(season):02d}"


def episode_filename(title: str, season: Optional[int], episode: Optional[int], ext: str) -> str:
    """剧集文件名：``标题.S01E05.<ext>``；集号缺失时返回空串表示不改名。"""
    if episode is None or episode <= 0:
        return ""
    suffix = (ext or "").strip()
    if suffix and not suffix.startswith("."):
        suffix = f".{suffix}"
    base = sanitize(title)
    if season is not None:
        return f"{base}.S{int(season):02d}E{int(episode):02d}{suffix}"
    return f"{base}.E{int(episode):02d}{suffix}"


def movie_filename(title: str, year: str, ext: str) -> str:
    """电影文件名：``标题.年份.<ext>``。"""
    suffix = (ext or "").strip()
    if suffix and not suffix.startswith("."):
        suffix = f".{suffix}"
    base = sanitize(title)
    year_text = str(year or "").strip()
    return f"{base}.{year_text}{suffix}" if year_text else f"{base}{suffix}"


def extension_of(name: str) -> str:
    """取扩展名（含点）；无扩展名返回空串。"""
    value = str(name or "")
    dot = value.rfind(".")
    return value[dot:] if dot > 0 else ""


def needs_rebuild(folder: str, title: str, year: str, tmdb_id: Optional[int]) -> bool:
    """判断现有顶层名是否已经符合规范，符合就不必再改名。"""
    return sanitize(folder) != folder_name(title, year, tmdb_id)
