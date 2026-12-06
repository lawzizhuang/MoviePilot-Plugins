"""转发分流规则的回归测试：纯函数，无网络、无网盘写入。

golden corpus 取自真实 Telegram 频道转发（分享码与访问码已替换为假值），
覆盖三条真实模板：``名称：…`` 型、``📺/🎥 + 标签`` 型、``🔗 链接：点击跳转`` 型。
"""
import importlib.util
import sys
from pathlib import Path

MODULE_PATH = Path(__file__).parent / "utils" / "route_rules.py"
spec = importlib.util.spec_from_file_location("route_rules", MODULE_PATH)
route_rules = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = route_rules
spec.loader.exec_module(route_rules)

classify_text = route_rules.classify_text
classify_share_names = route_rules.classify_share_names
decide = route_rules.decide
extract_links = route_rules.extract_links
extract_text_password = route_rules.extract_text_password
strip_noise = route_rules.strip_noise
title_line = route_rules.title_line

TV = route_rules.TV
MOVIE = route_rules.MOVIE

# --- 真实转发样本（脱敏：分享码/访问码换成假值） -------------------------

SAMPLE_QIANG = """名称：冲锋车 衝鋒車 (2015)

描述：曾经在黑道中呼风唤雨的发哥（吴镇宇 饰）在挨过了漫漫十六年的牢狱之灾后终于重获自由，然而，刚刚出狱没多久，发哥便决定着手实施他在狱中早已经设计好的惊天劫案。于是，机械高手丧宝（任达华 饰）、造型师杜公子（谭耀文 饰）、飞车辣手林东（郑浩南 饰），这些昔日弟兄们重新聚首，将目标放到了一辆运送黑钱的运尸车上。

夸克：https://pan.quark.cn/s/8e9960c2aaaa

📁 大小：NG
🏷 标签：#喜剧 #犯罪"""

SAMPLE_AIZHIHUO = """名称：爱之火(2026)【6集全】【4K.高码率】【内封简繁英】【杜比全景声】【剧情/古装】

描述：故事以缅甸贡榜王朝末代王后为原型，讲述在一个虚构王国中的宫廷权谋以及王后传奇与悲剧的一生。

夸克：https://pan.quark.cn/s/18fd4b62bbbb
百度：https://pan.baidu.com/s/1PrT3WMp0nbdsyI2z8ratiQ?pwd=Yu88 
迅雷：https://pan.xunlei.com/s/VP8665s6anbOppyoL6fMdkgfA1?pwd=apxn
光鸭： https://www.guangyapan.com/s/1976383063998513210_aeWw8Ru726g3wcPx

📁 大小：56.4GB
🏷 标签：#爱之火 #4K #高码率 #杜比全景声"""

SAMPLE_SHIERYUE = """名称：十二月风起时 (2026) S01全8集 4K DV&HDR 内封简繁西字幕
描述：四位来自哥伦比亚上流社会的女子挑战传统规范，发现唯有正视欲望，才能主宰自己的命运。

链接：
夸克：https://pan.quark.cn/s/11ebe0e36ccc
百度网盘：https://pan.baidu.com/s/1-ZeWG7TvvP4BYH3zUYAQsw?pwd=3w17

📁 大小：48.00 GB
🏷 标签：#十二月风起时 #剧情

投稿: @pinuo_bot

(https://t.me/kuai?start=a_A7T4DH)UHD 影视服 自研后端 硬盘集群大带宽(https://t.me/vip115hot/3543)

🛒各种礼品卡/会员/eSIM直购(USDT|信用卡)(https://t.me/vip115hot/6712)"""

SAMPLE_CIKE = """📺 此刻的生活 (2026) S01E10 ✨4K WEB-DL DDP 5 1

🌟 评分： 9.0
📽 类型： 剧情
🌍 地区： China
👥 主演： 唐嫣, 俞飞鸿, 古力娜扎

📖 简介：
北京中产夫妻陈岩与宋河为提升家庭生活品质，决定贷款购买别墅。

💾 大小： 1.19 GB
🔗 链接： 点击跳转(https://115cdn.com/s/swlsevz3wvh?password=abcd)

🙋 投稿人： 热心好友
📺 点击投稿(https://t.me/tougao115guaguale_bot)
🎬 进入频道(https://t.me/QukanMovie)
✈️推荐机场(https://nekocloud.host/#/register?code=WsnZafoi)
☁️ 一键转存(https://t.me/tougao115guaguale_bot?start=qtrans_5460)"""

SAMPLE_FENGSHENG = """📺 风生水起 (2026)
简中 4K WEB-DL

📡 播出进度：未知 (暂无收录数据)
⭐️ 评分：9.0
🏷 类型：悬疑
🔖 标签: #风生水起 #剧集
✈️ 机场：红杏云(https://hxlove21s.cc/web/#/login?code=kMgDVAlx) | 乌龟云(https://wugui688.cc/#/login?code=VlgwBWbh)
📎 查看资源(https://telegra.ph/风生水起-2026-12-06)
🍄 蘑菇Emby媒体库(https://ultra.mooguu.net/web/register?code=mbox)"""

SAMPLE_BAOBIAO = """名称：荣耀归来，这个保镖不好惹第四季＆退役归来，这个保镖不好惹

描述：柳若云站台，包子铺一夜成了网红店。

夸克：https://pan.quark.cn/s/b40b14c2dddd

📁 大小：N
🏷 标签：#短剧 #这个保镖不好惹第四季 #Ai短剧 #动漫短剧"""

SAMPLE_NIMIANREN = """🎬 泥面人 (2026) 0

🌟 评分： 7.6
📽 类型： 恐怖, 惊悚, 科幻
🌍 地区： United States
👥 主演： 汤姆·里斯·哈里斯, 娜奥米·阿基, 埃迪·马森

📖 简介：
马特·哈根曾是哥谭街头一个出身平凡的少年，一路飞升为好莱坞当红巨星。

🔗 链接： 点击跳转(https://115cdn.com/s/swlsgtq3npm?password=8888#)

🙋 投稿人： 热心网友
📺 点击投稿(https://t.me/tougao115guaguale_bot)
🎬 进入频道(https://t.me/QukanMovie)
🔍 TG搜索(https://t.me/kuai?start=a_F3IZPC)
✈️推荐机场(https://nekocloud.host/#/register?code=WsnZafoi)
☁️ 一键转存(https://t.me/tougao115guaguale_bot?start=qtrans_5461)"""

REAL_SAMPLES = (
    (SAMPLE_AIZHIHUO, TV),
    (SAMPLE_SHIERYUE, TV),
    (SAMPLE_CIKE, TV),
    (SAMPLE_FENGSHENG, TV),
    (SAMPLE_BAOBIAO, TV),
    (SAMPLE_QIANG, MOVIE),
    (SAMPLE_NIMIANREN, MOVIE),
)


def test_real_samples_classified():
    """6 条真实转发：文本层必须全部定案，不允许落到"未识别"。"""
    failures = []
    for index, (text, expected) in enumerate(REAL_SAMPLES, 1):
        verdict = classify_text(text)
        if verdict.kind != expected:
            failures.append(f"样本{index}: 期望 {expected} 实际 {verdict.kind} 依据 {verdict.signals}")
    assert not failures, "\n".join(failures)


def test_real_samples_short_circuit_share_probe():
    """真实样本已经强信号定案，不应再依赖分享结构。"""
    for text, expected in REAL_SAMPLES:
        decision = decide(text)
        assert decision.kind == expected, (expected, decision)
        assert decision.source == "text", decision


def test_movie_by_title_year_without_episode_marker():
    """冲锋车：正文只有年份、无任何集数信号 → 电影。"""
    verdict = classify_text(SAMPLE_QIANG)
    assert verdict.kind == MOVIE
    assert "标题行年份且无集数" in verdict.signals


def test_trailing_episode_range_counts_as_tv():
    """QukanMovie 的区间帖用「高码率 1-4」表示集数。"""
    verdict = classify_text("🎬 疾风劲草 (2026) 4K DV杜比视界 高码率 1-4")
    assert verdict.kind == TV
    assert "集数区间" in verdict.signals


def test_episode_range_rejects_bitrate_and_framerate():
    """10-12bit / 30-60fps 不是集数区间。"""
    for text in ("某片 4K HDR10 10-12bit", "某片 60fps 30-60fps", "某片 HEVC 8-10bit（旧版）"):
        verdict = classify_text(text)
        assert "集数区间" not in verdict.signals, (text, verdict)


def test_date_in_url_never_becomes_episode_range():
    """telegra.ph 的日期 slug 曾被误判为集数区间。"""
    assert "集数区间" not in classify_text(SAMPLE_FENGSHENG).signals
    assert "2026-12-06" not in strip_noise("见 https://telegra.ph/风生水起-2026-12-06")
    assert "集数区间" not in classify_text("上映日期：2026-12-06 某片 4K").signals


def test_undetermined_text_stays_undetermined():
    """无年份、无集数、无标签 → 不猜测。"""
    assert classify_text("某片 4K WEB-DL").kind is None
    assert decide("某片 4K WEB-DL").kind is None
    assert decide("某片 4K WEB-DL").source == "undetermined"


def test_movie_tag_signal_wins_over_emoji_noise():
    """🎬 在两个频道里含义不一致，不可作为信号；🎥 可。"""
    assert classify_text("🎬 蚊蚊杯：最后一役 (2026) 简中 4K DV #电影").kind == MOVIE
    assert "🎬" not in route_rules.MOVIE_TEXT_SIGNALS[0][0]
    assert classify_text("🎥 某片").kind == MOVIE


def test_tmdb_hint_from_telegraph_page():
    """Telegraph 中转页里的 TMDB 链接能直接定类型。"""
    assert route_rules.tmdb_kind_hint("https://www.themoviedb.org/tv/339341") == TV
    assert route_rules.tmdb_kind_hint("https://www.themoviedb.org/movie/123") == MOVIE
    assert route_rules.tmdb_kind_hint(SAMPLE_FENGSHENG) is None
    decision = decide("无关文本", strong_hint=TV)
    assert decision.kind == TV and decision.source == "tmdb" and decision.strong


def test_display_title_handles_bare_links():
    assert route_rules.display_title(SAMPLE_CIKE) == "此刻的生活"
    assert route_rules.display_title(SAMPLE_QIANG) == "冲锋车 衝鋒車"
    # 只有链接时返回空串，由调用方用分享码占位
    assert route_rules.display_title("https://pan.quark.cn/s/abcdef") == ""
    assert route_rules.display_title("/tv magnet:?xt=urn:btih:" + "a" * 40) == ""
    assert route_rules.display_title(
        "magnet:?xt=urn:btih:" + "a" * 40 + "&dn=%E6%9F%90%E5%89%A7.S01E01.2160p.mkv"
    ) == "某剧.S01E01.2160p.mkv"


def test_footer_buttons_do_not_look_like_episode_marker():
    """频道尾部推广按钮固定带「📺 点击投稿」，不能把它当成剧集信号。"""
    verdict = classify_text(SAMPLE_NIMIANREN)
    assert verdict.kind == MOVIE, verdict
    assert "📺" not in verdict.signals
    # 标题行自带的 📺 仍然有效
    assert "📺" in classify_text("📺 某剧 (2026)").signals


def test_title_line_prefix_removed():
    assert title_line(SAMPLE_AIZHIHUO).startswith("爱之火(2026)")
    assert title_line(SAMPLE_CIKE).startswith("📺 此刻的生活")
    assert title_line("\n\n  \n名称：某片 (2024)\n夸克：x") == "某片 (2024)"


# --- 分享结构 -------------------------------------------------------------


def test_share_season_folder_decides_tv():
    verdict = classify_share_names(["某剧.S01.2160p.WEB-DL-GRP"])
    assert verdict.kind == TV and verdict.strong


def test_share_episode_files_decide_tv():
    verdict = classify_share_names([
        "某剧.S01E01.2160p.mkv", "某剧.S01E02.2160p.mkv", "某剧.S01E03.2160p.mkv",
    ])
    assert verdict.kind == TV


def test_share_single_video_decides_movie():
    assert classify_share_names(["某片.2015.1080p.BluRay.mkv"]).kind == MOVIE


def test_share_multi_version_decides_movie():
    verdict = classify_share_names(["某片.2015.1080p.mkv", "某片.2015.2160p.mkv"])
    assert verdict.kind == MOVIE


def test_share_bare_folder_is_undetermined():
    """单个无集号目录：剧和单片都可能，交给上层默认值。"""
    assert classify_share_names(["某片.2015.1080p.BluRay-GRP"]).kind is None
    assert classify_share_names([]).kind is None


def test_weak_text_movie_overridden_by_share_tv():
    """标题行漏写集数的剧：弱文本判定必须让位给分享结构。"""
    decision = decide("名称：某剧 (2026)\n\n夸克：https://pan.quark.cn/s/abc",
                      share_names=["某剧.S01.2160p.WEB-DL-GRP"])
    assert decision.kind == TV
    assert decision.source == "share"
    assert decision.confidence == "strong"


def test_strong_text_never_probed_for_share():
    """强文本定案后，分享结构再矛盾也不覆盖。"""
    decision = decide(SAMPLE_CIKE, share_names=["某片.2015.1080p.mkv"])
    assert decision.kind == TV and decision.source == "text"


def test_default_kind_used_when_everything_undetermined():
    decision = decide("某片 4K WEB-DL", default_kind=MOVIE)
    assert decision.kind == MOVIE and decision.confidence == "default"
    assert decide("某片 4K WEB-DL", default_kind="inbox").kind is None


# --- 链接抽取 -------------------------------------------------------------


def test_extract_multi_platform_filters_unsupported():
    bundle = extract_links(SAMPLE_AIZHIHUO)
    assert [link.platform for link in bundle.supported] == ["quark"]
    platforms = {name for name, _ in bundle.unsupported}
    assert platforms == {"百度", "迅雷", "光鸭"}


def test_extract_text_link_inside_parentheses():
    """真实转发形如：链接： 点击跳转(https://115cdn.com/s/xxx?password=abcd)"""
    bundle = extract_links(SAMPLE_CIKE)
    assert len(bundle.supported) == 1
    link = bundle.supported[0]
    assert link.platform == "p115"
    assert link.share_code == "swlsevz3wvh"
    assert link.password == "abcd"
    assert link.password_source == "url"


def test_extract_promo_links_are_ignored():
    bundle = extract_links(SAMPLE_CIKE)
    assert bundle.ignored >= 4
    assert not bundle.telegraph


def test_extract_telegraph_bucket():
    bundle = extract_links(SAMPLE_FENGSHENG)
    assert bundle.telegraph == ("https://telegra.ph/风生水起-2026-12-06",)
    assert not bundle.supported


def test_extract_url_trailing_fragment_cleaned():
    bundle = extract_links("115：https://115cdn.com/s/swlsvlu3wvh?password=mf78#")
    assert bundle.supported[0].url == "https://115cdn.com/s/swlsvlu3wvh?password=mf78"
    assert bundle.supported[0].password == "mf78"


def test_extract_password_from_text_when_url_lacks_it():
    bundle = extract_links("夸克：https://pan.quark.cn/s/abcdefgh\n提取码：q1w2")
    link = bundle.supported[0]
    assert link.password == "q1w2"
    assert link.password_source == "text"
    assert link.url == "https://pan.quark.cn/s/abcdefgh?pwd=q1w2"


def test_extract_password_from_text_for_115_uses_password_param():
    """p115client 的 share_extract_payload 只认 password 查询参数。"""
    bundle = extract_links("https://115cdn.com/s/swls58a3zrk\n访问码：t58d")
    link = bundle.supported[0]
    assert link.url.endswith("?password=t58d"), link.url
    assert link.password == "t58d"


def test_extract_offline_links():
    magnet = ("magnet:?xt=urn:btih:" + "a" * 40 + "&dn=Some.Show.S01E01.2160p.mkv")
    bundle = extract_links(f"资源：{magnet}\n{('ed2k://|file|a.mkv|1024|' + 'b' * 32 + '|/')}")
    assert [link.platform for link in bundle.supported] == ["magnet", "ed2k"]
    assert bundle.supported[0].share_code == "Some.Show.S01E01.2160p.mkv"


def test_extract_rejects_malformed_share_links():
    bundle = extract_links("https://pan.quark.cn/s/  https://115cdn.com/  https://115.com/")
    assert bundle.supported == ()
    assert bundle.is_empty
    # 空密码参数不应被当成访问码
    bare = extract_links("https://115cdn.com/s/abc?password=")
    assert bare.supported[0].password == ""
    assert bare.supported[0].password_source == ""


def test_extract_empty_text():
    bundle = extract_links("")
    assert bundle.is_empty and bundle.ignored == 0


def test_extract_password_never_leaks_across_platforms():
    """同帖多平台时，百度链接的 pwd 不能安到夸克链接上。"""
    bundle = extract_links(SAMPLE_AIZHIHUO)
    quark = [link for link in bundle.supported if link.platform == "quark"][0]
    assert quark.password == "", quark
    assert "pwd=Yu88" not in quark.url
    assert extract_text_password(strip_noise(SAMPLE_AIZHIHUO)) == ""


def test_text_password_helper():
    assert extract_text_password("提取码：ab12") == "ab12"
    assert extract_text_password("访问码: t58d") == "t58d"
    assert extract_text_password("没有访问码") == ""


def test_labels():
    assert route_rules.kind_label(TV) == "剧集"
    assert route_rules.kind_label(MOVIE) == "电影"
    assert route_rules.kind_label(None) == "未识别"
    assert route_rules.platform_label("quark") == "夸克"
    assert route_rules.supported_platforms(
        extract_links(SAMPLE_AIZHIHUO).supported
    ) == ("quark",)


if __name__ == "__main__":
    test_real_samples_classified()
    test_real_samples_short_circuit_share_probe()
    test_movie_by_title_year_without_episode_marker()
    test_trailing_episode_range_counts_as_tv()
    test_episode_range_rejects_bitrate_and_framerate()
    test_date_in_url_never_becomes_episode_range()
    test_undetermined_text_stays_undetermined()
    test_movie_tag_signal_wins_over_emoji_noise()
    test_tmdb_hint_from_telegraph_page()
    test_display_title_handles_bare_links()
    test_footer_buttons_do_not_look_like_episode_marker()
    test_title_line_prefix_removed()
    test_share_season_folder_decides_tv()
    test_share_episode_files_decide_tv()
    test_share_single_video_decides_movie()
    test_share_multi_version_decides_movie()
    test_share_bare_folder_is_undetermined()
    test_weak_text_movie_overridden_by_share_tv()
    test_strong_text_never_probed_for_share()
    test_default_kind_used_when_everything_undetermined()
    test_extract_multi_platform_filters_unsupported()
    test_extract_text_link_inside_parentheses()
    test_extract_promo_links_are_ignored()
    test_extract_telegraph_bucket()
    test_extract_url_trailing_fragment_cleaned()
    test_extract_password_from_text_when_url_lacks_it()
    test_extract_password_from_text_for_115_uses_password_param()
    test_extract_password_never_leaks_across_platforms()
    test_extract_offline_links()
    test_extract_rejects_malformed_share_links()
    test_extract_empty_text()
    test_text_password_helper()
    test_labels()
    print("route rules tests: OK")
