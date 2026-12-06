"""夸克手动接收回归：无网络、无MoviePilot依赖。"""
import importlib.util
import sys
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import types as _types
pkg = _types.ModuleType('manual_test'); pkg.__path__ = [str(Path(__file__).parent/'handlers')]
sys.modules['manual_test'] = pkg
hpkg = _types.ModuleType('manual_test.handlers'); hpkg.__path__ = [str(Path(__file__).parent/'handlers')]
sys.modules['manual_test.handlers'] = hpkg
spec = importlib.util.spec_from_file_location('manual_test.handlers.manual', Path(__file__).parent/'handlers/manual.py')
manual = importlib.util.module_from_spec(spec)
sys.modules['manual_test.handlers.manual'] = manual
spec.loader.exec_module(manual)
spec_b = importlib.util.spec_from_file_location('manual_test.handlers.manual_batch', Path(__file__).parent/'handlers/manual_batch.py')
manual_batch = importlib.util.module_from_spec(spec_b)
sys.modules['manual_test.handlers.manual_batch'] = manual_batch
spec_b.loader.exec_module(manual_batch)


class QuarkClient:
    def __init__(self, items=None, invalid=False):
        self.depth = None
        self.items = items if items is not None else [
            {'id': 'd1', 'name': 'folder', 'is_dir': True,
             'children': [{'id': 'f2', 'name': 'b.mp4', 'is_dir': False}]},
            {'id': 'f1', 'name': 'a.mp4', 'is_dir': False},
        ]
        self.invalid = invalid
        self.writes = []
        self.risk_blocked = False

    def extract_share_info(self, url, password=""):
        return {'share_code': 'qk1'} if not self.invalid else {}

    def check_share_status(self, url, password=""):
        return types.SimpleNamespace(is_valid=not self.invalid, error_category='' if not self.invalid else 'share_expired')

    def list_share_files(self, url, password="", max_depth=3, target_season=None):
        self.depth = max_depth
        return self.items

    def get_pid_by_path(self, path, mkdir=False):
        assert not mkdir
        return 'pid'

    def transfer_files_batch(self, url, ids, path, password="", batch_size=5):
        self.writes.append((list(ids), path))
        return list(ids), []


def test_parse_quark_link():
    url = manual.parse_quark_link('https://pan.quark.cn/s/abcd1234?pwd=code')
    assert manual.quark_link_password(url) == 'code'
    assert manual.quark_link_password('https://pan.quark.cn/s/abcd1234') == ''
    for bad in ['http://pan.quark.cn/s/abc', 'https://115.com/s/abc',
                'https://pan.quark.cn/s/abc def', 'https://pan.quark.cn/x/abc']:
        try:
            manual.parse_quark_link(bad)
        except manual.ManualInputError:
            pass
        else:
            raise AssertionError(f'未拦截：{bad}')


def test_run_quark_manual():
    url = 'https://pan.quark.cn/s/abcd1234?pwd=code'
    records = []
    save = lambda values: records.extend(values)
    client = QuarkClient()
    assert manual.run_quark_manual(client, url, 'tv', '/QTv', True, 20, 5, records, save).startswith('测试模式')
    assert not client.writes and not records and client.depth == 1
    result = manual.run_quark_manual(client, url, 'tv', '/QTv', False, 20, 5, records, save)
    # 顶层项目整目录转存，保留结构（与115 /tv语义一致）。
    assert client.writes == [(['d1', 'f1'], '/QTv')]
    assert len(records) == 1 and 'code' not in records[0]
    try:
        manual.run_quark_manual(client, url, 'tv', '/QTv', False, 20, 5, records, save)
    except manual.ManualInputError:
        pass
    else:
        raise AssertionError('重复任务未拦截')
    # 上限
    client = QuarkClient(items=[{'id': str(i), 'name': f'{i}.mp4', 'is_dir': False} for i in range(30)])
    try:
        manual.run_quark_manual(client, url, 'movie', '/QMovie', False, 20, 5, [], lambda v: None)
    except manual.ManualInputError as exc:
        assert '顶层项目超过本次上限' in str(exc)
    else:
        raise AssertionError('超限未拦截')
    # 分享失效
    client = QuarkClient(invalid=True)
    try:
        manual.run_quark_manual(client, url, 'tv', '/QTv', False, 20, 5, [], lambda v: None)
    except manual.ManualInputError:
        pass
    else:
        raise AssertionError('失效分享未拦截')


def test_quark_batch():
    url = 'https://pan.quark.cn/s/abcd1234'
    links = manual_batch.parse_quark_batch(url + ' ' + url + '?pwd=x')
    assert len(links) == 2
    records = []
    client = QuarkClient()
    report = manual_batch.run_batch(client, links, 'tv', '/QTv', False, 20, 5,
                                    lambda key: [], lambda key, values: records.append((key, values)),
                                    source='quark')
    assert '第1条：分享转存成功' in report
    assert '第2条：重复' in report
    assert records and records[0][0] == 'manual_share_submitted_quark'
    # 失效分享整批预检后逐条跳过
    client = QuarkClient(invalid=True)
    report = manual_batch.run_batch(client, ['https://pan.quark.cn/s/deadbeef'], 'tv', '/QTv', False, 20, 5,
                                    lambda key: [], lambda key, values: None, source='quark')
    assert '已取消或过期' in report
    # p115 解析器不接受夸克链接
    try:
        manual_batch.parse_batch(url)
    except manual.ManualInputError:
        pass
    else:
        raise AssertionError('115批量未拦截夸克链接')


if __name__ == '__main__':
    test_parse_quark_link()
    test_run_quark_manual()
    test_quark_batch()
    print('quark manual tests: OK')
