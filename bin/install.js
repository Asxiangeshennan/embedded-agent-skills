#!/usr/bin/env node
/**
 * 安装 embedded-agent-skills 到 ~/.agents/skills。
 *
 * 零依赖，Node 16.7+（依赖 fs.cpSync）。
 *
 * 用法：
 *   npx github:Asxiangeshennan/embedded-agent-skills
 *   npm i -g github:Asxiangeshennan/embedded-agent-skills
 *   embedded-agent-skills --target /path/to/skills --force
 */
'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');

const ITEMS = [
  'shared',
  'build-cmake',
  'build-iar',
  'build-idf',
  'build-keil',
  'build-makefile',
  'build-platformio',
  'flash-idf',
  'flash-jlink',
  'flash-keil',
  'flash-openocd',
  'flash-platformio',
  'debug-gdb-openocd',
  'debug-jlink',
  'memory-analysis',
  'rtos-debug',
  'static-analysis',
];

function usage() {
  console.log(`embedded-agent-skills v${require('../package.json').version}

把 skill 安装到 ~/.agents/skills（或指定目录）。

用法：
  embedded-agent-skills [options]
  npx github:Asxiangeshennan/embedded-agent-skills

选项：
  --target <dir>   安装目录，默认 ~/.agents/skills
  --force, -f      覆盖已存在的目录
  --dry-run        只打印将要执行的操作
  --list           列出会安装的条目
  --help, -h       显示帮助

注意：--force 会删除目标目录下同名的 skill，请先备份。
`);
}

function parseArgs(argv) {
  const opts = {
    target: '',
    force: false,
    dryRun: false,
    list: false,
    help: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--help' || arg === '-h') {
      opts.help = true;
    } else if (arg === '--force' || arg === '-f') {
      opts.force = true;
    } else if (arg === '--dry-run') {
      opts.dryRun = true;
    } else if (arg === '--list') {
      opts.list = true;
    } else if (arg === '--target') {
      i += 1;
      if (i >= argv.length) throw new Error('--target 需要一个目录参数');
      opts.target = argv[i];
    } else if (arg.startsWith('--target=')) {
      opts.target = arg.slice('--target='.length);
    } else {
      throw new Error(`未知参数：${arg}`);
    }
  }

  return opts;
}

function main() {
  let opts;
  try {
    opts = parseArgs(process.argv.slice(2));
  } catch (error) {
    console.error(`错误：${error.message}`);
    usage();
    return 2;
  }

  if (opts.help) {
    usage();
    return 0;
  }

  if (opts.list) {
    for (const item of ITEMS) console.log(item);
    return 0;
  }

  const root = path.resolve(__dirname, '..');
  const target = path.resolve(
    opts.target ? opts.target.replace(/^~(?=$|[\\/])/, os.homedir()) : path.join(os.homedir(), '.agents', 'skills')
  );

  console.log(`source: ${root}`);
  console.log(`target: ${target}`);

  if (!opts.dryRun) fs.mkdirSync(target, { recursive: true });

  let installed = 0;
  let skipped = 0;

  for (const item of ITEMS) {
    const src = path.join(root, item);
    const dst = path.join(target, item);

    if (!fs.existsSync(src)) {
      console.warn(`  缺少 ${item}，跳过`);
      continue;
    }

    if (fs.existsSync(dst)) {
      if (!opts.force) {
        console.warn(`  已存在，跳过：${dst}（加 --force 覆盖）`);
        skipped += 1;
        continue;
      }
      if (!opts.dryRun) fs.rmSync(dst, { recursive: true, force: true });
    }

    if (!opts.dryRun) fs.cpSync(src, dst, { recursive: true });
    console.log(`  ${opts.dryRun ? 'would install' : 'installed'} ${item}`);
    installed += 1;
  }

  const prefix = opts.dryRun ? 'would install' : 'installed';
  console.log(`完成：${prefix} ${installed} 个，跳过 ${skipped} 个`);
  const checkScript = path.join(root, 'scripts', 'check_skills.py');
  if (fs.existsSync(checkScript)) {
    console.log(`提示：可在包目录运行 python ${path.relative(process.cwd(), checkScript) || checkScript} 做冒烟测试`);
  }
  return 0;
}

process.exitCode = main();
