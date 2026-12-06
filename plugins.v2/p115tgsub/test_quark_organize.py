"""夸克转存后结构整理的回归测试：纯计划逻辑，无网络、无网盘写入。

命名规范的实盘依据见 utils/naming.py 与 handlers/quark_organize.py 的模块注释。
"""
import importlib.util
import sys
import types
from pathlib import Path

PLUGIN_DIR = Path(__file__).parent
sys.modules.setdefault("app", types.ModuleType("app"))
_app_log = types.ModuleType("app.log")
_app_log.logger = types.SimpleNamespace(info=lambda *a, **k: None, warning=lambda *a, **k: None)
sys.modules.setdefault("app.log", _app_log)
for name, path in (
    ("p115tgsub", PLUGIN_DIR),
    ("p115tgsub.utils", PLUGIN_DIR / "utils"),
    ("p115tgsub.handlers", PLUGIN_DIR / "handlers"),
):
    package = types.ModuleType(name)
    package.__path__ = [str(path)]
    sys.modules.setdefault(name, package)

import p115tgsub.handlers.quark_organize as organize  # noqa: E402
import p115tgsub.utils.naming as naming  # noqa: E402

build_plan = organize.build_plan
apply_plan = organize.apply_plan

VIDEOS_TV = [
    {"id": "f1", "name": "100 Days of Deception.2026.S01E01.第1集.1080p.Netflix.WEB-DL.H.264-Minidoracat.mkv"},
    {"id": "f2", "name": "100 Days of Deception.2026.S01E02.第2集.1080p.Netflix.WEB-DL.H.264-Minidoracat.mkv"},
]


class _Client:
    def __init__(self):
        self.calls = []
        self.fail_move = False
        self.fail_rename = False

    def ensure_directory(self, path):
        self.calls.append(("mkdir", path))
        return "pid"

    def move_entries(self, fids, pid):
        self.calls.append(("move", list(fids), pid))
        return not self.fail_move

    def rename_entry(self, fid, name):
        self.calls.append(("rename", fid, name))
        return not self.fail_rename

    def delete_entries(self, fids):
        self.calls.append(("delete", list(fids)))
        return True

    def list_entries(self, path):
        return []


def test_tv_plan_rebuilds_folder_season_and_episode_names():
    plan = build_plan(kind="tv", title="百日谎言", year="2026", tmdb_id=293607,
                      root="/inbox/tv", videos=VIDEOS_TV)
    assert plan.target_path == "/inbox/tv/百日谎言 (2026) [tmdbid=293607]/Season 01"
    assert plan.moves == ("f1", "f2")
    assert dict(plan.renames) == {"f1": "百日谎言.S01E01.mkv", "f2": "百日谎言.S01E02.mkv"}


def test_tv_plan_without_tmdbid_still_normalizes_folder():
    """TMDB 年份不符时会放弃 tmdbid，但目录仍要按语义规范化。"""
    plan = build_plan(kind="tv", title="爱之火", year="2026", tmdb_id=None,
                      root="/inbox/tv", videos=VIDEOS_TV)
    assert plan.target_path == "/inbox/tv/爱之火 (2026)/Season 01"


def test_movie_plan_single_file():
    plan = build_plan(kind="movie", title="冲锋车 衝鋒車", year="2015", tmdb_id=334138,
                      root="/inbox/movies",
                      videos=[{"id": "m1", "name": "冲锋车.2015.1080p.BluRay.mkv"}])
    assert plan.target_path == "/inbox/movies/冲锋车 衝鋒車 (2015) [tmdbid=334138]"
    assert plan.renames == (("m1", "冲锋车 衝鋒車.2015.mkv"),)


def test_multi_title_pack_is_not_guessed():
    plan = build_plan(kind="tv", title="4.荣耀归来，这个保镖不好惹第四季＆退役归来，这个保镖不好惹",
                      year="2026", root="/inbox/tv", videos=VIDEOS_TV)
    assert plan.skip and not plan.actionable
    assert "多部剧" in plan.skip


def test_missing_title_is_skipped():
    assert build_plan(kind="tv", title="", root="/inbox/tv", videos=VIDEOS_TV).skip
    assert build_plan(kind="tv", title="某剧", root="/inbox/tv", videos=[]).skip


def test_unparsable_episode_keeps_original_name_when_multi_file():
    """多文件里解析不出集号时不改名，避免把整季错编成同一集。"""
    plan = build_plan(kind="tv", title="某剧", year="2026", root="/inbox/tv",
                      videos=[{"id": "a", "name": "AAA.mkv"}, {"id": "b", "name": "BBB.mkv"}])
    assert plan.moves == ("a", "b")
    assert plan.renames == ()


def test_trailing_number_used_for_single_file_share():
    """单文件分享里 `01.mkv` 这种命名才敢当集号。"""
    plan = build_plan(kind="tv", title="某剧", year="2026", root="/inbox/tv",
                      videos=[{"id": "a", "name": "01.mkv"}])
    assert plan.renames == (("a", "某剧.S01E01.mkv"),)


def test_apply_plan_order_is_mkdir_move_rename():
    client = _Client()
    plan = build_plan(kind="tv", title="百日谎言", year="2026", tmdb_id=293607,
                      root="/inbox/tv", videos=VIDEOS_TV)
    ok, note = apply_plan(client, plan)
    assert ok and "已整理为" in note
    assert [call[0] for call in client.calls] == ["mkdir", "move", "rename", "rename"]


def test_apply_plan_stops_when_move_fails():
    client = _Client()
    client.fail_move = True
    plan = build_plan(kind="tv", title="某剧", year="2026", root="/inbox/tv", videos=VIDEOS_TV)
    ok, note = apply_plan(client, plan)
    assert not ok and "移动" in note
    assert [call[0] for call in client.calls] == ["mkdir", "move"]


def test_apply_plan_reports_partial_rename_failure():
    client = _Client()
    client.fail_rename = True
    plan = build_plan(kind="tv", title="某剧", year="2026", root="/inbox/tv", videos=VIDEOS_TV)
    ok, note = apply_plan(client, plan)
    assert not ok and "重命名失败" in note


def test_apply_plan_dry_run_does_not_touch_cloud():
    client = _Client()
    plan = build_plan(kind="tv", title="某剧", year="2026", root="/inbox/tv", videos=VIDEOS_TV)
    ok, note = apply_plan(client, plan, dry_run=True)
    assert ok and "测试模式" in note
    assert client.calls == []


def test_naming_helpers():
    assert naming.parse_episode("X.S02E11.2160p.mkv") == (2, 11)
    assert naming.parse_episode("某剧.第9集.mp4") == (None, 9)
    assert naming.parse_episode("某电影.2015.1080p.mkv") == (None, None)
    assert naming.parse_season("某剧 S03", "x.S02E01.mkv") == 3
    assert naming.folder_name("百日谎言", "2026", 293607) == "百日谎言 (2026) [tmdbid=293607]"
    assert naming.season_folder(2) == "Season 02" and naming.season_folder(None) == ""
    assert naming.episode_filename("百日谎言", 1, 5, ".mkv") == "百日谎言.S01E05.mkv"
    assert naming.episode_filename("百日谎言", None, 5, ".mkv") == "百日谎言.E05.mkv"
    assert naming.movie_filename("冲锋车", "2015", ".mkv") == "冲锋车.2015.mkv"
    assert naming.sanitize('某剧: 第1集?') == "某剧 第1集"
    assert naming.is_video("a.MKV") and not naming.is_video("a.ass")


if __name__ == "__main__":
    test_tv_plan_rebuilds_folder_season_and_episode_names()
    test_tv_plan_without_tmdbid_still_normalizes_folder()
    test_movie_plan_single_file()
    test_multi_title_pack_is_not_guessed()
    test_missing_title_is_skipped()
    test_unparsable_episode_keeps_original_name_when_multi_file()
    test_trailing_number_used_for_single_file_share()
    test_apply_plan_order_is_mkdir_move_rename()
    test_apply_plan_stops_when_move_fails()
    test_apply_plan_reports_partial_rename_failure()
    test_apply_plan_dry_run_does_not_touch_cloud()
    test_naming_helpers()
    print("quark organize tests: OK")
