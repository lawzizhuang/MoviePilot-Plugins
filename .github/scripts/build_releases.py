#!/usr/bin/env python3
"""为 package.json / package.v2.json 中 release=true 的插件打包 Release 资产。

产物（放在 --out 目录）：
  * ``<pluginid>_v<version>.zip`` —— **zip 根就是插件文件**，符合 MoviePilot
    ``__install_from_release`` 的规范（tag = ``<PluginId>_v<version>``，
    资产名 = tag 小写 + ``.zip``）。
  * ``manifest.tsv`` —— 每行 ``tag<TAB>资产文件名<TAB>发布说明``，供 workflow 逐条发布。

为什么不复用旧脚本的 jq 流程：这里需要在发版前校验
``package.v2.json`` 的 version 与 ``__init__.py`` 的 plugin_version 一致。
两者不一致时 MoviePilot 会按 package 里的版本去要一个不存在的 tag，
表现就是日志里那句 ``Release 安装失败，回退文件列表安装：获取 Release 信息失败：404``，
然后退化成逐文件下载（实测 58~260 秒）。这里直接让 CI 失败，避免再踩。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

#: 打包时排除的目录/文件（与 MoviePilot 文件列表安装的语义保持一致，仅去掉缓存）
EXCLUDE_DIRS = {"__pycache__", ".git", ".mypy_cache", ".pytest_cache"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo"}
EXCLUDE_NAMES = {".DS_Store"}
#: 发布时不带进 zip 的开发文件（测试与设计文档不参与运行时）
EXCLUDE_PATTERNS = (
    re.compile(r"^test_.*\.py$"),
    re.compile(r"^README.*\.md$", re.IGNORECASE),
)


def load_packages(root: Path) -> list[tuple[str, dict]]:
    """读取仓库根目录下两个 package 清单。"""
    entries: list[tuple[str, dict]] = []
    for name in ("package.v2.json", "package.json"):
        path = root / name
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"[FAIL] {name} 不是合法 JSON：{exc}")
        if isinstance(data, dict):
            entries.extend((name, value) for value in data.values() if isinstance(value, dict))
            # 保留 plugin id 与配置的对应关系
            entries = [(name, value) for name, value in entries]
    return entries


def iter_plugins(root: Path):
    """遍历两个 package 清单里 release=true 的插件，产出 (plugin_id, version, dir, history)。"""
    for package_name in ("package.v2.json", "package.json"):
        path = root / package_name
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            continue
        for plugin_id, meta in data.items():
            if not isinstance(meta, dict) or not meta.get("release"):
                continue
            version = str(meta.get("version") or "").strip()
            if not version:
                continue
            plugin_dir = None
            for base in ("plugins.v2", "plugins"):
                candidate = root / base / plugin_id.lower()
                if candidate.is_dir():
                    plugin_dir = candidate
                    break
            if plugin_dir is None:
                yield plugin_id, version, None, meta.get("history") or {}
                continue
            yield plugin_id, version, plugin_dir, meta.get("history") or {}


def read_plugin_version(plugin_dir: Path) -> str:
    """从 __init__.py 里读 plugin_version，用于与 package 清单交叉校验。"""
    init_file = plugin_dir / "__init__.py"
    if not init_file.is_file():
        return ""
    match = re.search(
        r"^\s*plugin_version\s*=\s*[\"']([^\"']+)[\"']",
        init_file.read_text(encoding="utf-8", errors="replace"),
        re.MULTILINE,
    )
    return match.group(1).strip() if match else ""


def should_skip(relative: Path) -> bool:
    """排除缓存与开发期文件。"""
    parts = relative.parts[:-1]
    if any(part in EXCLUDE_DIRS for part in parts):
        return True
    name = relative.name
    if name in EXCLUDE_NAMES or relative.suffix in EXCLUDE_SUFFIXES:
        return True
    return any(pattern.match(name) for pattern in EXCLUDE_PATTERNS)


def build_zip(plugin_dir: Path, target: Path) -> int:
    """把插件目录打包成 zip，**成员名相对插件根**，不加顶层目录。"""
    count = 0
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(plugin_dir.rglob("*")):
            if not path.is_file():
                continue
            relative = path.relative_to(plugin_dir)
            if should_skip(relative):
                continue
            archive.write(path, relative.as_posix())
            count += 1
    return count


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".", help="仓库根目录")
    parser.add_argument("--out", default="dist", help="产物输出目录")
    parser.add_argument("--skip-version-check", action="store_true",
                        help="允许 package 版本与 __init__.py 不一致（仅调试用）")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest: list[str] = []
    errors: list[str] = []
    seen: set[str] = set()

    for plugin_id, version, plugin_dir, history in iter_plugins(root):
        if plugin_id in seen:
            continue
        seen.add(plugin_id)
        tag = f"{plugin_id}_v{version}"
        asset = f"{plugin_id.lower()}_v{version}.zip"

        if plugin_dir is None:
            errors.append(f"{plugin_id}: 找不到插件目录（plugins.v2 / plugins）")
            continue

        actual = read_plugin_version(plugin_dir)
        if actual and actual != version and not args.skip_version_check:
            errors.append(
                f"{plugin_id}: package 版本 {version} 与 __init__.py 的 plugin_version {actual} 不一致；"
                "发版会生成一个 MoviePilot 取不到的 tag（404 → 退化为逐文件下载）"
            )
            continue

        target = out_dir / asset
        count = build_zip(plugin_dir, target)
        if count == 0:
            errors.append(f"{plugin_id}: 打包结果为空，检查目录 {plugin_dir}")
            continue

        notes = str(history.get(f"v{version}") or history.get(version) or "").strip()
        notes = " ".join(notes.split()) or f"{plugin_id} {version}"
        manifest.append(f"{tag}\t{asset}\t{notes}")
        print(f"[OK] {tag} <- {count} 个文件, {target.stat().st_size // 1024} KiB")

    (out_dir / "manifest.tsv").write_text("\n".join(manifest) + ("\n" if manifest else ""), encoding="utf-8")

    if errors:
        for item in errors:
            print(f"[FAIL] {item}", file=sys.stderr)
        return 1
    if not manifest:
        print("[WARN] 没有需要发布的插件", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
