#!/usr/bin/env bash
# 安装 embedded-agent-skills 到 ~/.agents/skills
#
# 用法：
#   ./install.sh
#   ./install.sh --force
#   ./install.sh /path/to/skills
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${HOME}/.agents/skills"
FORCE=0

for arg in "$@"; do
    case "$arg" in
        --force|-f) FORCE=1 ;;
        -*) echo "未知参数：$arg" >&2; exit 2 ;;
        *) TARGET="$arg" ;;
    esac
done

ITEMS=(
    shared
    build-cmake build-iar build-idf build-keil build-makefile build-platformio
    flash-idf flash-jlink flash-keil flash-openocd flash-platformio
    debug-gdb-openocd debug-jlink
    memory-analysis rtos-debug static-analysis
)

mkdir -p "$TARGET"
echo "target: $TARGET"

for item in "${ITEMS[@]}"; do
    src="$ROOT/$item"
    dst="$TARGET/$item"

    if [ ! -d "$src" ]; then
        echo "  缺少 $item，跳过" >&2
        continue
    fi

    if [ -e "$dst" ]; then
        if [ "$FORCE" -eq 0 ]; then
            echo "  已存在，跳过：$dst（加 --force 覆盖）" >&2
            continue
        fi
        rm -rf "$dst"
    fi

    cp -R "$src" "$dst"
    echo "  installed $item"
done

echo "完成。可在仓库目录运行：python3 scripts/check_skills.py"
