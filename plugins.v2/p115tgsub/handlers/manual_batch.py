"""Bot多行导入：整批格式预检、单线程执行、逐条保存成功记录。"""
from .manual import (
    ManualInputError, parse_link, parse_quark_link, quark_link_password,
    offline_info, resource_token, _target, run_manual, run_offline, run_quark_manual,
)


def _parse_batch(text, parser):
    # MoviePilot命令链可能用split/join把换行折叠为空格；链接内空格必须URL编码。
    lines = list(enumerate(str(text or '').split(), 1))
    if not 1 <= len(lines) <= 10:
        raise ManualInputError('每批支持1至10条链接，每行一条；本批未执行。')
    output = []
    for n, line in lines:
        try:
            output.append(parser(line))
        except ValueError:
            raise ManualInputError(f'第{n}条链接格式无效；本批未执行。请检查协议、哈希和URL编码。') from None
    return output


def parse_batch(text):
    return _parse_batch(text, parse_link)


def parse_quark_batch(text):
    return _parse_batch(text, parse_quark_link)


def run_batch(manager, links, kind, root, dry_run, limit, batch_size, load, save, *, source='p115',
              kind_resolver=None, roots=None, transferred_cb=None, organizer=None):
    # 执行入口也预检，避免调用方跳过协议检查。
    links = (parse_batch if source == 'p115' else parse_quark_batch)('\n'.join(links))
    path = _target(kind, root)
    store_share = 'manual_share_submitted' if source == 'p115' else 'manual_share_submitted_quark'
    records = {key: list(load(key) or []) for key in ('manual_offline_submitted', store_share)}
    seen, plans = set(), []
    for index, url in enumerate(links, 1):
        offline = source == 'p115' and url.lower().startswith(('ed2k:', 'magnet:'))
        if offline:
            _, identity = offline_info(url)
            dedup_identity = identity
        else:
            if source == 'p115':
                info = manager.extract_share_info(url)
                code, password = info.get('share_code'), info.get('receive_code')
                if not code:
                    raise ManualInputError(f'第{index}条分享标识无效，本批未执行。')
                identity = f'share:{code}:{password or ""}'
                dedup_identity = f'share:{code}'
            else:
                password = quark_link_password(url)
                info = manager.extract_share_info(url, password) or {}
                code = str(info.get('share_code') or '')
                identity = f'share:{code or "unknown"}'
                dedup_identity = f'share:{code}'
        store = 'manual_offline_submitted' if offline else store_share
        hash_func = manager.offline_resource_key if source == 'p115' else resource_token
        token = hash_func(f'{identity}|{path}')
        duplicate = dedup_identity in seen or token in records[store]
        seen.add(dedup_identity)
        plans.append((index, url, offline, store, duplicate))
    report = []
    for position, (index, url, offline, store, duplicate) in enumerate(plans):
        if duplicate:
            report.append(f'第{index}条：重复／历史已提交，跳过。')
            continue
        if getattr(manager, 'web_query_blocked', False):
            report.append(f'115读取已熔断，剩余{len(plans)-position}条未执行。')
            break
        persisted = False
        def persist(values):
            nonlocal persisted
            save(store, values)  # 保存失败向上抛出，绝不继续下一条
            records[store] = list(values)
            persisted = True
        try:
            if not offline:
                if source == 'p115':
                    status = manager.check_share_status(url)
                    expired = getattr(status, 'error_code', 0) in {4100010, 4100018}
                else:
                    status = manager.check_share_status(url, password)
                    expired = getattr(status, 'error_category', '') == 'share_expired'
                if not status.is_valid:
                    if expired:
                        report.append(f'第{index}条：分享已取消或过期，跳过。')
                        continue
                    raise RuntimeError('share status unknown')
            if offline:
                result = run_offline(manager, url, kind, path, dry_run, records[store], persist)
            elif source == 'p115':
                result = run_manual(manager, url, kind, path, dry_run, limit, batch_size, records[store], persist,
                                    checked_status=status, kind_resolver=kind_resolver, roots=roots,
                                    transferred_cb=transferred_cb)
            else:
                result = run_quark_manual(manager, url, kind, path, dry_run, limit, batch_size, records[store], persist,
                                          checked_status=status, kind_resolver=kind_resolver, roots=roots,
                                          transferred_cb=transferred_cb, organizer=organizer)
            if dry_run:
                report.append(f'第{index}条：{result}')
            elif persisted:
                report.append(f'第{index}条：' + ('离线已提交。' if offline else '分享转存成功。'))
            else:
                raise RuntimeError('submission unconfirmed')
        except Exception:
            report.append(f'第{index}条：未确认完整成功，可能已有部分写入；后续{len(plans)-position-1}条未执行。请核查115任务与接收目录，勿盲目重发。')
            break
    return '\n'.join(report) + '\n未修改订阅；离线提交不代表下载完成，识别整理由外部监控负责。'
