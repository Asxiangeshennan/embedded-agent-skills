"""Workspace-scoped profiles shared by build/flash/debug skills.

Layout (inside the project workspace):

    <workspace>/.embedded-skills/
        tools.json                 # tool name -> executable path
        project.json               # last successful project-level settings
        profiles/<skill>/<name>.json

All functions are intentionally dependency-free and safe to call when files
do not exist yet.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

CONFIG_DIR = ".embedded-skills"

# 判断“工程根目录”的标记（支持 glob）
_PROJECT_MARKERS = (
    ".git",
    ".hg",
    "platformio.ini",
    "CMakeLists.txt",
    "Makefile",
    "makefile",
    "sdkconfig",
    "*.uvprojx",
    "*.uvproj",
    "*.ewp",
    "*.ioc",
    "*.code-workspace",
)

_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def _sanitize_name(name: str | None) -> str:
    name = (name or "default").strip()
    name = _NAME_RE.sub("_", name)
    return name or "default"


def config_dir(workspace: str | Path) -> Path:
    return Path(workspace).expanduser().resolve() / CONFIG_DIR


def project_profile_path(workspace: str | Path) -> Path:
    return config_dir(workspace) / "project.json"


def profiles_dir(workspace: str | Path, skill_name: str) -> Path:
    return config_dir(workspace) / "profiles" / skill_name


def profile_path(workspace: str | Path, skill_name: str, name: str | None) -> Path:
    return profiles_dir(workspace, skill_name) / f"{_sanitize_name(name)}.json"


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_json(path: Path, data: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def _has_marker(path: Path) -> bool:
    for marker in _PROJECT_MARKERS:
        if "*" in marker:
            if any(path.glob(marker)):
                return True
        elif (path / marker).exists():
            return True
    return False


def resolve_profile_workspace(args: Any, script_path: str | None = None,
                              fallback: str | None = None) -> Path:
    """Resolve the workspace root.

    Priority: ``--workspace`` argument -> markers found by walking up from the
    current directory -> ``fallback``/``script_path`` directory -> cwd.
    """
    explicit = getattr(args, "workspace", None) if args is not None else None
    if explicit:
        return Path(explicit).expanduser().resolve()

    start = Path.cwd().resolve()
    current = start
    for _ in range(12):
        if _has_marker(current):
            return current
        if current.parent == current:
            break
        current = current.parent

    if fallback:
        return Path(fallback).expanduser().resolve()
    if script_path:
        return Path(script_path).expanduser().resolve().parent
    return start


def add_profile_args(parser: Any) -> Any:
    """Add shared ``--workspace`` / profile options to an argparse parser."""
    group = parser.add_argument_group("profile")
    group.add_argument(
        "--workspace",
        help="工程根目录（默认从当前目录向上查找 .git/uvprojx/CMakeLists.txt 等）",
    )
    group.add_argument("--profile", default="default", help="配置名（默认 default）")
    group.add_argument("--no-save-profile", action="store_true",
                       help="成功后不保存配置")
    group.add_argument("--list-profiles", action="store_true", help="列出已保存配置")
    group.add_argument("--show-profile", nargs="?", const="default", metavar="NAME",
                       help="打印配置内容")
    group.add_argument("--delete-profile", nargs="?", const="default", metavar="NAME",
                       help="删除配置")
    return group


def handle_profile_actions(args: Any, workspace: str | Path, skill_name: str) -> bool:
    """Handle list/show/delete profile actions.

    Returns True when an action was handled. The caller normally lets the
    process exit, so these actions raise ``SystemExit(0)`` after printing.
    """
    if getattr(args, "list_profiles", False):
        directory = profiles_dir(workspace, skill_name)
        names = sorted(p.stem for p in directory.glob("*.json")) if directory.is_dir() else []
        if names:
            print(f"📋 {skill_name} 已保存配置（{directory}）：")
            for name in names:
                print(f"  - {name}")
        else:
            print(f"📋 {skill_name} 还没有保存过配置（{directory}）")
        raise SystemExit(0)

    show = getattr(args, "show_profile", None)
    if show:
        path = profile_path(workspace, skill_name, show)
        data = _read_json(path)
        if data:
            print(f"📄 {path}")
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"❌ 配置不存在：{path}")
            raise SystemExit(1)
        raise SystemExit(0)

    delete = getattr(args, "delete_profile", None)
    if delete:
        path = profile_path(workspace, skill_name, delete)
        if path.is_file():
            path.unlink()
            print(f"🗑️ 已删除 {path}")
            raise SystemExit(0)
        print(f"❌ 配置不存在：{path}")
        raise SystemExit(1)

    return False


def resume_profile(args: Any, workspace: str | Path, skill_name: str,
                   fields: dict[str, str]) -> None:
    """Fill unset argparse values from the saved profile.

    ``fields`` maps profile keys to argparse attribute names. Explicit CLI
    values win; only None / empty / False destinations are filled.
    """
    profile_file = profile_path(workspace, skill_name, getattr(args, "profile", "default"))
    data = _read_json(profile_file)
    if not data:
        data = _read_json(project_profile_path(workspace))
    if not data:
        return

    for key, dest in fields.items():
        if key not in data:
            continue
        current = getattr(args, dest, None)
        if current in (None, "", [], ()):
            setattr(args, dest, data[key])


def save_profile(workspace: str | Path, skill_name: str, name: str | None,
                 data: dict[str, Any]) -> str:
    path = profile_path(workspace, skill_name, name)
    existing = _read_json(path)
    existing.update(data)
    _write_json(path, existing)
    return str(path)


def update_project_profile(workspace: str | Path, data: dict[str, Any]) -> str:
    path = project_profile_path(workspace)
    existing = _read_json(path)
    existing.update(data)
    _write_json(path, existing)
    return str(path)


def print_resume_hint(script_path: str, cfg_path: str | None, skill_name: str,
                      name: str | None = None,
                      action_args: list[str] | None = None) -> None:
    if not cfg_path:
        return
    try:
        workspace = Path(cfg_path).resolve().parents[3]
    except (IndexError, OSError):
        workspace = Path.cwd()

    parts = ["python", str(script_path), "--workspace", str(workspace)]
    if name:
        parts.extend(["--profile", str(name)])
    if action_args:
        parts.extend(str(a) for a in action_args)

    print("\n💡 下次可直接复用：")
    print("  " + " ".join(f'"{p}"' if " " in p else p for p in parts))
