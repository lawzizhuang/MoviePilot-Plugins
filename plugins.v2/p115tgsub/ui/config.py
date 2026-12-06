"""115 TG 订阅追更插件配置与操作页面。"""
import copy
from typing import Any, Dict, List, Tuple

from app.core.config import settings


class UIConfig:
    @staticmethod
    def get_form() -> Tuple[List[dict], Dict[str, Any]]:
        form = [{
            "component": "VForm",
            "content": [
                {
                    "component": "VRow",
                    "content": [{
                        "component": "VCol", "props": {"cols": 12}, "content": [{
                            "component": "VAlert", "props": {
                                "type": "info", "variant": "tonal",
                                "text": "两条独立入口：① 订阅追更（cron）按订阅补齐缺失内容，115 分享优先、夸克为第二顺位；② 主动转发（Telegram）按消息里的链接平台分流到接收目录，不动订阅。Telegram 公开频道先按订阅标题筛选候选；115 分享、Telegram 正文直链、4K Monitor 匿名免费磁力和 SeedHub 公开磁力均可进入定向 115 离线下载，均无可用资源时才尝试夸克转存；夸克转存成功后由 SmartStrm 在本地增量生成 STRM。"
                            }
                        }]
                    }]
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 2}, "content": [{"component": "VSwitch", "props": {"model": "enabled", "label": "启用插件"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 2}, "content": [{"component": "VSwitch", "props": {"model": "notify", "label": "发送通知"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSwitch", "props": {"model": "bot_transfer_enabled", "label": "启用Bot手动转存（/tv /movie /qtv /qmovie /18）"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 8}, "content": [{"component": "VTextField", "props": {"model": "bot_transfer_users", "label": "允许转存的Bot用户ID", "hint": "逗号或空格分隔；留空拒绝所有命令。遵守测试模式，直接投递接收根目录；不识别媒体、不修改订阅，整理由外部监控负责。", "persistent-hint": True}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VSwitch", "props": {"model": "onlyonce", "label": "保存后立即运行一次"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 5}, "content": [{"component": "VCronField", "props": {
                            "model": "cron", "label": "执行周期（Cron）", "placeholder": "30 */8 * * *",
                            "hint": "为降低 Telegram 与 115 风控，最短执行间隔为 8 小时。", "persistent-hint": True
                        }}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSwitch", "props": {"model": "adult_transfer_enabled", "label": "启用 /18 转存（115）", "hint": "默认关闭；需同时开启Bot手动转存。仅转存/离线到下方目录，不做刮削与整理。", "persistent-hint": True}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 8}, "content": [{"component": "VTextField", "props": {"model": "adult_save_path", "label": "/18 目标目录（115）", "placeholder": "/我的接收/MoviePilot-TG/Adult"}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [{
                        "component": "VCol", "props": {"cols": 12}, "content": [{
                            "component": "VAlert", "props": {
                                "type": "warning", "variant": "tonal",
                                "text": "默认复用“115网盘STRM助手（P115StrmHelper）”已保存的 Cookie，与现有 STRM/转存链路保持一致；无需重复录入。也可按需改为复用115网盘储存（P115Disk），或使用本插件独立 Cookie。Cookie、分享密码不会写入通知。首次请使用测试订阅与测试目录验证。"
                            }
                        }]
                    }]
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSelect", "props": {
                            "model": "cookie_source", "label": "115 凭据来源", "items": [
                                {"title": "复用 115网盘STRM助手（推荐）", "value": "p115strmhelper"},
                                {"title": "复用 115网盘储存", "value": "p115disk"},
                                {"title": "本插件独立 Cookie", "value": "local"},
                            ],
                            "hint": "默认读取 P115StrmHelper 配置中的 cookies；P115Disk 使用 cookie 字段。两种复用模式均不复制、不展示凭据。", "persistent-hint": True,
                        }}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "save_path", "label": "电视剧转存目录", "placeholder": "/我的接收/MoviePilot-TG/TV"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "movie_save_path", "label": "电影转存目录", "placeholder": "/我的接收/MoviePilot-TG/Movie"}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12}, "content": [{"component": "VTextField", "props": {
                            "model": "cookies", "label": "115 Cookie（仅独立模式使用）", "type": "password",
                            "placeholder": "UID=...; CID=...; SEID=...", "hint": "凭据来源为任一“复用”模式时，此项会被忽略。", "persistent-hint": True,
                        }}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [{
                        "component": "VCol", "props": {"cols": 12}, "content": [{
                            "component": "VAlert", "props": {
                                "type": "info", "variant": "tonal",
                                "text": "115 离线下载：仅处理 Telegram 公开消息正文直接包含的 ED2K 或磁力链接，并显式保存至上方电视剧/电影转存目录；提交任务不算成功，只有目标目录确认出现媒体文件才更新订阅。"
                            }
                        }]
                    }]
                },
                {
                    "component": "VRow",
                    "content": [{
                        "component": "VCol", "props": {"cols": 12}, "content": [{
                            "component": "VAlert", "props": {
                                "type": "info", "variant": "tonal",
                                "text": "4K Monitor：仅以 MoviePilot 已确认的 TMDB ID 精确查询站内资源，仅接受匿名免费、未锁定候选；不登录、不使用 Cookie、不消耗会员或 credits、不调用解锁接口。电影可处理单资源；电视剧仅处理标题明确匹配当前待补季集的资源。遇到 403/429 本轮立即停止。"
                            }
                        }]
                    }]
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VSwitch", "props": {"model": "fourkmonitor_enabled", "label": "启用 4K Monitor 匿名免费磁力", "hint": "每轮按 TMDB ID 自动检查；仅免费未锁定候选，位于 Telegram 直链之后、SeedHub 之前。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VSwitch", "props": {"model": "dmhy_rss_enabled", "label": "启用DMHY动漫RSS补充源", "hint": "默认关闭；仅AniList已识别动画TV。单集与季度全集RSS各每轮至多读取一次，位于其他离线源之后。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "dmhy_rss_timeout", "label": "DMHY RSS请求超时（秒）", "type": "number", "placeholder": "20"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "dmhy_rss_interval_seconds", "label": "DMHY RSS请求最小间隔（秒）", "type": "number", "placeholder": "5"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "dmhy_rss_keyword_budget", "label": "每轮作品关键词RSS上限", "type": "number", "placeholder": "6", "hint": "主名、原名各一次；命中后不再读滚动Feed。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 12}, "content": [{"component": "VSwitch", "props": {"model": "dmhy_rss_use_proxy", "label": "DMHY RSS使用MoviePilot HTTP代理", "hint": "默认关闭并直连。仅提取BTIH并移除RSS tracker；仅在AniList动画身份、标题、季集、过滤器均通过后，才进入现有115离线待确认队列。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "fourkmonitor_timeout", "label": "4K Monitor 请求超时（秒）", "type": "number", "placeholder": "20"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "fourkmonitor_max_candidates", "label": "单次最多免费候选数", "type": "number", "placeholder": "3"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "fourkmonitor_interval_seconds", "label": "请求最小间隔（秒）", "type": "number", "placeholder": "2"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 12}, "content": [{"component": "VSwitch", "props": {"model": "fourkmonitor_use_proxy", "label": "4K Monitor 使用 MoviePilot HTTP 代理", "hint": "默认关闭并直连；仅在容器直连失败时开启。403/429 或无效响应会停止本轮后续检查。", "persistent-hint": True}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VSwitch", "props": {"model": "seedhub_enabled", "label": "启用 SeedHub 公开磁力资源", "hint": "需同时启用上方 115 ED2K / 磁力离线下载；仅在 Telegram、4K Monitor 均无可用候选时尝试。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "seedhub_channel", "label": "SeedHub Telegram 公开频道", "placeholder": "seedhub_pro"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "seedhub_timeout", "label": "SeedHub 请求超时（秒）", "type": "number", "placeholder": "20"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "seedhub_max_candidates", "label": "单次最多检查磁力候选数", "type": "number", "placeholder": "5"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 12}, "content": [{"component": "VSwitch", "props": {"model": "seedhub_use_proxy", "label": "SeedHub 使用 MoviePilot HTTP 代理", "hint": "默认关闭并直连；仅在容器直连 SeedHub 失败时启用。Telegram 公开搜索仍使用 MoviePilot HTTP 代理。", "persistent-hint": True}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSwitch", "props": {"model": "offline_enabled", "label": "启用 115 ED2K / 磁力离线下载", "hint": "115 分享无可用资源时尝试；默认关闭。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "offline_max_per_sync", "label": "单次最大新建离线任务数", "type": "number", "placeholder": "5"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "offline_max_wait_hours", "label": "离线任务最长等待（小时）", "type": "number", "placeholder": "24", "hint": "超时后释放该订阅的夸克链路（追更第二顺位）。"}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VSwitch", "props": {"model": "quark_enabled", "label": "启用夸克链路", "hint": "订阅追更中作为 115 之后的第二顺位；转发分流中按链接平台独立使用。关闭后两条入口都不会走夸克。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "quark_timeout", "label": "夸克请求超时（秒）", "type": "number", "placeholder": "30"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "quark_risk_cooldown", "label": "夸克风控冷却（秒）", "type": "number", "placeholder": "1800", "hint": "遇到“频繁/风控/限制/封禁”时停止转存的时长。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VTextField", "props": {"model": "batch_size", "label": "批量转存大小", "type": "number", "placeholder": "10"}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 6}, "content": [{"component": "VTextField", "props": {"model": "quark_save_path", "label": "夸克电视剧转存目录", "placeholder": "/夸克接收/MoviePilot-TG/TV", "hint": "SmartStrm 的夸克驱动任务需能扫描到该目录；订阅追更与转发分流共用。", "persistent-hint": True}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 6}, "content": [{"component": "VTextField", "props": {"model": "quark_movie_save_path", "label": "夸克电影转存目录", "placeholder": "/夸克接收/MoviePilot-TG/Movie"}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [{
                        "component": "VCol", "props": {"cols": 12}, "content": [{
                            "component": "VAlert", "props": {
                                "type": "info", "variant": "tonal",
                                "text": "SmartStrm 后处理：夸克文件转存并二次确认存在后，本插件调用 SmartStrm Webhook 增量生成目标目录的 STRM。Webhook 地址从 SmartStrm“系统设置-Webhook”获取；只读测试不会触发任务。失败仅进入待重试队列，绝不重复网盘转存。"
                            }
                        }]
                    }]
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSwitch", "props": {"model": "strm_enabled", "label": "启用 SmartStrm 增量 STRM 后处理", "hint": "需要夸克转存目录与 SmartStrm 任务可访问。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "smartstrm_task", "label": "SmartStrm 任务名", "placeholder": "tv,movie", "hint": "逗号分隔多个任务名。", "persistent-hint": True}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "strm_retry_max", "label": "Webhook 最大重试次数", "type": "number", "placeholder": "5"}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 6}, "content": [{"component": "VTextField", "props": {"model": "smartstrm_webhook_url", "label": "SmartStrm Webhook 地址", "type": "password", "placeholder": "https://smartstrm:8024/api/webhook/...", "hint": "敏感凭据：仅保存在 MoviePilot 配置中，不写入日志、通知或仓库。", "persistent-hint": True}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 6}, "content": [{"component": "VTextField", "props": {"model": "smartstrm_xlist_path_fix", "label": "OpenList 路径映射（可选）", "placeholder": "/quark:/", "hint": "SmartStrm 使用夸克网盘驱动时留空；使用 OpenList 驱动时填“挂载路径:夸克根目录”。"}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VSwitch", "props": {"model": "local_catalog_enabled", "label": "启用本地资源表（115／夸克）"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 9}, "content": [{"component": "VTextField", "props": {"model": "local_catalog_path", "label": "私有 Excel 容器内路径", "placeholder": "/config/resource_catalogs/影巢资源分享备份-20260905.xlsx", "hint": "只读分享明细表，自动排除删除记录；每种网盘最多10个本地候选，真实文件仍须校验。文件变化后自动刷新；首版不导入ED2K或其他网盘。", "persistent-hint": True}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VSwitch", "props": {"model": "telegram_enabled", "label": "启用 Telegram 公开频道搜索"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 9}, "content": [{"component": "VTextarea", "props": {
                            "model": "telegram_channels", "label": "Telegram 公开频道（每行一个）", "rows": 3,
                            "placeholder": "QukanMovie\nlsp115\nvip115hot", "hint": "仅支持公开频道；不支持私有频道、邀请链接或 Telegram 登录会话。", "persistent-hint": True
                        }}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "telegram_timeout", "label": "Telegram/Telegraph 超时（秒）", "type": "number", "placeholder": "20"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "telegram_max_results", "label": "每频道最多检查消息数", "type": "number", "placeholder": "10"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "telegram_max_telegraph_pages", "label": "每频道最多 Telegraph 二跳数", "type": "number", "placeholder": "3", "hint": "仅在消息没有直接 115 链接时触发。", "persistent-hint": True}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [{
                        "component": "VCol", "props": {"cols": 12}, "content": [{
                            "component": "VAlert", "props": {
                                "type": "info", "variant": "tonal",
                                "text": "Telegram 只访问公开搜索页 https://t.me/s/<频道>?q=<片名>。每行填写一个频道用户名或公开 t.me 链接；lsp115 等“查看资源”频道会按限额访问对应 Telegraph 页面。"
                            }
                        }]
                    }]
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSwitch", "props": {"model": "dry_run", "label": "测试模式（只验证，不转存）", "hint": "首次使用必须保持开启。关闭后才会实际转存：订阅追更会写订阅进度并触发 SmartStrm；转发分流只投递到接收目录、不动订阅。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "max_transfer_per_sync", "label": "单次同步最大转存文件数", "type": "number", "placeholder": "20"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSwitch", "props": {"model": "skip_other_season_dirs", "label": "跳过其他季目录", "hint": "减少网盘 API 调用；搜索不到时可关闭。"}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [{
                        "component": "VCol", "props": {"cols": 12}, "content": [{
                            "component": "VAlert", "props": {
                                "type": "info", "variant": "tonal",
                                "text": "订阅范围：自动读取并处理全部 MoviePilot 待处理订阅（状态 N、R），无需在本插件重复勾选。首次请保持测试模式开启，并使用独立测试转存目录。"
                            }
                        }]
                    }]
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VSwitch", "props": {"model": "auto_route_enabled", "label": "启用转发自动分流"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VSelect", "props": {"model": "auto_route_default_kind", "label": "无法识别时投递到", "items": [{"title": "按识别结果（剧集优先）", "value": ""}, {"title": "剧集目录", "value": "tv"}, {"title": "电影目录", "value": "movie"}]}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 2}, "content": [{"component": "VTextField", "props": {"model": "auto_route_max_links", "label": "单条最多处理链接", "type": "number"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 2}, "content": [{"component": "VTextField", "props": {"model": "auto_route_max_pending", "label": "待处理队列上限", "type": "number"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 12}, "content": [{"component": "VSwitch", "props": {"model": "auto_route_takeover_peer", "label": "接管同一条消息里的第三方分享处理", "hint": "P115StrmHelper 也会监听用户消息里的 115 分享链接：未配「网盘整理」时它会逐条回复「配置错误！请先进入插件界面配置网盘整理」，配置了则与本插件重复转存。开启本项会在自动分流启用期间暂停它的这项自动处理（其 /p115_add_share 命令不受影响），关闭后两边都会处理同一条消息。", "persistent-hint": True}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 12}, "content": [{"component": "VTextarea", "props": {"model": "auto_route_deny_keywords", "label": "自动分流排除关键词（每行一个）", "rows": 2, "placeholder": "成人\n无码\n探花", "hint": "命中即跳过并提示使用 /18；留空使用内置默认词表。白名单用户在 Telegram 私聊直接转发频道帖即可，插件自行判断 115/夸克 链路与剧集/电影类型，落对应接收根目录；不识别片名、不改名、不修改订阅。", "persistent-hint": True}}]},
                    ],
                },
                {
                    "component": "VRow",
                    "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "auto_route_max_items", "label": "单分享最多顶层项目", "type": "number", "hint": "仅约束转发分流：一个分享的顶层项目超过此数就拒绝，避免误转整季合集。留空沿用「本轮转存上限」。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSwitch", "props": {"model": "auto_route_trigger_strm", "label": "分流转存后立即触发 STRM", "hint": "关闭后只能等 SmartStrm 的定时全量任务（默认每天 04:14），媒体库要隔一夜才看得到。仅对已配置 Webhook 的链路生效。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSwitch", "props": {"model": "auto_route_organize", "label": "转存后按语义重建目录", "hint": "仅夸克：把「<标题> (<年份>) [tmdbid=x]/Season NN/<标题>.SxxExx.ext」建好并移动改名。分享顶层名常是 爱-QK-6071-e97dd5 这类无意义串，不改名 Emby 刮不到。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VSwitch", "props": {"model": "auto_route_organize_tmdb", "label": "目录追加 [tmdbid=xxx]", "hint": "用正文标题+年份查 TMDB；类型或年份不一致时放弃标记（实测「爱之火(2026)」会被识别成 2017 年的同名剧），只用标题+年份。"}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 4}, "content": [{"component": "VTextField", "props": {"model": "auto_route_strm_task", "label": "分流使用的 SmartStrm 任务", "placeholder": "留空沿用下方任务", "hint": "逗号分隔；留空则使用「SmartStrm 后处理」里配置的任务名。SmartStrm 会按 savepath 自行过滤。"}}]},
                    ],
                },
            ],
        }]

        def settings_card(title: str, icon: str, content: List[dict], color: str = "primary") -> dict:
            return {
                "component": "VCard", "props": {"class": "mb-4", "variant": "outlined"},
                "content": [
                    {"component": "VCardTitle", "props": {"class": "d-flex align-center py-3"}, "content": [
                        {"component": "VIcon", "props": {"color": color, "class": "mr-2"}, "text": icon},
                        {"component": "span", "props": {"class": "text-subtitle-1 font-weight-bold"}, "text": title},
                    ]},
                    {"component": "VCardText", "props": {"class": "pt-0"}, "content": content},
                ],
            }

        def source_panel(title: str, icon: str, description: str, content: List[dict], color: str) -> dict:
            return {
                "component": "VExpansionPanel",
                "content": [
                    {"component": "VExpansionPanelTitle", "content": [
                        {"component": "VIcon", "props": {"color": color, "class": "mr-3"}, "text": icon},
                        {"component": "div", "content": [
                            {"component": "div", "props": {"class": "font-weight-bold"}, "text": title},
                            {"component": "div", "props": {"class": "text-caption text-medium-emphasis"}, "text": description},
                        ]},
                    ]},
                    {"component": "VExpansionPanelText", "content": content},
                ],
            }

        blocks = form[0]["content"]

        def _walk(node: Any):
            if isinstance(node, dict):
                yield node
                yield from _walk(node.get("content"))
            elif isinstance(node, list):
                for item in node:
                    yield from _walk(item)

        def _first_model(node: Any) -> str:
            for sub in _walk(node):
                model = (sub.get("props") or {}).get("model")
                if isinstance(model, str) and model:
                    return model
            return ""

        def _plain(text: str) -> dict:
            return {"component": "div",
                    "props": {"class": "text-body-2 text-medium-emphasis mb-3"},
                    "text": text}

        def _fit(items: List[dict]) -> List[dict]:
            """按字段数均分 12 列；同一列定义会被多张卡片复用，必须深拷贝。"""
            total = max(1, len(items))
            width = max(2, 12 // total)
            fitted = []
            for item in items:
                node = copy.deepcopy(item)
                props = node.setdefault("props", {})
                props["cols"] = 12 if total == 1 else width
                props["md"] = 12 if total == 1 else width
                fitted.append(node)
            return fitted

        # 按字段名索引每一列的原始定义（保留 label/hint，不再依赖 blocks 下标）
        fields: Dict[str, dict] = {}
        extras: List[dict] = []
        for block in blocks:
            rows = [row for row in block.get("content") or [] if isinstance(row, dict)]
            if not any(row.get("component") == "VCol" for row in rows):
                extras.append(block)
                continue
            for row in rows:
                model = _first_model(row) if row.get("component") == "VCol" else ""
                if model:
                    fields.setdefault(model, row)

        def row(*models: str) -> dict:
            picked = [fields[model] for model in models if model in fields]
            return {"component": "VRow", "content": _fit(picked)}

        def group(*models: str) -> List[dict]:
            rows: List[dict] = []
            pending: List[str] = []
            for model in models:
                if model in fields:
                    pending.append(model)
                    if len(pending) == 3:
                        rows.append(row(*pending))
                        pending = []
            if pending:
                rows.append(row(*pending))
            return rows

        form = [{
            "component": "VForm",
            "content": [
                # 顶部总览：两个入口并列，不再只描述订阅追更
                blocks[0],

                settings_card("运行开关", "mdi-power", [
                    row("enabled", "dry_run", "notify"),
                    row("onlyonce", "cron"),
                ]),

                settings_card("主动入口：转发分流 / 手动命令", "mdi-send-outline", [
                    _plain("白名单用户在 Telegram 私聊直接转发频道帖，插件按正文里的链接平台自行分流；"
                           "/tv /qtv /qmovie /18 为强制指定，两者共用同一份白名单与去重记录。"
                           "此入口只把内容投递到接收目录，不修改订阅。"),
                    row("bot_transfer_enabled", "bot_transfer_users"),
                    row("auto_route_enabled", "auto_route_default_kind"),
                    row("auto_route_max_links", "auto_route_max_items", "auto_route_max_pending"),
                    row("auto_route_trigger_strm", "auto_route_strm_task"),
                    row("auto_route_organize", "auto_route_organize_tmdb", "auto_route_takeover_peer"),
                    row("auto_route_deny_keywords"),
                    row("adult_transfer_enabled", "adult_save_path"),
                ], "info"),

                settings_card("订阅追更", "mdi-calendar-sync-outline", [
                    _plain("按 MoviePilot 待处理订阅搜索并补齐缺失内容：115 分享优先，夸克链路作为第二顺位。"
                           "本入口会写入订阅进度与整理记录；夸克转存成功后会立即触发 SmartStrm。"),
                    row("max_transfer_per_sync", "skip_other_season_dirs", "batch_size"),
                    row("quark_enabled", "quark_timeout", "quark_risk_cooldown"),
                    row("offline_enabled", "offline_max_per_sync", "offline_max_wait_hours"),
                ]),

                settings_card("接收目录", "mdi-folder-multiple-outline", [
                    _plain("115 与夸克各自维护剧集/电影目录；订阅追更与转发分流共用这四个目录，"
                           "需要隔离时请改用不同的分发策略，避免同名目录被两条链路同时写入。"),
                    row("save_path", "movie_save_path"),
                    row("quark_save_path", "quark_movie_save_path"),
                ], "success"),

                settings_card("凭据", "mdi-key-outline", [
                    row("cookie_source"),
                    row("cookies"),
                ], "warning"),

                {
                    "component": "VExpansionPanels", "props": {"variant": "accordion", "class": "mb-4"},
                    "content": [
                        source_panel("Telegram 与本地资源表", "mdi-send", "公开搜索页、Telegraph 二跳与本地资源表", [
                            blocks[18],
                            *group("telegram_enabled", "telegram_channels", "telegram_timeout",
                                   "telegram_max_results", "telegram_max_telegraph_pages"),
                            *group("local_catalog_enabled", "local_catalog_path"),
                        ], "primary"),
                        source_panel("磁力与离线补充", "mdi-magnet", "115 离线、4K Monitor 与 SeedHub 的受控磁力来源", [
                            blocks[6], blocks[7],
                            *group("fourkmonitor_enabled", "fourkmonitor_timeout", "fourkmonitor_max_candidates",
                                   "fourkmonitor_interval_seconds", "fourkmonitor_use_proxy"),
                            *group("dmhy_rss_enabled", "dmhy_rss_timeout", "dmhy_rss_interval_seconds",
                                   "dmhy_rss_keyword_budget", "dmhy_rss_use_proxy"),
                            *group("seedhub_enabled", "seedhub_channel", "seedhub_timeout",
                                   "seedhub_max_candidates", "seedhub_use_proxy"),
                        ], "secondary"),
                        source_panel("SmartStrm 后处理", "mdi-file-link", "转存确认后按目标目录增量生成 STRM", [
                            blocks[13],
                            *group("strm_enabled", "strm_retry_max"),
                            *group("smartstrm_webhook_url"),
                            *group("smartstrm_task", "smartstrm_xlist_path_fix"),
                        ], "info"),
                    ],
                },
            ],
        }]

        defaults = {
            "bot_transfer_enabled": False, "bot_transfer_users": "",
            "auto_route_enabled": False, "auto_route_default_kind": "",
            "auto_route_max_links": 3, "auto_route_max_pending": 10,
            "auto_route_deny_keywords": "", "auto_route_takeover_peer": True,
            "auto_route_max_items": 0, "auto_route_trigger_strm": True, "auto_route_strm_task": "",
            "auto_route_organize": True, "auto_route_organize_tmdb": True,
            "adult_transfer_enabled": False, "adult_save_path": "/我的接收/MoviePilot-TG/Adult",
            "enabled": False, "notify": True, "onlyonce": False, "cron": "30 */8 * * *",
            "cookie_source": "p115strmhelper", "cookies": "", "save_path": "/我的接收/MoviePilot-TG/TV", "movie_save_path": "/我的接收/MoviePilot-TG/Movie",
            "local_catalog_enabled": False, "local_catalog_path": "",
            "telegram_enabled": True, "telegram_channels": "QukanMovie\nlsp115\nvip115hot",
            "telegram_timeout": 20, "telegram_max_results": 10, "telegram_max_telegraph_pages": 3,
            "max_transfer_per_sync": 20, "batch_size": 10, "skip_other_season_dirs": True, "dry_run": True,
            "offline_enabled": False, "offline_max_per_sync": 5, "offline_max_wait_hours": 24,
            "seedhub_enabled": False, "seedhub_channel": "seedhub_pro", "seedhub_timeout": 20, "seedhub_max_candidates": 5,
            "seedhub_use_proxy": False,
            "fourkmonitor_enabled": True, "fourkmonitor_timeout": 20, "fourkmonitor_max_candidates": 3,
            "fourkmonitor_interval_seconds": 2, "fourkmonitor_use_proxy": False,
            "dmhy_rss_enabled": False, "dmhy_rss_timeout": 20, "dmhy_rss_interval_seconds": 5, "dmhy_rss_use_proxy": False, "dmhy_rss_keyword_budget": 6,
            "quark_enabled": False, "quark_timeout": 30, "quark_risk_cooldown": 1800,
            "quark_save_path": "/夸克接收/MoviePilot-TG/TV", "quark_movie_save_path": "/夸克接收/MoviePilot-TG/Movie",
            "strm_enabled": False, "smartstrm_webhook_url": "", "smartstrm_task": "tv,movie",
            "smartstrm_xlist_path_fix": "", "strm_retry_max": 5,
        }
        return form, defaults

    @staticmethod
    def get_page(
        history: List[Dict[str, Any]], run_status: Dict[str, Any] = None,
        progress_audit: Dict[str, Any] = None,
    ) -> List[dict]:
        """插件详情页：提供即时操作入口与最近一轮脱敏运行概览。"""
        history = history or []
        status = run_status or {}
        progress_audit = progress_audit or {}
        failures = status.get("quark_failures") or {}
        failure_names = {
            "share_expired": "分享失效", "password_invalid": "访问码异常", "access_denied": "访问受限",
            "risk_limited": "风控限制", "network_error": "网络异常", "api_error": "接口异常",
            "empty_share": "空分享", "no_matching_episode": "无目标集", "suppressed_duplicate": "本轮重复抑制",
        }
        failure_text = "、".join(
            f"{failure_names.get(key, key)} {value}" for key, value in failures.items() if value
        ) or "无"
        strm = status.get("strm") or {}
        offline = status.get("offline") or {}
        media = status.get("media") or {}
        media_lines = [f"{title}：{stage}" for title, stage in list(media.items())[-5:]]
        recent_count = len(history)
        run_result = str(status.get("result") or "尚未运行")
        run_color = "success" if run_result == "完成" else "warning" if "未发现" in run_result else "error" if "失败" in run_result else "info"
        run_time = status.get("finished_at") or status.get("started_at") or "暂无运行记录"
        transferred_total = int(status.get("transferred_115") or 0) + int(status.get("transferred_quark") or 0)
        telegram_candidates = int(status.get("telegram_raw_candidates") or 0)
        quark_candidates = int(status.get("quark_candidates") or 0)

        def metric_card(label: str, value: str, icon: str, color: str, hint: str = "") -> dict:
            return {
                "component": "VCol", "props": {"cols": 6, "sm": 3},
                "content": [{
                    "component": "VCard", "props": {"variant": "tonal", "color": color, "class": "h-100"},
                    "content": [{
                        "component": "VCardText", "props": {"class": "pa-3"},
                        "content": [
                            {"component": "VIcon", "props": {"size": "small", "class": "mb-2"}, "text": icon},
                            {"component": "div", "props": {"class": "text-h6 font-weight-bold"}, "text": value},
                            {"component": "div", "props": {"class": "text-caption"}, "text": label},
                            *([{ "component": "div", "props": {"class": "text-caption text-medium-emphasis mt-1"}, "text": hint}] if hint else []),
                        ],
                    }],
                }],
            }

        source_chips = [
            {"component": "VChip", "props": {"size": "small", "variant": "tonal", "color": "info", "class": "mr-2 mb-2"}, "text": f"Telegram {telegram_candidates} 候选"},
            {"component": "VChip", "props": {"size": "small", "variant": "tonal", "color": "secondary", "class": "mr-2 mb-2"}, "text": f"夸克 {quark_candidates} 候选"},
            {"component": "VChip", "props": {"size": "small", "variant": "tonal", "color": "warning", "class": "mr-2 mb-2"}, "text": f"离线待确认 {offline.get('pending', 0)}"},
            {"component": "VChip", "props": {"size": "small", "variant": "tonal", "color": "success", "class": "mr-2 mb-2"}, "text": f"离线已确认 {offline.get('completed', 0)}"},
        ]
        run_dashboard = {
            "component": "VCard", "props": {"class": "mb-3", "variant": "outlined"},
            "content": [
                {"component": "VCardTitle", "props": {"class": "d-flex align-center py-3"}, "content": [
                    {"component": "VIcon", "props": {"color": "primary", "class": "mr-2"}, "text": "mdi-view-dashboard-outline"},
                    {"component": "span", "props": {"class": "text-subtitle-1 font-weight-bold"}, "text": "订阅追更运行概览"},
                    {"component": "VSpacer"},
                    {"component": "VChip", "props": {"color": run_color, "size": "small", "variant": "tonal"}, "text": run_result},
                ]},
                {"component": "VCardText", "props": {"class": "pt-0"}, "content": [
                    {"component": "div", "props": {"class": "text-caption text-medium-emphasis mb-3"}, "text": f"最近完成：{run_time}"},
                    {"component": "VRow", "content": [
                        metric_card("待处理订阅", f"{status.get('subscribe_count', 0)}", "mdi-playlist-check", "primary"),
                        metric_card("本轮转存", f"{transferred_total}", "mdi-cloud-check-outline", "success", f"115 {status.get('transferred_115', 0)} · 夸克 {status.get('transferred_quark', 0)}"),
                        metric_card("离线待确认", f"{offline.get('pending', 0)}", "mdi-cloud-clock-outline", "warning", f"已确认 {offline.get('completed', 0)}"),
                        metric_card("历史记录", f"{recent_count}", "mdi-history", "secondary", f"SmartStrm 成功 {strm.get('triggered', 0)}"),
                    ]},
                    {"component": "VDivider", "props": {"class": "my-3"}},
                    {"component": "VRow", "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 7}, "content": [
                            {"component": "div", "props": {"class": "text-caption text-medium-emphasis mb-2"}, "text": "来源与队列"},
                            {"component": "div", "content": source_chips},
                            {"component": "div", "props": {"class": "text-caption text-medium-emphasis mt-1"}, "text": f"夸克跳过：{failure_text} · SmartStrm 失败 {strm.get('failed', 0)} / 停滞 {strm.get('stalled', 0)}"},
                        ]},
                        {"component": "VCol", "props": {"cols": 12, "md": 5}, "content": [
                            {"component": "div", "props": {"class": "text-caption text-medium-emphasis mb-2"}, "text": "最近媒体状态"},
                            {"component": "div", "props": {"class": "text-body-2"}, "text": "；".join(media_lines) if media_lines else "本轮没有新增转存记录"},
                            *([{ "component": "div", "props": {"class": "text-caption text-error mt-2"}, "text": f"最近异常：{status['last_error']}"}] if status.get("last_error") else []),
                        ]},
                    ]},
                ]},
            ],
        }
        recent_history_rows = []
        for item in reversed(history[-8:]):
            media_label = str(item.get("title") or "未知媒体")
            if item.get("season"):
                media_label += f" · S{int(item.get('season') or 0):02d}"
            if item.get("episode"):
                media_label += f"E{int(item.get('episode') or 0):02d}"
            success = str(item.get("status") or "") == "成功"
            recent_history_rows.append({
                "component": "tr", "content": [
                    {"component": "td", "props": {"class": "py-3"}, "content": [{"component": "div", "props": {"class": "font-weight-medium"}, "text": media_label}, {"component": "div", "props": {"class": "text-caption text-medium-emphasis"}, "text": str(item.get("type") or "媒体")}]},
                    {"component": "td", "props": {"class": "py-3 text-no-wrap"}, "content": [{"component": "VChip", "props": {"size": "small", "color": "success" if success else "error", "variant": "tonal"}, "text": "成功" if success else "失败"}]},
                    {"component": "td", "props": {"class": "py-3 text-no-wrap text-caption text-medium-emphasis"}, "text": str(item.get("time") or "—")},
                ],
            })
        history_card = {
            "component": "VCard", "props": {"class": "mb-3", "variant": "outlined"},
            "content": [
                {"component": "VCardTitle", "props": {"class": "d-flex align-center py-3"}, "content": [
                    {"component": "VIcon", "props": {"color": "secondary", "class": "mr-2"}, "text": "mdi-history"},
                    {"component": "span", "props": {"class": "text-subtitle-1 font-weight-bold"}, "text": "最近转存记录"},
                    {"component": "VSpacer"},
                    {"component": "VChip", "props": {"size": "small", "variant": "tonal"}, "text": f"共 {recent_count} 条"},
                ]},
                ({"component": "VTable", "props": {"density": "comfortable", "class": "text-body-2"}, "content": [{"component": "thead", "content": [{"component": "tr", "content": [{"component": "th", "text": "媒体"}, {"component": "th", "text": "结果"}, {"component": "th", "text": "时间"}]}]}, {"component": "tbody", "content": recent_history_rows}]}
                 if recent_history_rows else {"component": "VCardText", "props": {"class": "text-medium-emphasis"}, "text": "暂无转存记录；测试模式不会写入转存历史。"}),
            ],
        }
        audit_differences = progress_audit.get("differences") or []

        def format_episodes(episodes: List[Any]) -> str:
            """将连续集数压缩为 E01–E03，供窄屏表格快速阅读。"""
            values = sorted({int(episode) for episode in episodes or [] if str(episode).isdigit() and int(episode) > 0})
            if not values:
                return "—"
            ranges = []
            start = previous = values[0]
            for episode in values[1:]:
                if episode == previous + 1:
                    previous = episode
                    continue
                ranges.append(f"E{start:02d}" if start == previous else f"E{start:02d}–E{previous:02d}")
                start = previous = episode
            ranges.append(f"E{start:02d}" if start == previous else f"E{start:02d}–E{previous:02d}")
            return "、".join(ranges)

        audit_action = progress_audit.get("action") or "尚未运行"
        audit_color = "warning" if audit_differences else "success" if progress_audit else "info"
        audit_header = {
            "component": "VCard",
            "props": {"class": "mb-3", "variant": "outlined"},
            "content": [
                {
                    "component": "VCardTitle",
                    "props": {"class": "d-flex align-center py-3"},
                    "content": [
                        {"component": "VIcon", "props": {"color": "info", "class": "mr-2"}, "text": "mdi-clipboard-text-search-outline"},
                        {"component": "span", "props": {"class": "text-subtitle-1 font-weight-bold"}, "text": "订阅进度核验"},
                        {"component": "VSpacer"},
                        {"component": "VChip", "props": {"color": audit_color, "size": "small", "variant": "tonal"}, "text": audit_action},
                    ],
                },
                {
                    "component": "VCardText",
                    "props": {"class": "pt-0"},
                    "content": [
                        {
                            "component": "div", "props": {"class": "text-caption text-medium-emphasis mb-3"},
                            "text": f"完成时间：{progress_audit.get('finished_at') or '尚未运行'}",
                        },
                        {
                            "component": "VRow",
                            "content": [
                                {"component": "VCol", "props": {"cols": 4}, "content": [{"component": "div", "props": {"class": "text-caption text-medium-emphasis"}, "text": "已扫描"}, {"component": "div", "props": {"class": "text-h6"}, "text": f"{progress_audit.get('scanned', 0)} 条"}]},
                                {"component": "VCol", "props": {"cols": 4}, "content": [{"component": "div", "props": {"class": "text-caption text-medium-emphasis"}, "text": "发现差异"}, {"component": "div", "props": {"class": "text-h6"}, "text": f"{len(audit_differences)} 条"}]},
                                {"component": "VCol", "props": {"cols": 4}, "content": [{"component": "div", "props": {"class": "text-caption text-medium-emphasis"}, "text": "已修复"}, {"component": "div", "props": {"class": "text-h6"}, "text": f"{progress_audit.get('updated', 0)} 条"}]},
                            ],
                        },
                    ],
                },
            ],
        }
        audit_rows = []
        for item in audit_differences:
            before_note = format_episodes(item.get("note_before"))
            after_note = format_episodes(item.get("note_after"))
            confirmed = format_episodes(item.get("confirmed"))
            audit_rows.append({
                "component": "tr",
                "content": [
                    {"component": "td", "props": {"class": "py-3"}, "content": [{"component": "div", "props": {"class": "font-weight-medium"}, "text": item.get("title", "未知媒体")}, {"component": "div", "props": {"class": "text-caption text-medium-emphasis"}, "text": f"第 {item.get('season', 1)} 季"}]},
                    {"component": "td", "props": {"class": "py-3 text-no-wrap"}, "content": [{"component": "VChip", "props": {"color": "success", "size": "small", "variant": "tonal"}, "text": confirmed}]},
                    {"component": "td", "props": {"class": "py-3 text-no-wrap"}, "content": [{"component": "div", "props": {"class": "text-caption text-medium-emphasis"}, "text": before_note}, {"component": "div", "props": {"class": "d-flex align-center mt-1"}, "content": [{"component": "VIcon", "props": {"size": "x-small", "color": "warning", "class": "mr-1"}, "text": "mdi-arrow-right"}, {"component": "span", "props": {"class": "font-weight-medium"}, "text": after_note}]}]},
                    {"component": "td", "props": {"class": "py-3 text-no-wrap"}, "content": [{"component": "VChip", "props": {"color": "warning", "size": "small", "variant": "tonal"}, "text": f"{item.get('lack_before', 0)} → {item.get('lack_after', 0)}"}]},
                ],
            })
        audit_details = (
            {
                "component": "VCard",
                "props": {"class": "mb-3", "variant": "outlined"},
                "content": [
                    {"component": "VCardText", "props": {"class": "pb-0"}, "content": [{"component": "div", "props": {"class": "text-subtitle-2 font-weight-bold"}, "text": "待修复差异"}, {"component": "div", "props": {"class": "text-caption text-medium-emphasis mt-1"}, "text": "绿色为 Emby 已确认入库集数；中间列展示 MoviePilot note 的修复前后变化。"}]},
                    {"component": "VTable", "props": {"density": "comfortable", "class": "text-body-2"}, "content": [{"component": "thead", "content": [{"component": "tr", "content": [{"component": "th", "text": "订阅"}, {"component": "th", "text": "Emby 已入库"}, {"component": "th", "text": "订阅 note"}, {"component": "th", "text": "缺失集数"}]}]}, {"component": "tbody", "content": audit_rows}]},
                ],
            }
            if audit_rows else {
                "component": "VAlert", "props": {"type": "success" if progress_audit else "info", "variant": "tonal", "class": "mb-3", "text": "最近一次核验未发现需要修复的订阅进度。" if progress_audit else "尚未运行订阅进度核验；请先执行只读预览。"},
            }
        )
        run_actions = {
            "component": "VCard", "props": {"class": "mb-3", "variant": "outlined"},
            "content": [
                {"component": "VCardTitle", "props": {"class": "d-flex align-center py-3"}, "content": [
                    {"component": "VIcon", "props": {"color": "primary", "class": "mr-2"}, "text": "mdi-rocket-launch-outline"},
                    {"component": "span", "props": {"class": "text-subtitle-1 font-weight-bold"}, "text": "追更操作"},
                    {"component": "VSpacer"},
                    {"component": "VChip", "props": {"size": "small", "color": "info", "variant": "tonal"}, "text": "订阅追更 + 转发分流"},
                ]},
                {"component": "VCardText", "props": {"class": "pt-0"}, "content": [
                    {"component": "div", "props": {"class": "text-caption text-medium-emphasis mb-3"}, "text": "立即运行会处理全部 MoviePilot 待处理订阅；测试模式下只验证候选，不转存、不提交离线任务。"},
                    {"component": "VRow", "content": [
                        {"component": "VCol", "props": {"cols": 12, "md": 5}, "content": [{"component": "VBtn", "props": {"block": True, "color": "primary", "prepend-icon": "mdi-play-circle-outline"}, "text": "立即运行一次", "events": {"click": {"api": f"/plugin/P115TGSub/run_once?apikey={settings.API_TOKEN}", "method": "post"}}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 3}, "content": [{"component": "VBtn", "props": {"block": True, "color": "secondary", "variant": "outlined", "prepend-icon": "mdi-cloud-check-outline"}, "text": "验证夸克", "events": {"click": {"api": f"/plugin/P115TGSub/verify_quark?apikey={settings.API_TOKEN}", "method": "post"}}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 2}, "content": [{"component": "VBtn", "props": {"block": True, "color": "teal", "variant": "outlined", "prepend-icon": "mdi-webhook"}, "text": "测试 STRM", "events": {"click": {"api": f"/plugin/P115TGSub/test_smartstrm?apikey={settings.API_TOKEN}", "method": "post"}}}]},
                        {"component": "VCol", "props": {"cols": 12, "md": 2}, "content": [{"component": "VBtn", "props": {"block": True, "color": "error", "variant": "text", "prepend-icon": "mdi-delete-sweep"}, "text": "清理日志", "events": {"click": {"api": f"/plugin/P115TGSub/clear_plugin_log?apikey={settings.API_TOKEN}", "method": "post"}}}]},
                    ]},
                ]},
            ],
        }
        progress_actions = {
            "component": "VCard", "props": {"class": "mb-3", "variant": "outlined"},
            "content": [
                {"component": "VCardText", "content": [
                    {"component": "div", "props": {"class": "d-flex align-center mb-2"}, "content": [{"component": "VIcon", "props": {"color": "info", "class": "mr-2"}, "text": "mdi-shield-check-outline"}, {"component": "span", "props": {"class": "text-subtitle-2 font-weight-bold"}, "text": "安全边界"}]},
                    {"component": "div", "props": {"class": "text-body-2 text-medium-emphasis"}, "text": "订阅进度核验只读取 Emby 已入库季集和当前订阅；不会搜索 Telegram / SeedHub，不访问 115 或夸克分享，不创建目录、不转存、不提交离线任务、不触发 SmartStrm 或写下载历史。确认修复只补充已确认集数，绝不回退订阅进度。"},
                ]},
                {"component": "VCardActions", "props": {"class": "px-4 pb-4 pt-0"}, "content": [
                    {"component": "VBtn", "props": {"color": "info", "variant": "outlined", "prepend-icon": "mdi-clipboard-text-search-outline"}, "text": "只读预览差异", "events": {"click": {"api": f"/plugin/P115TGSub/preview_subscribe_progress?apikey={settings.API_TOKEN}", "method": "post"}}},
                    {"component": "VBtn", "props": {"color": "warning", "variant": "outlined", "prepend-icon": "mdi-check-decagram-outline", "class": "ml-2"}, "text": "确认修复进度", "events": {"click": {"api": f"/plugin/P115TGSub/apply_subscribe_progress?apikey={settings.API_TOKEN}", "method": "post"}}},
                ]},
            ],
        }
        return [
            run_dashboard,
            run_actions,
            history_card,
            audit_header,
            audit_details,
            {
                "component": "VAlert",
                "props": {
                    "type": "warning" if progress_audit.get("issues") else "info", "variant": "tonal", "class": "mb-3",
                    "text": (f"核验异常 {len(progress_audit['issues'])} 条，详见插件日志。" if progress_audit.get("issues") else "核验完成后会在上方展示逐条差异和修复结果。"),
                },
            },
            progress_actions,
        ]
