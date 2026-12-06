"""转发自动分流的编排回归测试：假客户端，无网络、无网盘写入。

与 test_route_rules.py 的分工：
* route_rules 负责「文本/结构 → 类型」的纯判定；
* 本文件负责「一条转发 → 链路 + 接收根目录 + 回执文案」的编排，
  包括多平台过滤、Telegraph 二跳、去重、测试模式与串行队列。
"""
import importlib.util
import sys
import types
from pathlib import Path

PLUGIN_DIR = Path(__file__).parent

# 只注册包壳，不执行包的 __init__：这样相对导入可用，又不会拉起 MoviePilot 依赖。
for name, path in (
    ("p115tgsub", PLUGIN_DIR),
    ("p115tgsub.utils", PLUGIN_DIR / "utils"),
    ("p115tgsub.handlers", PLUGIN_DIR / "handlers"),
):
    package = types.ModuleType(name)
    package.__path__ = [str(path)]
    sys.modules[name] = package

import p115tgsub.handlers.auto_route as auto_route  # noqa: E402
import p115tgsub.utils.route_rules as route_rules  # noqa: E402

AutoRouteJob = auto_route.AutoRouteJob
AutoRouteQueue = auto_route.AutoRouteQueue
AutoRouteSettings = auto_route.AutoRouteSettings
route_message = auto_route.route_message
TV = route_rules.TV
MOVIE = route_rules.MOVIE

ROOTS = {
    "tv": "/inbox/tv",
    "movie": "/inbox/movies",
    "quark_tv": "/inbox/q-tv",
    "quark_movie": "/inbox/q-movies",
}


class _Status:
    def __init__(self, valid=True, error_code=0, error_category=""):
        self.is_valid = valid
        self.error_code = error_code
        self.error_category = error_category


class _FakeCloud:
    """同时模拟 115 与夸克两种调用形态的最小客户端。"""

    def __init__(self, shares=None, top_level=None):
        self.shares = shares or {}
        self.top_level = top_level or {}
        self.transferred = []
        self.web_query_blocked = False
        self.transfer_risk_blocked = False

    # 去重键：与 manual.resource_token 同构
    @staticmethod
    def offline_resource_key(value):
        import hashlib
        return hashlib.sha256(str(value or "").encode("utf-8")).hexdigest()[:24]

    def extract_share_info(self, url, password=""):
        code = str(url).rstrip("/").rsplit("/", 1)[-1].split("?")[0]
        if code not in self.shares:
            return {}
        return {"share_code": code, "share_id": code, "receive_code": password, "password": password}

    def check_share_status(self, url, password=""):
        return _Status(True)

    def list_share_files(self, url, password="", max_depth=1):
        code = str(url).rstrip("/").rsplit("/", 1)[-1].split("?")[0]
        return [dict(item) for item in self.top_level.get(code, [])]

    def get_pid_by_path(self, path, mkdir=False):
        return path

    def transfer_files_batch(self, url, ids, path, batch_size=10, password=""):
        self.transferred.append({"url": url, "path": path, "ids": list(ids), "password": password})
        return list(ids), []


def _settings(**overrides):
    base = dict(
        tv_root=ROOTS["tv"], movie_root=ROOTS["movie"],
        quark_tv_root=ROOTS["quark_tv"], quark_movie_root=ROOTS["quark_movie"],
        dry_run=False, max_links=3, max_top_items=20, batch_size=10,
        default_kind=None, deny_keywords=auto_route.DEFAULT_DENY_KEYWORDS,
    )
    base.update(overrides)
    return AutoRouteSettings(**base)


class _Store:
    def __init__(self):
        self.data = {}

    def load(self, key):
        return self.data.get(key)

    def save(self, key, value):
        self.data[key] = value


QUARK_TV_POST = """名称：爱之火(2026)【6集全】【4K.高码率】

夸克：https://pan.quark.cn/s/aaaabbbbcccc
百度：https://pan.baidu.com/s/1PrT3WMp
迅雷：https://pan.xunlei.com/s/VP8665s6

🏷 标签：#爱之火 #4K"""

QUARK_MOVIE_POST = """名称：冲锋车 衝鋒車 (2015)

夸克：https://pan.quark.cn/s/ddddeeeeffff

📁 大小：NG
🏷 标签：#喜剧 #犯罪"""

P115_EPISODE_POST = """📺 此刻的生活 (2026) S01E10 ✨4K WEB-DL

🔗 链接： 点击跳转(https://115cdn.com/s/swlsevz3wvh?password=t58d)

📺 点击投稿(https://t.me/tougao115guaguale_bot)"""

TELEGRAPH_POST = """📺 风生水起 (2026)
🏷 类型：悬疑
🔖 标签: #风生水起 #剧集
📎 查看资源(https://telegra.ph/风生水起-2026-12-06)"""

TELEGRAPH_PAGE = """风生水起 (2026) 115网盘资源分享频道
🆔 TMDB ID： 339341  📅 首播日期：2026-11-27
https://t.me/Lsp115
https://www.themoviedb.org/tv/339341
https://115cdn.com/s/swlsvlu3wvh?password=mf78#
mailto:dmca@telegram.org"""


def _clouds():
    manager = _FakeCloud(
        shares={"swlsevz3wvh": 1, "swlsvlu3wvh": 1, "swls58a3zrk": 1},
        top_level={
            "swlsevz3wvh": [{"id": "1", "name": "此刻的生活.S01E10.2160p.mkv", "is_dir": False}],
            "swlsvlu3wvh": [{"id": "2", "name": "风生水起.S01.2160p-GRP", "is_dir": True}],
            "swls58a3zrk": [{"id": "3", "name": "十二風.S01.2160p-GRP", "is_dir": True}],
        },
    )
    quark = _FakeCloud(
        shares={"aaaabbbbcccc": 1, "ddddeeeeffff": 1},
        top_level={
            "aaaabbbbcccc": [{"id": "q1", "name": "爱之火.2026.S01.2160p.WEB-DL.mkv", "is_dir": False}],
            "ddddeeeeffff": [{"id": "q2", "name": "冲锋车.2015.1080p.BluRay.mkv", "is_dir": False}],
        },
    )
    return manager, quark


def test_quark_tv_post_routes_to_quark_tv_root():
    manager, quark = _clouds()
    store = _Store()
    result = route_message(QUARK_TV_POST, settings=_settings(), manager=manager, quark=quark,
                           load=store.load, save=store.save)
    assert result.decision.kind == TV, result.decision
    assert [outcome.platform for outcome in result.outcomes] == ["quark"]
    assert quark.transferred[0]["path"] == ROOTS["quark_tv"]
    assert {name for name, _ in route_rules.extract_links(QUARK_TV_POST).unsupported} == {"百度", "迅雷"}
    assert "已忽略不支持的平台" in result.message


def test_quark_movie_post_routes_to_quark_movie_root():
    manager, quark = _clouds()
    store = _Store()
    result = route_message(QUARK_MOVIE_POST, settings=_settings(), manager=manager, quark=quark,
                           load=store.load, save=store.save)
    assert result.decision.kind == MOVIE
    assert quark.transferred[0]["path"] == ROOTS["quark_movie"]
    # 弱文本判定经分享结构确认后仍落在电影目录
    assert result.decision.confidence == "weak"


def test_115_episode_post_routes_to_115_tv_root():
    manager, quark = _clouds()
    store = _Store()
    result = route_message(P115_EPISODE_POST, settings=_settings(), manager=manager, quark=quark,
                           load=store.load, save=store.save)
    assert result.decision.kind == TV
    assert [outcome.platform for outcome in result.outcomes] == ["p115"]
    assert manager.transferred[0]["path"] == ROOTS["tv"]
    assert manager.transferred[0]["password"] == ""  # 115 走 receive_code，不再透传 pwd


def test_telegraph_two_hop_uses_tmdb_hint():
    manager, quark = _clouds()
    store = _Store()
    calls = []

    def fetch(url):
        calls.append(url)
        return TELEGRAPH_PAGE

    result = route_message(TELEGRAPH_POST, settings=_settings(), manager=manager, quark=quark,
                           load=store.load, save=store.save, telegraph_fetch=fetch)
    assert calls == ["https://telegra.ph/风生水起-2026-12-06"]
    assert result.decision.source == "tmdb" and result.decision.kind == TV
    assert [outcome.platform for outcome in result.outcomes] == ["p115"]
    assert manager.transferred[0]["path"] == ROOTS["tv"]


def test_telegraph_unreachable_stays_silent_when_nothing_supported():
    manager, quark = _clouds()
    store = _Store()
    result = route_message(TELEGRAPH_POST, settings=_settings(), manager=manager, quark=quark,
                           load=store.load, save=store.save, telegraph_fetch=lambda url: "")
    assert result.message == ""
    assert not result.handled


def test_unrelated_chat_text_is_silent():
    manager, quark = _clouds()
    result = route_message("你好，帮我看看这个剧", settings=_settings(), manager=manager, quark=quark)
    assert result.message == ""
    assert not result.handled


def test_unsupported_platform_only_replies_without_transfer():
    manager, quark = _clouds()
    result = route_message("电影：https://pan.baidu.com/s/1abc\nhttps://pan.xunlei.com/s/2def",
                           settings=_settings(), manager=manager, quark=quark)
    assert not result.handled
    assert "百度" in result.message and "迅雷" in result.message
    assert result.outcomes == ()


def test_deny_keyword_blocks_automatic_routing():
    manager, quark = _clouds()
    store = _Store()
    result = route_message(QUARK_TV_POST + "\n🏷 标签：#成人", settings=_settings(),
                           manager=manager, quark=quark, load=store.load, save=store.save)
    assert not result.handled
    assert "/18" in result.message
    assert not quark.transferred


def test_missing_root_reports_instead_of_transferring():
    manager, quark = _clouds()
    store = _Store()
    settings = _settings(quark_tv_root="")
    result = route_message(QUARK_TV_POST, settings=settings, manager=manager, quark=quark,
                           load=store.load, save=store.save)
    assert result.handled
    assert "接收目录未配置" in result.message
    assert not quark.transferred


def test_disabled_platform_reports_instead_of_transferring():
    store = _Store()
    manager, _ = _clouds()
    result = route_message(QUARK_TV_POST, settings=_settings(), manager=manager, quark=None,
                           load=store.load, save=store.save)
    assert "未启用" in result.message
    assert not manager.transferred


def test_dry_run_does_not_transfer():
    manager, quark = _clouds()
    store = _Store()
    result = route_message(QUARK_TV_POST, settings=_settings(dry_run=True), manager=manager,
                           quark=quark, load=store.load, save=store.save)
    assert "测试模式" in result.message
    assert not quark.transferred


def test_repeated_forward_is_deduplicated():
    manager, quark = _clouds()
    store = _Store()
    settings = _settings()
    first = route_message(QUARK_TV_POST, settings=settings, manager=manager, quark=quark,
                          load=store.load, save=store.save)
    assert first.outcomes[0].ok
    second = route_message(QUARK_TV_POST, settings=settings, manager=manager, quark=quark,
                           load=store.load, save=store.save)
    assert "重复" in second.outcomes[0].report
    assert len(quark.transferred) == 1


def test_text_password_is_applied_to_115_link():
    manager, quark = _clouds()
    store = _Store()
    post = "📺 十二風 (2026) S01\nhttps://115cdn.com/s/swls58a3zrk\n访问码：t58d"
    result = route_message(post, settings=_settings(), manager=manager, quark=quark,
                           load=store.load, save=store.save)
    assert result.handled
    assert manager.transferred[0]["url"].endswith("?password=t58d")


def test_burst_forwards_are_queued_not_rejected():
    """一次多选转发 6 条会并发到达；队列必须全部接收并串行处理。"""
    processed = []
    queue = AutoRouteQueue(lambda job: processed.append(job.text), max_pending=10)
    for index in range(6):
        accepted, pending = queue.submit(AutoRouteJob(text=f"job{index}"))
        assert accepted, pending
    queue.stop()
    # 等待 worker 排空
    import time
    for _ in range(200):
        if len(processed) == 6:
            break
        time.sleep(0.01)
    assert processed == [f"job{index}" for index in range(6)]


def test_queue_rejects_when_full():
    gate = []

    def slow(_job):
        gate.append(1)

    queue = AutoRouteQueue(slow, max_pending=1)
    assert queue.submit(AutoRouteJob(text="a"))[0] is True
    accepted, pending = queue.submit(AutoRouteJob(text="b"))
    assert accepted is False and pending == 1
    queue.stop()


def test_max_links_limits_work_per_message():
    manager, quark = _clouds()
    store = _Store()
    post = "\n".join([
        "📺 十二風 (2026) S01全8集",
        "https://115cdn.com/s/swls58a3zrk",
        "https://115cdn.com/s/swlsevz3wvh?password=t58d",
        "https://pan.quark.cn/s/aaaabbbbcccc",
    ])
    result = route_message(post, settings=_settings(max_links=2), manager=manager, quark=quark,
                           load=store.load, save=store.save)
    assert len(result.outcomes) == 2


if __name__ == "__main__":
    test_quark_tv_post_routes_to_quark_tv_root()
    test_quark_movie_post_routes_to_quark_movie_root()
    test_115_episode_post_routes_to_115_tv_root()
    test_telegraph_two_hop_uses_tmdb_hint()
    test_telegraph_unreachable_stays_silent_when_nothing_supported()
    test_unrelated_chat_text_is_silent()
    test_unsupported_platform_only_replies_without_transfer()
    test_deny_keyword_blocks_automatic_routing()
    test_missing_root_reports_instead_of_transferring()
    test_disabled_platform_reports_instead_of_transferring()
    test_dry_run_does_not_transfer()
    test_repeated_forward_is_deduplicated()
    test_text_password_is_applied_to_115_link()
    test_burst_forwards_are_queued_not_rejected()
    test_queue_rejects_when_full()
    test_max_links_limits_work_per_message()
    print("auto route tests: OK")
