"""ESP-IDF 环境探测（供 build-idf / flash-idf skill 共用）。

返回一个 `IdfEnv`：
    env        运行 idf.py 所需的环境变量（在 os.environ 基础上补 IDF_PATH / PATH）
    idf_py_cmd 调用 idf.py 的完整命令（列表）
    source     发现方式：PATH / IDF_PATH / configured
    version    `idf.py --version` 的首行（取不到为 None）

没有安装 ESP-IDF 时返回 None，调用方会报 environment-missing。
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class IdfEnv:
    env: dict[str, str]
    idf_py_cmd: list[str]
    source: str
    version: Optional[str] = None


def _configured_idf_path(workspace: str | Path | None) -> Optional[Path]:
    """从 <workspace>/.embedded-skills/tools.json 读取 idf-path。"""
    if not workspace:
        return None
    config = Path(workspace).expanduser().resolve() / ".embedded-skills" / "tools.json"
    if not config.is_file():
        return None
    try:
        import json
        data = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    tools = data.get("tools", data) if isinstance(data, dict) else {}
    value = tools.get("idf-path") or tools.get("idf_path")
    if value and Path(value).expanduser().is_dir():
        return Path(value).expanduser()
    return None


def _candidate_idf_paths(workspace: str | Path | None) -> list[Path]:
    candidates: list[Path] = []
    configured = _configured_idf_path(workspace)
    if configured:
        candidates.append(configured)
    env_path = os.environ.get("IDF_PATH")
    if env_path:
        candidates.append(Path(env_path).expanduser())
    candidates.append(Path.home() / "esp" / "esp-idf")
    for base in (Path("C:/Espressif/frameworks"), Path("/opt/esp-idf")):
        if base.is_dir():
            candidates.extend(sorted(base.glob("esp-idf*")))
    return candidates


def _find_idf_py(workspace: str | Path | None) -> tuple[Optional[list[str]], Optional[Path], str]:
    # 1) PATH 里的 idf.py
    found = shutil.which("idf.py")
    if found:
        return [found], None, "PATH"

    # 2) IDF_PATH/tools/idf.py
    for root in _candidate_idf_paths(workspace):
        script = root / "tools" / "idf.py"
        if script.is_file():
            return [sys.executable, str(script)], root, "IDF_PATH"
    return None, None, ""


def _detect_version(cmd: list[str], env: dict[str, str]) -> Optional[str]:
    try:
        result = subprocess.run(
            cmd + ["--version"], capture_output=True, text=True, timeout=20, env=env,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    output = (result.stdout or "") + "\n" + (result.stderr or "")
    match = re.search(r"(ESP-IDF\s+v?[\w.\-]+)", output)
    if match:
        return match.group(1).strip()
    first = output.strip().splitlines()
    return first[0].strip() if first else None


def get_idf_env(workspace: str | Path | None = None) -> Optional[IdfEnv]:
    cmd, idf_path, source = _find_idf_py(workspace)
    if not cmd:
        return None

    env = dict(os.environ)
    if idf_path:
        env["IDF_PATH"] = str(idf_path)
        tools_dir = str(idf_path / "tools")
        env["PATH"] = tools_dir + os.pathsep + env.get("PATH", "")

    return IdfEnv(env=env, idf_py_cmd=cmd, source=source,
                  version=_detect_version(cmd, env))
