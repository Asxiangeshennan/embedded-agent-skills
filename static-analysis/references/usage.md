# 静态分析 Skill 用法

这个 skill 自带了一个可执行脚本 [scripts/static_analyzer.py](../scripts/static_analyzer.py)，适合在需要对嵌入式 C/C++ 代码进行静态分析或 MISRA 合规检查时直接调用。

## 能力概览

- 探测 cppcheck、clang-tidy、GCC analyzer 可用性
- 运行 cppcheck 分析并解析 XML 输出
- 运行 clang-tidy 分析并解析输出
- 运行 GCC `-fanalyzer` 路径敏感分析
- MISRA-C 2012 合规检查
- 按严重级别分组输出结果
- 支持 STM32/裸机工程：`--include` / `--define` / `--include-file` 补头文件与宏

## 基础用法

```bash
# 探测工具
python3 skills/static-analysis/scripts/static_analyzer.py --detect

# cppcheck 分析
python3 skills/static-analysis/scripts/static_analyzer.py \
  --cppcheck --source src/

# cppcheck + MISRA 合规
python3 skills/static-analysis/scripts/static_analyzer.py \
  --cppcheck --source src/ --misra

# clang-tidy 分析
python3 skills/static-analysis/scripts/static_analyzer.py \
  --clang-tidy --source src/ --compile-db build/compile_commands.json

# GCC analyzer
python3 skills/static-analysis/scripts/static_analyzer.py \
  --gcc-analyzer --source src/main.c src/uart.c

# 只看摘要
python3 skills/static-analysis/scripts/static_analyzer.py \
  --cppcheck --source src/ --summary
```

## STM32 / 裸机工程

裸机工程通常需要几十个 `-I` 和若干宏，直接传入即可：

```bash
python3 static_analyzer.py --cppcheck \
  --source Core/Src/main.c Hiwonder/System/app.c \
  --include Core/Inc Drivers/CMSIS/Include Drivers/STM32F4xx_HAL_Driver/Inc \
  --define USE_HAL_DRIVER STM32F407xx \
  --enable all --inconclusive --check-level exhaustive
```

头文件目录太多时，用文件列出（每行一个编译选项，`#` 开头为注释）：

```text
# cppcheck_includes.txt
-IC:/project/Core/Inc
-IC:/project/Drivers/CMSIS/Include
-IC:/project/Drivers/STM32F4xx_HAL_Driver/Inc
-DSTM32F407xx
```

```bash
python3 static_analyzer.py --cppcheck --source Core/Src/main.c \
  --include-file cppcheck_includes.txt --enable all --inconclusive
```

注意：

- **必须补齐目标芯片宏**（如 `-DSTM32F407xx`），否则 CMSIS 头文件会 `#error`，后续头文件不会被真正解析，结果不可信；
- cppcheck 不是编译器，最终仍要用 Keil/IAR/CMake 真编译一遍；
- Windows 上如果 cppcheck 不在 PATH，设置 `CPPCHECK_PATH` 指向 `cppcheck.exe`（见下节）。

## 工具定位

脚本按以下顺序找工具：

1. 环境变量：`CPPCHECK_PATH`、`CLANG_TIDY_PATH`、`ARM_NONE_EABI_GCC_PATH`、`GCC_PATH`；
2. 系统 PATH；
3. 常见安装路径。

```powershell
# Windows 示例：用解包的 cppcheck
$env:CPPCHECK_PATH = "C:\tools\cppcheck\cppcheck.exe"
python skills\static-analysis\scripts\static_analyzer.py --detect
```

## 参数说明

| 参数 | 说明 |
| --- | --- |
| `--detect` | 探测静态分析工具可用性 |
| `--cppcheck` | 运行 cppcheck |
| `--clang-tidy` | 运行 clang-tidy |
| `--gcc-analyzer` | 运行 GCC `-fanalyzer` |
| `--source` | 源码目录或文件列表（cppcheck 支持多个） |
| `--misra` | 启用 MISRA-C 2012 检查 |
| `--compile-db` | compile_commands.json 路径 |
| `--severity` | 最低过滤级别（默认 style；也作为 `--enable` 的默认值） |
| `--enable` | cppcheck `--enable` 类别，如 `all` 或 `warning,style` |
| `--inconclusive` | 启用 cppcheck 不确定项 |
| `--check-level` | `normal` / `exhaustive`（后者慢但能挖出死代码、作用域问题） |
| `--include` | 头文件搜索目录（可多个） |
| `--define` | 预处理宏（可多个） |
| `--include-file` | 文件：每行一个 `-I`/`-D`/其他编译选项 |
| `--extra-arg` | 透传给分析工具的额外参数，如 `--extra-arg=--suppress=missingIncludeSystem` |
| `--timeout` | 单个工具超时秒数（默认 900） |
| `--summary` | 只输出统计摘要 |
| `-v`, `--verbose` | 详细输出 |

## 工具对比

| 工具 | 优势 | 缺点 | 推荐场景 |
|------|------|------|----------|
| cppcheck | 嵌入式友好，MISRA 支持 | 误报率中等 | 日常检查、MISRA 合规 |
| clang-tidy | 准确性高，现代 C++ | 需要编译数据库 | 精确分析 |
| GCC -fanalyzer | 路径敏感，无需额外安装 | 需要 GCC 12+ | 深度缺陷检测 |

## 生成 compile_commands.json

clang-tidy 需要编译数据库才能准确分析。生成方法：

```bash
# CMake
cmake -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -B build

# Bear（适用于 Makefile）
bear -- make

# PlatformIO
pio run -t compiledb
```

## 返回码

- `0`：分析完成（可能有发现但无 error 级别）
- `1`：参数非法、工具缺失、或有 error 级别发现

> 厂商头文件里的已知误报（如 CMSIS 指针比较、LVGL 除零）会以 error 返回 1；
> 用 `--extra-arg=--suppress=<id>` 屏蔽，或忽略这类返回码。
