# 一次 shared 目录缺失，让 16 个嵌入式 Skill 全部失效

> **GitHub 仓库（全部代码 + 一键安装）**：<https://github.com/Asxiangeshennan/embedded-agent-skills>
>
> **CSDN 同步发布**：<https://blog.csdn.net/2503_93333717/article/details/172135626>
>
> 环境：Windows 11 + Python 3.12 + Keil MDK 5.43 + cppcheck 2.22

## 一、背景：让 AI 帮你编译、烧录、调试

这两年 AI 编程助手已经能写不错的 C 代码，但真到了嵌入式项目里，瓶颈往往不是“写代码”，而是：

- 工程是 `.uvprojx` / `.ewp`，不是 CMake；
- 编译要调 `UV4.exe`、`iarbuild`；
- 烧录要拼 OpenOCD / J-Link 命令；
- 静态分析要喂几十个 `-I` 和芯片宏；
- 调试还要看 RTOS 任务栈。

所以我给 AI Agent 装了一套 skill：`build-keil`、`flash-openocd`、`debug-jlink`、`static-analysis`……每个 skill 负责一类硬件工具，Agent 按需调用。日常用法大概是这样：

```bash
python ~/.agents/skills/build-keil/scripts/keil_builder.py \
  --project firmware/MDK-ARM/app.uvprojx --target Debug
```

直到有一天，我把这套 skill 换到另一台机器上，问题出现了。

## 二、现象：不是全崩，而是“看起来正常”

一开始只发现 `static-analysis` 直接用不了：

```text
ModuleNotFoundError: No module named 'tool_config'
```

但更麻烦的是 `build-keil`、`flash-openocd` 这些——它们**不报错**，只是永远说“找不到工具”：

```text
📊 Keil MDK 环境探测结果：
  ❌ UV4.exe
```

可 `UV4.exe` 明明就在 `C:\Keil_v5\UV4\` 下面。

继续翻代码才发现，这些 skill 的 import 是这么写的：

```python
try:
    from tool_config import get_tool_path, set_tool_path
    from profile_store import add_profile_args, resume_profile, ...
except ImportError:
    def get_tool_path(name, workspace=None):
        return None
    def set_tool_path(name, path, workspace=None):
        return None
```

也就是说：**共享模块不存在时，它们会静默退化成空实现**。不崩溃、不报警，只是所有工具探测都返回 `None`。这比直接报错难查得多。

而 `build-idf` / `flash-idf` 更直接：

```text
ModuleNotFoundError: No module named 'idf_env'
```

## 三、根因：`shared/` 目录整个没装

这套 skill 的目录约定是：

```text
~/.agents/skills/
├── shared/                 # 共享模块
│   ├── tool_config.py
│   ├── profile_store.py
│   └── idf_env.py
├── build-keil/
├── flash-openocd/
└── ...
```

脚本会这样找共享目录：

```python
_SCRIPT_DIR = Path(__file__).resolve().parent          # .../build-keil/scripts
_SKILLS_DIR = _SCRIPT_DIR.parent.parent                # .../.agents/skills
for candidate in [_SKILLS_DIR / "shared", _SKILLS_DIR.parent / "shared"]:
    if (candidate / "tool_config.py").exists():
        sys.path.insert(0, str(candidate))
        break
from tool_config import get_tool_path
```

但安装包里**只有 skill 目录，没有 `shared/`**。于是：

- `static-analysis`：硬崩；
- `build-*` / `flash-*`：被 `try/except` 吞掉，静默退化；
- IDF 两个：硬崩。

## 四、修复：三个共享模块

### 4.1 `tool_config.py`：工具到底在哪

核心是一个带优先级的查找函数：

```python
def get_tool_path(name, workspace=None):
    # 1. 环境变量（CPPCHECK_PATH / CLANG_TIDY_PATH / ARM_NONE_EABI_GCC_PATH ...）
    # 2. <workspace>/.embedded-skills/tools.json
    # 3. 当前目录 .embedded-skills/tools.json
    # 4. ~/.embedded-skills/tools.json
    # 5. 系统 PATH
    # 6. 常见安装路径（C:\Keil_v5、C:\Program Files\Cppcheck ...）
```

配置文件长这样：

```json
{
  "tools": {
    "uv4": "C:/Keil_v5/UV4/UV4.exe",
    "openocd": "C:/OpenOCD/bin/openocd.exe",
    "cppcheck": "C:/tools/cppcheck/cppcheck.exe"
  }
}
```

`set_tool_path(name, path, workspace)` 负责写回。给了 `workspace` 就写工程配置，否则写用户配置。这样不同项目可以用不同版本的 Keil / OpenOCD，不会互相污染。

### 4.2 `profile_store.py`：把“上次怎么编译的”记住

嵌入式工程的参数很多：工程文件、target、探针、烧录地址、串口……每次都敲一遍不现实。

这个模块给所有 build/flash/debug skill 注入了统一参数：

| 参数 | 作用 |
| --- | --- |
| `--workspace DIR` | 工程根目录（默认从 cwd 向上找 `.git` / `*.uvprojx` / `CMakeLists.txt`） |
| `--profile NAME` | 配置名，默认 `default` |
| `--list-profiles` | 列出已保存配置 |
| `--show-profile` | 打印 JSON |
| `--delete-profile` | 删除 |
| `--no-save-profile` | 本次不保存 |

存储布局：

```text
<workspace>/.embedded-skills/
├── tools.json                 # 工具路径
├── project.json               # 最近一次成功配置
└── profiles/<skill>/<name>.json
```

恢复时有个细节：**只填充命令行没有显式给出的字段**。

```python
if current in (None, "", [], ()):
    setattr(args, dest, data[key])
```

也就是说，配置里存了 `Debug`，你这次敲了 `--target Release`，最终用的还是 `Release`，不会被旧配置覆盖。

### 4.3 `idf_env.py`：ESP-IDF 探测

`build-idf` / `flash-idf` 需要一个 `get_idf_env()`，返回：

- `env`：补好 `IDF_PATH` / `PATH` 的环境变量；
- `idf_py_cmd`：`["python", "<idf>/tools/idf.py"]` 或 PATH 里的 `idf.py`；
- `source`：`PATH` / `IDF_PATH`；
- `version`：`idf.py --version` 的首行。

找不到就返回 `None`，调用方报 `environment-missing`，而不是 import 崩溃。

## 五、顺手增强：让静态分析真的能分析 STM32

原来的 `static_analyzer.py` 只有 `--source`，没有 `--include` / `--define`。对 STM32 工程来说这等于没法用：CMSIS、HAL、FreeRTOS 的头文件一个都找不到。

新增参数：

```bash
python static_analyzer.py --cppcheck \
  --source Core/Src/main.c Hiwonder/System/app.c \
  --include Core/Inc Drivers/CMSIS/Include Drivers/STM32F4xx_HAL_Driver/Inc \
  --define USE_HAL_DRIVER STM32F407xx __GNUC__=9 \
  --enable all --inconclusive --check-level exhaustive
```

这里有个**非常隐蔽的坑**：如果不定义 `__GNUC__`，CMSIS 的 `cmsis_compiler.h` 会走到：

```c
#error Unknown compiler.
```

cppcheck 不会因此停下，而是**继续分析一个没有 CMSIS 定义的世界**。结果看起来“0 错误”，其实是假分析。判断方法很简单：打开 `missingInclude` 信息，如果 `stm32f4xx_hal.h`、`core_cm4.h` 全在“找不到”列表里，就说明头文件根本没进来。

另外还加了：

- `--include-file`：每行一个 `-I` / `-D`，适合几十个目录的工程；
- `--check-level exhaustive`：挖死代码、变量作用域；
- `--extra-arg=--suppress=...`：屏蔽厂商头文件的已知误报；
- `--timeout`：exhaustive 不再被 300 秒打断。

## 六、验证结果

在 Windows 11 + Python 3.12 上：

- 16 个 skill 的 `--help` 全部返回 0；
- `build-keil --detect`：找到 `UV4.exe`、`armcc`、`armclang`；
- `build-cmake --detect`：找到 CMake 4.4 + Ninja 1.13；
- `flash-keil --detect`：找到 `UV4.exe`；
- `static-analysis` 对一个 STM32F407 工程跑完 exhaustive：
  - 自研代码 0 个 error / warning；
  - 2 条 CMSIS 指针比较 + 1 条 LVGL 除零，均为厂商代码误报；
- `build-idf --detect`：未安装 ESP-IDF 时正确返回 `environment-missing`。

仓库自带冒烟测试，CI 每次 push 都会跑：

```bash
python scripts/check_skills.py
```

## 七、怎么用

最省事的是直接用 npm / npx（不需要发布到 registry，从 GitHub 装）：

```bash
npx github:Asxiangeshennan/embedded-agent-skills
```

或者全局安装：

```bash
npm install -g github:Asxiangeshennan/embedded-agent-skills
embedded-agent-skills
```

也可以手动 clone：

```bash
git clone https://github.com/Asxiangeshennan/embedded-agent-skills.git
cd embedded-agent-skills
```


Windows：

```powershell
.\install.ps1          # 已存在的目录会跳过
.\install.ps1 -Force   # 覆盖（先备份 ~/.agents/skills）
```

Linux / macOS：

```bash
./install.sh
./install.sh --force
```

安装后目录结构：

```text
~/.agents/skills/
├── shared/
├── build-keil/
├── flash-openocd/
└── ...
```

然后就可以让 Agent 直接用了，例如：

```bash
# 探测 Keil
python ~/.agents/skills/build-keil/scripts/keil_builder.py --detect

# 编译
python ~/.agents/skills/build-keil/scripts/keil_builder.py \
  --project firmware/MDK-ARM/app.uvprojx --target Debug

# 烧录
python ~/.agents/skills/flash-openocd/scripts/openocd_flasher.py \
  --detect --artifact build/app.hex --interface stlink
```

## 八、仓库与结语

仓库地址：

**<https://github.com/Asxiangeshennan/embedded-agent-skills>**

包含 16 个 skill：

- 构建：Keil / IAR / CMake / Makefile / PlatformIO / ESP-IDF
- 烧录：J-Link / OpenOCD / Keil / PlatformIO / ESP-IDF
- 调试：GDB+OpenOCD / J-Link / RTOS
- 分析：内存 / cppcheck / MISRA

MIT 协议。仓库不包含任何厂商工具链，Keil、IAR、J-Link、ESP-IDF 等商标归各自所有者。

如果你也在用 AI Agent 做嵌入式开发，欢迎直接拿走；遇到不适配的厂商版本，改 `shared/tool_config.py` 里的候选路径就行。

> 最后提醒一句：**能编译不等于能烧录**。第一次上手某个 skill，先跑 `--detect`，确认探针、目标板和电压都对，再执行写操作。

---

**GitHub 仓库**：<https://github.com/Asxiangeshennan/embedded-agent-skills>

**CSDN 文章**：<https://blog.csdn.net/2503_93333717/article/details/172135626>

**一键安装**：

```bash
npx github:Asxiangeshennan/embedded-agent-skills
```
