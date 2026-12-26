#!/usr/bin/env node
/**
 * Stellaris: Gray (小灰 · 星环冷钢) 一键安装 / 卸载脚本
 * - 零第三方依赖，支持 Windows / macOS / Linux (Node.js >= 18)
 * - 自动安装原生主题插件至 ~/.gemini/config/plugins/stellaris-gray
 * - 若检测到已安装 Obsidian Prism (黑曜棱镜)，自动备份并幂等注入「透明悬浮侧边栏 + 首页壁纸兼容补丁」，重编译缓存并热刷新当前窗口
 */

import { buildOverlay, assertAscii } from './floating-sidebar/build-overlay.mjs';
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
  if (isDryRun && args.has('--print-css')) return;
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
  assertAscii(block);
  return block;
}

function removeExistingOverlayBlock(css) {
  let out = css;
  // Some early builds used underscores in the same START/END markers.
  out = out.replaceAll('[STELLARIS_GRAY_FLOATING_SIDEBAR:', '[STELLARIS-GRAY-FLOATING-SIDEBAR:');
  const sIdx = out.indexOf(BLOCK_START);
  const eIdx = out.indexOf(BLOCK_END);
  if (sIdx !== -1 && eIdx !== -1 && eIdx > sIdx) {
    out = (out.slice(0, sIdx).trimEnd() + '\n' + out.slice(eIdx + BLOCK_END.length).trimStart()).trimEnd();
  }
  const legIdx = out.indexOf(LEGACY_HEADER);
  if (legIdx !== -1) {
    out = out.slice(0, legIdx).trimEnd();
  }
  return out.trimEnd();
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

  // Move only the old standalone menu override into the managed block.
  out = out.replace(/^\.agy-overlay:has\(\s*>\s*\[data-testid="model-selector-panel"\]\s*\)\s*\{\s*animation:\s*none\s*!important;?\s*\}\s*$/gm, '');

  // Restore Prism's original glow rule. The managed overlay now scopes it to the sheet.
  out = out.replace(
    '&[data-ag-cs-home="off"]:not(:has([data-plugin-theme-wallpaper="home"])),&[data-ag-cs-home="off"]>body:not(:has([data-plugin-theme-wallpaper="home"])){--home-glow:color-mix(in srgb,var(--primary,#669DF6) 11%,transparent)!important}',
    '&[data-ag-cs-home="off"],&[data-ag-cs-home="off"]>body{--home-glow:color-mix(in srgb,var(--primary,#669DF6) 11%,transparent)!important}'
  );

  return out.trimEnd();
}

function rebuildAndHotInjectPrism() {
  const cdpPath = path.join(prismDir, 'cdp.js');
  const injectPath = path.join(prismDir, 'inject.js');
  if (!fs.existsSync(cdpPath)) return;

  const syncScript = `
    const fs = require('node:fs');
    const path = require('node:path');
    const { pathToFileURL } = require('node:url');
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const isAlive = (p) => { try { process.kill(p, 0); return true; } catch (e) { return Boolean(e && e.code === 'EPERM'); } };
    (async () => {
      const prismRoot = process.cwd();
      const cdp = require('./cdp');
      const pidFile = cdp.PID_FILE || path.join(prismRoot, '.daemon.pid');
      let oldPid = typeof cdp.readPidFromLockFile === 'function' ? cdp.readPidFromLockFile(pidFile) : null;
      const mainMjs = path.join(prismRoot, 'sidecars', 'daemon', 'main.mjs');
      const pidLockMjs = path.join(prismRoot, 'src', 'daemon', 'pid-lock.mjs');
      let stoppedDaemon = false;
      if (oldPid && isAlive(oldPid) && fs.existsSync(mainMjs) && fs.existsSync(pidLockMjs)) {
        try {
          const mainMod = await import(pathToFileURL(mainMjs).href);
          const pidLockMod = await import(pathToFileURL(pidLockMjs).href);
          const d = new mainMod.PrismDaemon({ rootDir: prismRoot });
          stoppedDaemon = Boolean(d.stopExistingDaemon({
            verifyPid: (p, pf) =>
              pidLockMod.verifyDaemonPidLockToken(pf, p) &&
              (process.platform !== 'win32' || pidLockMod.WINDOWS_DAEMON_IMAGE_RE.test(pidLockMod.queryWindowsProcessImageNameSync(p)))
          }));
          if (stoppedDaemon) {
            const deadline = Date.now() + 1500;
            while (Date.now() < deadline && isAlive(oldPid)) await sleep(40);
          }
        } catch {}
      }
      fs.rmSync(path.join(prismRoot, '.bundle-cache.json'), { force: true });
      fs.rmSync(path.join(prismRoot, '.bundle-cache'), { recursive: true, force: true });
      const cfg = typeof cdp.readConfig === 'function' ? cdp.readConfig() : null;
      const cacheOpts = { cachePath: path.join(prismRoot, '.bundle-cache.json') };
      cdp.buildInjectExpression(cfg, cacheOpts);
      if (typeof cdp.buildPeriodicPickerExpression === 'function') cdp.buildPeriodicPickerExpression(cfg, cacheOpts);
      if (typeof cdp.flushPendingBundleCache === 'function') cdp.flushPendingBundleCache();
      let respawnedPid = null;
      if (stoppedDaemon) {
        for (let i = 0; i < 20; i++) {
          await sleep(200);
          const cand = typeof cdp.readPidFromLockFile === 'function' ? cdp.readPidFromLockFile(pidFile) : null;
          if (cand && cand !== oldPid && isAlive(cand)) { respawnedPid = cand; break; }
        }
      }
      console.log(JSON.stringify({ stoppedDaemon, respawnedPid }));
    })().catch((e) => { console.error(e.message || String(e)); process.exit(1); });
  `;

  const r1 = spawnSync(process.execPath, ['-e', syncScript], { cwd: prismDir, encoding: 'utf8' });
  let respawned = false;
  if (r1.status === 0) {
    try {
      const info = JSON.parse((r1.stdout || '').trim().split(/\r?\n/).pop() || '{}');
      respawned = Boolean(info.respawnedPid);
      log(respawned
        ? `已更新 Obsidian Prism 编译缓存并热重启后台守护进程 (PID ${info.respawnedPid})。`
        : '已更新 Obsidian Prism 样式编译缓存 (.bundle-cache.json)。');
    } catch {
      log('已更新 Obsidian Prism 样式编译缓存。');
    }
  } else {
    log(`缓存重编译提示: ${r1.stderr || r1.stdout}`);
  }

  if (!respawned && fs.existsSync(injectPath)) {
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
  log(isDryRun ? '预演：跳过主题写入。' : '原生主题插件 (stellaris-gray) 安装完成！');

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
    const art = fs.readFileSync(path.join(sourceThemeDir, 'assets', 'chat-gray.webp'));
    const overlayBlock = stripAsciiCommentsAndBuildBlock(buildOverlay(rawOverlay, art));
    const integrate = css => `${applyPrismCompatPatches(removeExistingOverlayBlock(css))}\n${overlayBlock}\n`;
    const nextCss = integrate(origCss);
    if (isDryRun && integrate(nextCss) !== nextCss) {
      throw new Error('重复注入自检失败');
    }

    for (let i = 0; i < nextCss.length; i++) {
      if (nextCss.charCodeAt(i) >= 128) {
        throw new Error(`style.css 纯 ASCII 校验失败 (位置 ${i})`);
      }
    }

    if (isDryRun && args.has('--print-css')) return process.stdout.write(nextCss);
    if (!isDryRun) {
      fs.writeFileSync(prismStylePath, nextCss, 'utf8');
      rebuildAndHotInjectPrism();
    }
    log(isDryRun ? '预演：兼容迁移与全量 ASCII 校验通过，未写入或重编译。' : '透明悬浮侧边栏已集成至 Obsidian Prism 并实时生效！');
  } else {
    log('未检测到 Obsidian Prism。原生主题与双壁纸已可直接启用！');
    log('若希望在无 Obsidian Prism 环境下开启透明悬浮侧边栏，可在以 --remote-debugging-port=0 启动 Antigravity 后运行：');
    log('  node floating-sidebar/inject-standalone.mjs --watch');
  }

  console.log('\n========================================================');
  console.log('启用步骤：');
  console.log('1. 打开 Antigravity -> Settings > Appearance > Preset');
  console.log('   （或打开插件页 customization://stellaris-gray）');
  console.log('2. 选择以下预设之一并点击 Apply：');
  console.log('   普通实体侧栏：Stellaris: Gray (星环冷钢)');
  console.log('   透明悬浮侧栏：Stellaris: Gray (星环冷钢 · 悬浮侧栏)');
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
