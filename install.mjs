#!/usr/bin/env node
/**
 * Stellaris: Gray (小灰 · 星环冷钢) 一键安装 / 卸载脚本
 * - 零第三方依赖，支持 Windows / macOS / Linux (Node.js >= 18)
 * - 自动安装原生主题插件至 ~/.gemini/config/plugins/stellaris-gray
 * - 若检测到已安装 Obsidian Prism (黑曜棱镜)，自动备份并幂等注入「透明悬浮侧边栏 + 首页壁纸兼容补丁」，重编译缓存并热刷新当前窗口
 */

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const args = new Set(process.argv.slice(2));
const isUninstall = args.has('--uninstall') || args.has('-u');
const isThemeOnly = args.has('--theme-only');
const isDryRun = args.has('--dry-run');

const homeDir = os.homedir();
const pluginsRoot = path.join(homeDir, '.gemini', 'config', 'plugins');
const targetThemeDir = path.join(pluginsRoot, 'stellaris-gray');
const sourceThemeDir = path.join(__dirname, 'plugins', 'stellaris-gray');
const overlayCssPath = path.join(__dirname, 'floating-sidebar', 'overlay.css');

const prismDir = path.join(pluginsRoot, 'obsidian-prism');
const prismStylePath = path.join(prismDir, 'style.css');
const prismBackupPath = path.join(prismDir, '.style.css.stellaris-gray.bak');

const BLOCK_START = '/* === [STELLARIS-GRAY-FLOATING-SIDEBAR:START] === */';
const BLOCK_END = '/* === [STELLARIS-GRAY-FLOATING-SIDEBAR:END] === */';
const LEGACY_HEADER = '/* === Stellaris Gray Floating Sidebar Overlay (Antigravity 2.43.1) === */';

function log(msg) {
  console.log(`[Stellaris-Gray] ${msg}`);
}

function copyDirRecursive(src, dest) {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, entry.name);
    const d = path.join(dest, entry.name);
    if (entry.isDirectory()) copyDirRecursive(s, d);
    else fs.copyFileSync(s, d);
  }
}

function stripAsciiCommentsAndBuildBlock(rawOverlayCss) {
  const body = rawOverlayCss
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .trim();
  const block = `${BLOCK_START}\n${body}\n${BLOCK_END}`;
  for (let i = 0; i < block.length; i++) {
    if (block.charCodeAt(i) >= 128) {
      throw new Error(`Non-ASCII character detected in CSS block at index ${i}`);
    }
  }
  return block;
}

function removeExistingOverlayBlock(css) {
  let out = css;
  const sIdx = out.indexOf(BLOCK_START);
  const eIdx = out.indexOf(BLOCK_END);
  if (sIdx !== -1 && eIdx !== -1 && eIdx > sIdx) {
    out = (out.slice(0, sIdx).trimEnd() + '\n' + out.slice(eIdx + BLOCK_END.length).trimStart()).trimEnd();
  }
  const legIdx = out.indexOf(LEGACY_HEADER);
  if (legIdx !== -1) {
    out = out.slice(0, legIdx).trimEnd();
  }
  return out;
}

function applyPrismCompatPatches(css) {
  let out = css;

  // 1. Prevent Home wallpaper wrapper (<div data-plugin-theme-wallpaper="home">) from collapsing to 0px width in flex .agy-home
  out = out.replace(
    '& .agy-home>:not(.ag-cs-ripple-host):not([data-testid*="home-wallpaper"]):not([class*="home-wallpaper"])',
    '& .agy-home>:not(.ag-cs-ripple-host):not([data-plugin-theme-wallpaper]):not([data-testid*="home-wallpaper"]):not([class*="home-wallpaper"])'
  );
  out = out.replaceAll(
    '&>div:not(.ag-cs-ripple-host)>div:first-child',
    '&>div:not(.ag-cs-ripple-host):not([data-plugin-theme-wallpaper])>div:first-child'
  );
  out = out.replace(
    '.agy-home>div:not(.ag-cs-ripple-host)>div:first-child{padding-bottom:72px !important;}',
    '.agy-home>div:not(.ag-cs-ripple-host):not([data-plugin-theme-wallpaper])>div:first-child{padding-bottom:72px !important;}'
  );

  // 2. Prevent forced top-center --home-glow blue fog from hazing Home wallpaper titles
  out = out.replace(
    '&[data-ag-cs-home="off"],&[data-ag-cs-home="off"]>body{--home-glow:color-mix(in srgb,var(--primary,#669DF6) 11%,transparent)!important}',
    '&[data-ag-cs-home="off"]:not(:has([data-plugin-theme-wallpaper="home"])),&[data-ag-cs-home="off"]>body:not(:has([data-plugin-theme-wallpaper="home"])){--home-glow:color-mix(in srgb,var(--primary,#669DF6) 11%,transparent)!important}'
  );

  return out;
}

function rebuildAndHotInjectPrism() {
  const cdpPath = path.join(prismDir, 'cdp.js');
  const injectPath = path.join(prismDir, 'inject.js');
  if (fs.existsSync(cdpPath)) {
    const rebuildCode =
      "const p=require('path'),c=require('./cdp');" +
      "c.buildInjectExpression(null,{cachePath:p.join(process.cwd(),'.bundle-cache')});";
    const r1 = spawnSync(process.execPath, ['-e', rebuildCode], { cwd: prismDir, encoding: 'utf8' });
    if (r1.status === 0) log('已更新 Obsidian Prism 样式编译缓存 (.bundle-cache/ch1.json)。');
    else log(`缓存重编译提示: ${r1.stderr || r1.stdout}`);
  }
  if (fs.existsSync(injectPath)) {
    const r2 = spawnSync(process.execPath, ['inject.js'], { cwd: prismDir, encoding: 'utf8' });
    if (r2.status === 0 && r2.stdout) {
      log(`热注入结果: ${r2.stdout.trim().split(/\r?\n/).pop()}`);
    }
  }
}

function runInstall() {
  if (!fs.existsSync(sourceThemeDir)) {
    throw new Error(`未找到主题目录: ${sourceThemeDir}`);
  }

  log(`目标主题目录: ${targetThemeDir}`);
  if (!isDryRun) {
    copyDirRecursive(sourceThemeDir, targetThemeDir);
  }
  log('原生主题插件 (stellaris-gray) 安装完成！');

  if (isThemeOnly) {
    log('已指定 --theme-only，跳过透明悬浮侧边栏 CSS 注入。');
    return;
  }

  if (fs.existsSync(prismStylePath)) {
    log(`检测到 Obsidian Prism (${prismDir})，正在集成透明悬浮侧边栏与首页壁纸兼容补丁...`);
    const origCss = fs.readFileSync(prismStylePath, 'utf8');
    if (!fs.existsSync(prismBackupPath) && !isDryRun) {
      fs.writeFileSync(prismBackupPath, origCss, 'utf8');
      log(`已备份原始 style.css 至 ${prismBackupPath}`);
    }
    const rawOverlay = fs.readFileSync(overlayCssPath, 'utf8');
    const overlayBlock = stripAsciiCommentsAndBuildBlock(rawOverlay);
    let nextCss = removeExistingOverlayBlock(origCss);
    nextCss = applyPrismCompatPatches(nextCss);
    nextCss = `${nextCss}\n${overlayBlock}\n`;

    for (let i = 0; i < nextCss.length; i++) {
      if (nextCss.charCodeAt(i) >= 128) {
        throw new Error(`style.css 纯 ASCII 校验失败 (位置 ${i})`);
      }
    }

    if (!isDryRun) {
      fs.writeFileSync(prismStylePath, nextCss, 'utf8');
      rebuildAndHotInjectPrism();
    }
    log('透明悬浮侧边栏已集成至 Obsidian Prism 并实时生效！');
  } else {
    log('未检测到 Obsidian Prism。原生主题与双壁纸已可直接启用！');
    log('若希望在无 Obsidian Prism 环境下开启透明悬浮侧边栏，可在以 --remote-debugging-port=0 启动 Antigravity 后运行：');
    log('  node floating-sidebar/inject-standalone.mjs --watch');
  }

  console.log('\n========================================================');
  console.log('启用步骤：');
  console.log('1. 打开 Antigravity -> Settings > Appearance > Preset');
  console.log('   （或打开插件页 customization://stellaris-gray）');
  console.log('2. 选择 "Stellaris: Gray (星环冷钢)" 并点击 Apply 即可！');
  console.log('========================================================\n');
}

function runUninstall() {
  if (fs.existsSync(prismStylePath)) {
    log('正在从 Obsidian Prism 移除 Stellaris-Gray 悬浮侧边栏样式...');
    const curCss = fs.readFileSync(prismStylePath, 'utf8');
    const cleaned = removeExistingOverlayBlock(curCss) + '\n';
    if (!isDryRun) {
      fs.writeFileSync(prismStylePath, cleaned, 'utf8');
      rebuildAndHotInjectPrism();
    }
    log('已从 Obsidian Prism 移除悬浮侧边栏样式并热刷新窗口。');
  }

  if (fs.existsSync(targetThemeDir)) {
    if (!isDryRun) {
      fs.rmSync(targetThemeDir, { recursive: true, force: true });
    }
    log(`已移除主题插件目录: ${targetThemeDir}`);
  } else {
    log('主题插件目录不存在，无需删除。');
  }

  log('卸载完成！（如当前正使用该主题，请在 Settings > Appearance > Preset 切回 Default）');
}

try {
  if (isUninstall) runUninstall();
  else runInstall();
} catch (err) {
  console.error(`[Stellaris-Gray] 执行出错: ${err.message}`);
  process.exit(1);
}
