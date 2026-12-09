"""各 skill 共用的外部工具定位与配置。

`get_tool_path(name, workspace=None)` 查找顺序：

1. 环境变量覆盖（便于不想改 PATH 的场景）：
   - cppcheck: `CPPCHECK_PATH` / `CPPCHECK_EXE`
   - clang-tidy: `CLANG_TIDY_PATH`
   - arm-none-eabi-gcc: `ARM_NONE_EABI_GCC_PATH`
   - gcc: `GCC_PATH`；clang: `CLANG_PATH`
2. 工程配置 `<workspace>/.embedded-skills/tools.json`
3. 当前目录配置（未显式给 workspace 时）
4. 用户配置 `~/.embedded-skills/tools.json`
5. 系统 PATH（`shutil.which`）
6. 常见安装路径（Windows / Linux）

配置文件格式：`{"tools": {"uv4": "C:/Keil/UV4/UV4.exe"}}`，
也兼容直接的 `{"uv4": "..."}` 平铺格式。
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

_ENV_OVERRIDES = {
    "cppcheck": ("CPPCHECK_PATH", "CPPCHECK_EXE"),
    "clang-tidy": ("CLANG_TIDY_PATH",),
    "arm-none-eabi-gcc": ("ARM_NONE_EABI_GCC_PATH",),
    "gcc": ("GCC_PATH",),
    "clang": ("CLANG_PATH",),
}

_COMMON_PATHS = {
    "cppcheck": (
        r"C:\Program Files\Cppcheck\cppcheck.exe",
        r"C:\Program Files (x86)\Cppcheck\cppcheck.exe",
        "/usr/bin/cppcheck",
        "/usr/local/bin/cppcheck",
        "/opt/homebrew/bin/cppcheck",
    ),
    "clang-tidy": (
        r"C:\Program Files\LLVM\bin\clang-tidy.exe",
        "/usr/bin/clang-tidy",
        "/usr/local/bin/clang-tidy",
    ),
    "arm-none-eabi-gcc": (
        r"C:\Program Files (x86)\Arm GNU Toolchain arm-none-eabi\bin\arm-none-eabi-gcc.exe",
        "/usr/bin/arm-none-eabi-gcc",
    ),
}

CONFIG_DIR = ".embedded-skills"


def _home_config() -> Path:
    return Path.home() / CONFIG_DIR / "tools.json"


def _workspace_config(workspace: str | Path | None) -> Path | None:
    if not workspace:
        return None
    return Path(workspace).expanduser().resolve() / CONFIG_DIR / "tools.json"


def _load_config(path: Path | None) -> dict[str, str]:
    if path is None or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    tools = data.get("tools")
    if isinstance(tools, dict):
        data = tools
    return {str(k): str(v) for k, v in data.items() if isinstance(v, str)}


def get_tool_path(name: str, workspace: str | Path | None = None) -> str | None:
    """返回工具路径；找不到时返回 None。"""
    for key in _ENV_OVERRIDES.get(name, ()):
        value = os.environ.get(key)
        if value:
            path = Path(value).expanduser()
            if path.exists():
                return str(path)

    seen: set[Path] = set()
    candidates = [_workspace_config(workspace)]
    if workspace:
        candidates.append(_workspace_config(Path.cwd()))
    else:
        candidates.append(_workspace_config(Path.cwd()))
    candidates.append(_home_config())

    for cfg in candidates:
        if cfg is None or cfg in seen:
            continue
        seen.add(cfg)
        configured = _load_config(cfg).get(name)
        if configured:
            path = Path(configured).expanduser()
            if path.exists():
                return str(path)

    found = shutil.which(name)
    if found:
        return found

    for candidate in _COMMON_PATHS.get(name, ()):
        if Path(candidate).exists():
            return candidate

    return None


def set_tool_path(name: str, path: str, workspace: str | Path | None = None) -> str:
    """保存工具路径，返回配置文件路径。

    给了 workspace 就写进工程的 `.embedded-skills/tools.json`；
    否则写进用户目录 `~/.embedded-skills/tools.json`。
    """
    target = _workspace_config(workspace) if workspace else _home_config()
    if target is None:
        target = _home_config()

    data: dict = {}
    if target.is_file():
        try:
            loaded = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, ValueError):
            data = {}

    tools = data.get("tools")
    if not isinstance(tools, dict):
        tools = {}
    tools[name] = str(path)
    data["tools"] = tools

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(target)


def find_sdk_bundled_openocd_scripts() -> str | None:
    """返回 SDK 自带的 OpenOCD scripts 目录（存在才返回）。

    优先 `OPENOCD_SCRIPTS` 环境变量，其次 `.embedded-skills/openocd-scripts`。
    """
    env = os.environ.get("OPENOCD_SCRIPTS")
    if env and Path(env).expanduser().is_dir():
        return str(Path(env).expanduser())

    for base in (Path.cwd(), Path.home()):
        candidate = base / CONFIG_DIR / "openocd-scripts"
        if candidate.is_dir():
            return str(candidate)
    return None


find_tool = get_tool_path
