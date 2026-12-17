# Embedded Agent Skills

[![check](https://github.com/Asxiangeshennan/embedded-agent-skills/actions/workflows/check.yml/badge.svg)](https://github.com/Asxiangeshennan/embedded-agent-skills/actions/workflows/check.yml)
[![CSDN](https://img.shields.io/badge/CSDN-%E9%98%85%E8%AF%BB%E5%8E%9F%E6%96%87-red.svg)](https://blog.csdn.net/2503_93333717/article/details/172135626)

给 AI 编程 Agent（OpenCode / Claude Code 等）用的**嵌入式 C/C++ 工具链 skill 合集**：

- **构建**：Keil MDK、IAR、CMake、Makefile、PlatformIO、ESP-IDF
- **烧录**：J-Link、OpenOCD、Keil、PlatformIO、ESP-IDF
- **调试**：GDB + OpenOCD、J-Link GDB Server、RTOS 感知调试
- **分析**：ELF/Map 内存分析、cppcheck / clang-tidy / GCC `-fanalyzer` / MISRA-C

每个 skill 都是一个独立目录（`SKILL.md` + `scripts/` + `references/`），可以直接复制进
`~/.agents/skills/` 使用。

## 包含的 skill

| 分类 | Skill | 用途 |
| --- | --- | --- |
| 构建 | `build-keil` | 解析 `.uvprojx`，调用 `UV4.exe` 编译，定位 hex/axf |
| 构建 | `build-iar` | 解析 `.ewp`，调用 `iarbuild` |
| 构建 | `build-cmake` | 配置/构建 CMake 工程（Ninja/Make、ARM GCC） |
| 构建 | `build-makefile` | 裸 Makefile 工程构建 |
| 构建 | `build-platformio` | `pio run` 构建 |
| 构建 | `build-idf` | `idf.py build` / `set-target` |
| 烧录 | `flash-jlink` | J-Link 烧录、RTT 日志 |
| 烧录 | `flash-openocd` | OpenOCD 烧录、探针/目标探测 |
| 烧录 | `flash-keil` | 走 Keil 内置调试器烧录 |
| 烧录 | `flash-platformio` | `pio run -t upload` |
| 烧录 | `flash-idf` | `idf.py flash` |
| 调试 | `debug-gdb-openocd` | OpenOCD + GDB 会话、崩溃现场 |
| 调试 | `debug-jlink` | J-Link GDB Server + GDB |
| 调试 | `rtos-debug` | FreeRTOS/RT-Thread/Zephyr 任务、栈、死锁 |
| 分析 | `memory-analysis` | `.map` / ELF 内存占用、符号排名、版本对比 |
| 分析 | `static-analysis` | cppcheck / clang-tidy / GCC analyzer / MISRA |

## 为什么有这个仓库

这套 skill 原本依赖一个共享目录 `~/.agents/skills/shared/`，但安装包里没有它，导致：

- `static-analysis` 一启动就 `ModuleNotFoundError: tool_config`；
- `build-*` / `flash-*` 里的 `try: from tool_config import ... except ImportError` 全部退化成**空实现**——不报错，但永远探测不到工具、也不保存配置；
- `build-idf` / `flash-idf` 还缺一个 `idf_env`，直接 import 崩溃。

本仓库补上了三个共享模块，并做了两处增强：

| 模块 | 作用 |
| --- | --- |
| `shared/tool_config.py` | 工具定位：环境变量 → 工程配置 → 用户配置 → PATH → 常见路径；支持 `set_tool_path` 持久化 |
| `shared/profile_store.py` | 工程级 profile：`--workspace` / `--profile`、保存/恢复、`--list/show/delete-profile` |
| `shared/idf_env.py` | ESP-IDF 探测：PATH / `IDF_PATH` / 工程配置，返回环境、`idf.py` 命令和版本 |

另外 `static-analysis` 新增了裸机工程必需的参数：

- `--include` / `--define` / `--include-file`：头文件目录和芯片宏；
- `--enable` / `--inconclusive` / `--check-level exhaustive`：深度检查；
- `--extra-arg`：透传 `--suppress=...`；
- `--timeout`：避免 exhaustive 被 300 秒超时打断。

## 安装

### npm / npx（推荐）

已发布到 npmjs（v1.0.0）：https://www.npmjs.com/package/embedded-agent-skills

```bash
# 直接运行安装器（不落地全局包）
npx --yes embedded-agent-skills

# 或全局安装，之后用 embedded-agent-skills 命令
npm install -g embedded-agent-skills
embedded-agent-skills
```

也可以直接从 GitHub 安装（无需 npmjs 同步）：

```bash
npx github:Asxiangeshennan/embedded-agent-skills
npm install -g github:Asxiangeshennan/embedded-agent-skills
```

常用参数：

```bash
embedded-agent-skills --target /path/to/skills   # 自定义目录
embedded-agent-skills --force                    # 覆盖已存在的目录
embedded-agent-skills --dry-run                  # 只预览
embedded-agent-skills --list                     # 列出会安装的条目
```

### Windows

```powershell
git clone https://github.com/Asxiangeshennan/embedded-agent-skills.git
cd embedded-agent-skills
.\install.ps1            # 已存在的目录会跳过
.\install.ps1 -Force     # 覆盖（建议先备份 ~/.agents/skills）
```

### Linux / macOS

```bash
git clone https://github.com/Asxiangeshennan/embedded-agent-skills.git
cd embedded-agent-skills
./install.sh             # 已存在的目录会跳过
./install.sh --force     # 覆盖（建议先备份 ~/.agents/skills）
```

### 手动

把 `shared/` 和需要的 skill 目录复制到 `~/.agents/skills/` 即可：

```text
~/.agents/skills/
├── shared/                # 必须
├── build-keil/
├── flash-openocd/
└── ...
```

> skill 脚本会向上找 `shared/`（`<skills>/shared` 或 `~/.agents/shared`），
> 所以 `shared/` 必须和 skill 目录同级。

## 快速开始

### 1. 环境探测

```bash
python ~/.agents/skills/build-keil/scripts/keil_builder.py --detect
python ~/.agents/skills/build-cmake/scripts/cmake_builder.py --detect
python ~/.agents/skills/flash-openocd/scripts/openocd_flasher.py --detect
python ~/.agents/skills/static-analysis/scripts/static_analyzer.py --detect
```

### 2. 编译 Keil 工程

```bash
# 扫描工程文件
python ~/.agents/skills/build-keil/scripts/keil_builder.py --scan ./firmware

# 编译（探测 + 构建一次完成）
python ~/.agents/skills/build-keil/scripts/keil_builder.py \
  --project firmware/MDK-ARM/app.uvprojx --target Debug
```

### 3. 烧录（OpenOCD）

```bash
python ~/.agents/skills/flash-openocd/scripts/openocd_flasher.py \
  --detect --artifact build/app.hex --interface stlink
```

### 4. 静态分析（STM32 示例）

```bash
python ~/.agents/skills/static-analysis/scripts/static_analyzer.py --cppcheck \
  --source Core/Src/main.c Hiwonder/System/app.c \
  --include Core/Inc Drivers/CMSIS/Include Drivers/STM32F4xx_HAL_Driver/Inc \
  --define USE_HAL_DRIVER STM32F407xx __GNUC__=9 \
  --enable all --inconclusive --check-level exhaustive
```

头文件太多时用文件列出（每行一个编译选项）：

```text
# includes.txt
-IC:/project/Core/Inc
-IC:/project/Drivers/CMSIS/Include
-DSTM32F407xx
```

```bash
python ~/.agents/skills/static-analysis/scripts/static_analyzer.py \
  --cppcheck --source Core/Src/main.c --include-file includes.txt
```

> **踩坑**：STM32 工程不定义 `__GNUC__` 时，CMSIS 的 `cmsis_compiler.h` 会直接
> `#error Unknown compiler`，后面的头文件根本不会被解析——结果看起来“没问题”，
> 其实是假分析。另外必须补 `-DSTM32xxxxx`，否则 `stm32f4xx.h` 也会报错。

## 配置

### 工具路径

查找顺序：

1. 环境变量：`CPPCHECK_PATH`、`CLANG_TIDY_PATH`、`ARM_NONE_EABI_GCC_PATH`、`GCC_PATH`；
2. `<workspace>/.embedded-skills/tools.json`；
3. 当前目录 `.embedded-skills/tools.json`；
4. `~/.embedded-skills/tools.json`；
5. 系统 PATH；
6. 常见安装路径。

`--save-config`（部分 skill 支持）会把探测到的路径写进配置：

```json
{
  "tools": {
    "uv4": "C:/Keil_v5/UV4/UV4.exe",
    "openocd": "C:/OpenOCD/bin/openocd.exe"
  }
}
```

### Profile

构建/烧录/调试 skill 支持工程级配置：

```bash
# 成功后自动保存
python .../keil_builder.py --project app.uvprojx --target Debug

# 下次直接复用
python .../keil_builder.py --profile default

# 管理配置
python .../keil_builder.py --list-profiles
python .../keil_builder.py --show-profile default
python .../keil_builder.py --delete-profile default
```

存储位置：

```text
<workspace>/.embedded-skills/
├── tools.json
├── project.json
└── profiles/<skill>/<name>.json
```

`resume_profile` 只填充命令行**没有显式给出**的字段，不会覆盖你本次输入。

## 依赖

| 用途 | 工具 |
| --- | --- |
| 运行 skill | Python 3.9+（仅标准库） |
| Keil 构建/烧录 | Keil MDK（`UV4.exe`） |
| IAR 构建 | IAR Embedded Workbench（`iarbuild`） |
| CMake/Makefile | CMake、Ninja/Make、ARM GNU Toolchain |
| PlatformIO | `pio` |
| ESP-IDF | `idf.py` |
| J-Link | SEGGER J-Link 软件 |
| OpenOCD | OpenOCD 0.11+ |
| 静态分析 | cppcheck 2.x（clang-tidy / GCC 12+ 可选） |
| 内存分析 | `arm-none-eabi-size` / `nm` / `objdump` |

仓库**不包含**任何厂商工具链或 SDK，只包含调用它们的脚本。

## 验证

本仓库自带冒烟测试：

```bash
python scripts/check_skills.py      # 16 个 skill 的 --help 全部成功
```

已在 Windows 11 + Python 3.12 上验证：

- 16 个 skill CLI `--help` 全部返回 0；
- `build-keil --detect` 找到 `UV4.exe` / `armcc` / `armclang`；
- `build-cmake --detect` 找到 CMake 4.4 + Ninja 1.13；
- `flash-keil --detect` 找到 `UV4.exe`；
- `static-analysis` 对 STM32F407 工程完成 exhaustive 扫描（自研代码 0 error）。

未在本机验证（缺少对应工具链）：IAR、PlatformIO、ESP-IDF、J-Link 的真实构建/烧录。
CLI 与导入路径均通过冒烟测试。

## 目录结构

```text
embedded-agent-skills/
├── shared/
│   ├── tool_config.py
│   ├── profile_store.py
│   └── idf_env.py
├── build-*/
├── flash-*/
├── debug-*/
├── memory-analysis/
├── rtos-debug/
├── static-analysis/
├── bin/install.js
├── package.json
├── scripts/check_skills.py
├── install.ps1
├── install.sh
├── docs/csdn-article.md
└── .github/workflows/check.yml
```

## 相关文章

- GitHub 版：[一次 shared 目录缺失，让 16 个嵌入式 Skill 全部失效](docs/csdn-article.md)
- CSDN 版：[同标题](https://blog.csdn.net/2503_93333717/article/details/172135626)

## 说明

- 这些 skill 通过命令行调用厂商工具，Keil、IAR、J-Link、ESP-IDF、PlatformIO 等
  商标与版权归各自所有者；
- 烧录/调试会直接操作硬件，请先确认目标板、电压和探针连接，必要时先 `--detect`；
- 本仓库是个人使用的 skill 集合整理，不保证适配所有厂商版本，欢迎按需修改。

## License

MIT，见 [LICENSE](LICENSE)。
