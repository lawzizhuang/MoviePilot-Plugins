"""Bot手动接收：用户指定类型，仅投递接收根目录，媒体识别交给外部整理。"""
import base64
import hashlib
import re
from urllib.parse import urlsplit, parse_qs, unquote

try:  # 单测环境没有 MoviePilot 运行时
    from app.log import logger
except Exception:  # pragma: no cover
    import logging

    logger = logging.getLogger(__name__)


class ManualInputError(ValueError):
    """允许直接回复Bot的固定安全提示，不包含原始链接或底层响应。"""


def parse_link(text):
    """验证单条115分享或离线协议，不访问任意远程URL。"""
    value = str(text or '').strip()
    if not value or len(value) > 16384 or any(c.isspace() for c in value):
        raise ManualInputError('每次仅支持一条链接，链接内空格须URL编码。')
    if value.lower().startswith(('ed2k:', 'magnet:')):
        offline_info(value)
        return value
    try:
        parsed = urlsplit(value)
        valid = (parsed.scheme == 'https' and parsed.hostname in {'115.com', '115cdn.com', 'anxia.com'}
                 and not parsed.username and not parsed.password and not parsed.port
                 and re.fullmatch(r'/s/[A-Za-z0-9]+/?', parsed.path))
    except ValueError:
        valid = False
    if not valid:
        raise ManualInputError('支持HTTPS 115分享、标准ED2K文件链接及BTIH磁力。')
    return value


def offline_info(url):
    """提取离线内容标识用于去重，名称可空，不做媒体识别。"""
    if any(c.isspace() for c in url):
        raise ManualInputError('链接内空格须URL编码。')
    if url.lower().startswith('ed2k:'):
        match = re.fullmatch(r'ed2k://\|file\|([^|]+)\|(\d+)\|([a-fA-F0-9]{32})\|/', url, re.I)
        if not match or int(match[2]) <= 0:
            raise ManualInputError('ED2K文件链接格式无效。')
        name, key = unquote(match[1]), f'ed2k:{match[3].lower()}:{int(match[2])}'
    else:
        parsed = urlsplit(url)
        if parsed.scheme.lower() != 'magnet' or parsed.netloc or parsed.path:
            raise ManualInputError('磁力链接格式无效。')
        args = parse_qs(parsed.query)
        hashes = [v[9:] for v in args.get('xt', []) if v.lower().startswith('urn:btih:')]
        if len(hashes) != 1 or not re.fullmatch(r'[a-fA-F0-9]{40}|[A-Z2-7a-z]{32}', hashes[0]):
            raise ManualInputError('仅支持单一BTIH内容标识的磁力，不支持BTMH-only。')
        digest = hashes[0].lower() if len(hashes[0]) == 40 else base64.b32decode(hashes[0].upper()).hex()
        name, key = next(iter(args.get('dn', [])), ''), f'btih:{digest}'
    if any(ord(c) < 32 for c in name) or len(name) > 1024:
        raise ManualInputError('链接名称含不支持的字符或过长。')
    return name, key


def _target(kind, root):
    """只允许使用配置的绝对接收目录，命令不能注入目标路径。"""
    if kind not in {'tv', 'movie', 'adult'} or not str(root).startswith('/') or '..' in str(root).split('/'):
        raise ManualInputError('媒体类型或接收根目录配置无效。')
    return str(root).rstrip('/') or '/'


def _dedup(manager, key, path, submitted):
    """检查持久化哈希记录，不持久化分享链接或访问码。"""
    token = manager.offline_resource_key(f'{key}|{path}')
    if token in submitted:
        raise ManualInputError('该资源已成功提交过，未重复执行；请检查115任务和接收目录。')
    if len(submitted) >= 1000:
        raise ManualInputError('手动导入去重记录已达1000条，请人工核查，不自动淘汰重投。')
    return token


def run_offline(manager, url, kind, root, dry_run, submitted, save_submitted):
    """提交至接收根目录；提交与下载、整理完成严格区分。"""
    _, key = offline_info(url)
    path = _target(kind, root)
    token = _dedup(manager, key, path, submitted)
    # 只核验目标路径，不逐视频查重；查询异常须在写入前传播。
    manager.get_pid_by_path(path, mkdir=False)
    if dry_run:
        return f'测试模式：离线资源将提交到 {path}；未创建目录或提交任务。'
    if not manager.submit_offline_task(url, path):
        return '离线任务未确认提交成功；请检查115任务列表，避免盲目重复提交。'
    save_submitted([*submitted, token])
    return f'离线任务已提交至 {path}。尚未确认下载完成；识别与整理由外部监控负责，未修改订阅。'


def resource_token(value):
    """与 P115 管理器 offline_resource_key 一致的不可逆去重标识。"""
    return hashlib.sha256(str(value or '').encode('utf-8')).hexdigest()[:24]


def parse_quark_link(text):
    """仅接受 pan.quark.cn HTTPS 分享链接；访问码从 pwd 查询参数读取。"""
    value = str(text or '').strip()
    if not value or len(value) > 16384 or any(c.isspace() for c in value):
        raise ManualInputError('每次仅支持一条链接，链接内空格须URL编码。')
    try:
        parsed = urlsplit(value)
        valid = (parsed.scheme == 'https' and parsed.hostname == 'pan.quark.cn'
                 and not parsed.username and not parsed.password and not parsed.port
                 and re.fullmatch(r'/s/[A-Za-z0-9]+', parsed.path))
    except ValueError:
        valid = False
    if not valid:
        raise ManualInputError('仅支持 pan.quark.cn 的HTTPS分享链接。')
    pwd = quark_link_password(value)
    if 'pwd' in parse_qs(parsed.query) and not pwd:
        raise ManualInputError('pwd参数格式无效。')
    return value


def quark_link_password(url):
    """从链接 pwd 查询参数提取访问码，无参数返回空串。"""
    try:
        values = parse_qs(urlsplit(str(url or '')).query).get('pwd', [])
    except ValueError:
        return ''
    if values and re.fullmatch(r'[A-Za-z0-9]{1,32}', values[0]):
        return values[0]
    return ''


def resolve_kind(items, kind, path, kind_resolver, roots, recheck_token=None):
    """用已列出的分享顶层名字复核媒体类型；不产生任何额外请求。

    kind_resolver 由自动分流传入（通常是 utils.route_rules.decide 的包装）：
    弱文本判定允许被分享结构覆盖，强文本判定在调用方就已短路，不会走到这里。
    仅在需要改判时重建目标目录与去重令牌。

    :param items: list_share_files 的顶层结果（含 name）
    :param kind: 调用方给的初判类型
    :param path: 初判类型对应的接收目录
    :param kind_resolver: callable(names) -> kind 或 None
    :param roots: {kind: 接收根目录}
    :param recheck_token: callable(path) -> token，改判后重建去重令牌
    :return: (kind, path)
    """
    if not kind_resolver or not roots:
        return kind, path
    names = [str(item.get('name') or '') for item in items or ()]
    try:
        resolved = kind_resolver(names)
    except Exception:
        # 复核只是优化，任何异常都不能阻断已经确认可转存的分享。
        return kind, path
    if resolved not in roots or resolved == kind:
        return kind, path
    new_path = _target(resolved, roots[resolved])
    if recheck_token:
        recheck_token(new_path)
    return resolved, new_path


def _run_organizer(organizer, client, path, items, kind):
    """转存成功后执行结构整理；失败只记录，不影响转存结论。

    :return: (回执补充文案, 整理后的最终目录)；最终目录用于触发 STRM 后处理，
             整理未执行时返回空串，由调用方回落到转存目录。
    """
    if not organizer:
        return '', ''
    try:
        note, final_path = organizer(client, path, items, kind)
    except Exception as exc:
        logger.warning(f"转存后整理失败：{type(exc).__name__}")
        return '\n整理未完成（转存本身已成功），请核对接收目录。', ''
    return (f'\n{note}' if note else ''), str(final_path or '')


def _report_transferred(transferred_cb, path, items):
    """把真正写入的目标目录回报给调用方（自动分流据此触发 STRM）。

    只回报一层：单顶层项目时用 ``目录/项目名``，多个项目时退回接收目录，
    避免让后处理把整个根目录扫一遍。
    """
    if not transferred_cb:
        return
    names = [str(item.get('name') or '') for item in items or ()]
    target = f"{str(path).rstrip('/')}/{names[0]}" if len(names) == 1 and names[0] else str(path)
    try:
        transferred_cb(target)
    except Exception:
        pass


def run_quark_manual(client, url, kind, root, dry_run, limit, batch_size, submitted, save_submitted, *, checked_status=None, kind_resolver=None, roots=None, transferred_cb=None, organizer=None):
    """夸克接收模式：仅列分享顶层并转存顶层项目，保留目录结构，不识别媒体。"""
    path = _target(kind, root)
    password = quark_link_password(url)
    info = client.extract_share_info(url, password)
    code = str((info or {}).get('share_code') or '')
    if not code:
        raise ManualInputError('分享标识无效，未执行转存。')
    token = resource_token(f'share:{code}|{path}')
    if token in submitted:
        raise ManualInputError('该资源已成功提交过，未重复执行；请检查夸克接收目录。')
    if len(submitted) >= 1000:
        raise ManualInputError('手动导入去重记录已达1000条，请人工核查，不自动淘汰重投。')
    status = checked_status if checked_status is not None else client.check_share_status(url, password)
    if not getattr(status, 'is_valid', False):
        raise ManualInputError('分享无法访问或暂时不能核验，未执行转存。')
    items = client.list_share_files(url, password=password, max_depth=1)
    if not items:
        raise ManualInputError('分享目录读取失败或为空，未执行转存。')

    def _recheck(new_path):
        new_token = resource_token(f'share:{code}|{new_path}')
        if new_token in submitted:
            raise ManualInputError('该资源已成功提交过，未重复执行；请检查夸克接收目录。')
        return new_token

    kind, path = resolve_kind(items, kind, path, kind_resolver, roots, _recheck)
    if kind_resolver and roots:
        token = _recheck(path)

    ids = list(dict.fromkeys(str(item.get('id') or '') for item in items if item.get('id')))
    if not ids or '' in ids:
        raise ManualInputError('分享为空或顶层项目缺少文件ID，未执行转存。')
    if len(ids) > limit:
        raise ManualInputError(f'分享顶层项目超过本次上限{limit}，请拆分分享。')
    client.get_pid_by_path(path, mkdir=False)
    if dry_run:
        return f'测试模式：将保留目录结构转存{len(ids)}个顶层项目到 {path}；未写入网盘。目录内可能含多个文件，不核验媒体身份。'
    ok, bad = client.transfer_files_batch(url, ids, path, password=password, batch_size=batch_size)
    if not ok and bad and getattr(client, 'transfer_risk_blocked', False):
        return '夸克转存触发账号限制，已进入冷却期；本次未确认转存，请稍后重试。'
    organize_note = ""
    if len(ok) == len(ids) and not bad:
        save_submitted([*submitted, token])
        organize_note, organized_path = _run_organizer(organizer, client, path, items, kind)
        if organized_path and transferred_cb:
            try:
                transferred_cb(organized_path)
            except Exception:
                pass
        elif not organized_path:
            _report_transferred(transferred_cb, path, items)
    return (f'顶层项目转存成功{len(ok)}个、失败{len(bad)}个，接收目录：{path}。'
            '识别与整理由已配置的外部监控负责，本消息不代表整理完成；未修改订阅。'
            + ('部分失败请先核查目录，重发可能重复转存。' if bad else '')
            + organize_note)


def run_manual(manager, url, kind, root, dry_run, limit, batch_size, submitted, save_submitted, *, checked_status=None, kind_resolver=None, roots=None, transferred_cb=None):
    """仅列分享顶层并转存顶层项目，保留目录结构，不调用媒体识别。"""
    path = _target(kind, root)
    info = manager.extract_share_info(url)
    key = 'share:' + str(info.get('share_code') or '') + ':' + str(info.get('receive_code') or '')
    token = _dedup(manager, key, path, submitted)
    status = checked_status if checked_status is not None else manager.check_share_status(url)
    if not status.is_valid:
        raise ManualInputError('分享无法访问或暂时不能核验，未执行转存。')
    items = manager.list_share_files(url, max_depth=1)
    if items is None:
        raise ManualInputError('分享目录读取失败，未执行转存。')

    def _recheck(new_path):
        new_token = manager.offline_resource_key(f'{key}|{new_path}')
        if new_token in submitted:
            raise ManualInputError('该资源已成功提交过，未重复执行；请检查115任务和接收目录。')
        return new_token

    kind, path = resolve_kind(items, kind, path, kind_resolver, roots, _recheck)
    if kind_resolver and roots:
        token = _recheck(path)

    ids = list(dict.fromkeys(str(item.get('id') or '') for item in items))
    if not ids or '' in ids:
        raise ManualInputError('分享为空或顶层项目缺少文件ID，未执行转存。')
    if len(ids) > limit:
        raise ManualInputError(f'分享顶层项目超过本次上限{limit}，请拆分分享。')
    manager.get_pid_by_path(path, mkdir=False)
    if dry_run:
        return f'测试模式：将保留目录结构转存{len(ids)}个顶层项目到 {path}；未写入网盘。目录内可能含多个文件，不核验媒体身份。'
    ok, bad = manager.transfer_files_batch(url, ids, path, batch_size=batch_size)
    if len(ok) == len(ids) and not bad:
        save_submitted([*submitted, token])
        _report_transferred(transferred_cb, path, items)
    return (f'顶层项目转存成功{len(ok)}个、失败{len(bad)}个，接收目录：{path}。'
            '识别与整理由已配置的外部监控负责，本消息不代表整理完成；未修改订阅。'
            + ('部分失败请先核查目录，重发可能重复转存。' if bad else ''))
