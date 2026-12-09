# 安装 embedded-agent-skills 到 ~/.agents/skills
#
# 用法：
#   .\install.ps1
#   .\install.ps1 -Force
#   .\install.ps1 -Target D:\skills
param(
    [string]$Target = (Join-Path $env:USERPROFILE '.agents\skills'),
    [switch]$Force
)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

$items = @(
    'shared',
    'build-cmake', 'build-iar', 'build-idf', 'build-keil',
    'build-makefile', 'build-platformio',
    'flash-idf', 'flash-jlink', 'flash-keil', 'flash-openocd',
    'flash-platformio',
    'debug-gdb-openocd', 'debug-jlink',
    'memory-analysis', 'rtos-debug', 'static-analysis'
)

New-Item -ItemType Directory -Force -Path $Target | Out-Null
Write-Host "target: $Target"

foreach($item in $items) {
    $src = Join-Path $root $item
    $dst = Join-Path $Target $item

    if(-not (Test-Path $src)) {
        Write-Warning "缺少 $item，跳过"
        continue
    }

    if(Test-Path $dst) {
        if(-not $Force) {
            Write-Warning "已存在，跳过：$dst（加 -Force 覆盖）"
            continue
        }
        Remove-Item $dst -Recurse -Force
    }

    Copy-Item $src $dst -Recurse -Force
    Write-Host "  installed $item"
}

Write-Host "完成。可在仓库目录运行：python .\scripts\check_skills.py" -ForegroundColor DarkGray
