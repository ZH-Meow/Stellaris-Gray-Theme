#!/usr/bin/env node
/**
 * 独立零依赖透明悬浮侧边栏注入器 (适用于未安装 Obsidian Prism 的环境)
 * 要求：
 *   1. Node.js >= 22 (使用内置 fetch 与全局 WebSocket)
 *   2. Antigravity 启动参数包含 --remote-debugging-port=0
 * 用法：
 *   node floating-sidebar/inject-standalone.mjs           # 单次注入当前打开窗口
 *   node floating-sidebar/inject-standalone.mjs --watch   # 后台常驻守护，窗口刷新/新建自动挂载
 *   node floating-sidebar/inject-standalone.mjs --remove  # 立即从当前窗口卸载悬浮侧栏样式
 */

import { buildOverlay } from './build-overlay.mjs';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const STYLE_ID = 'stellaris-gray-floating-sidebar-css';
const OVERLAY_PATH = path.join(__dirname, 'overlay.css');
const args = new Set(process.argv.slice(2));
const isWatch = args.has('--watch');
const isRemove = args.has('--remove');

function getActivePortCandidates() {
  const home = os.homedir();
  const list = [];
  if (process.platform === 'win32') {
    const appData = process.env.APPDATA || path.join(home, 'AppData', 'Roaming');
    list.push(path.join(appData, 'Antigravity', 'DevToolsActivePort'));
  } else if (process.platform === 'darwin') {
    list.push(path.join(home, 'Library', 'Application Support', 'Antigravity', 'DevToolsActivePort'));
  } else {
    list.push(path.join(home, '.config', 'Antigravity', 'DevToolsActivePort'));
  }
  return list;
}

function readDevToolsPort() {
  for (const file of getActivePortCandidates()) {
    if (fs.existsSync(file)) {
      const firstLine = fs.readFileSync(file, 'utf8').trim().split(/\r?\n/)[0];
      const port = Number(firstLine);
      if (Number.isInteger(port) && port > 0) return port;
    }
  }
  return null;
}

function evalInPage(wsUrl, expression) {
  return new Promise((resolve, reject) => {
    if (typeof WebSocket !== 'function') {
      reject(new Error('当前 Node.js 版本不支持内置 WebSocket，请升级至 Node.js 22+'));
      return;
    }
    const ws = new WebSocket(wsUrl);
    const timer = setTimeout(() => {
      try { ws.close(); } catch {}
      reject(new Error('CDP 连接超时'));
    }, 5000);

    ws.addEventListener('open', () => {
      ws.send(JSON.stringify({
        id: 1,
        method: 'Runtime.evaluate',
        params: { expression, returnByValue: true },
      }));
    });

    ws.addEventListener('message', (ev) => {
      try {
        const msg = JSON.parse(String(ev.data));
        if (msg.id === 1) {
          clearTimeout(timer);
          ws.close();
          resolve(msg.result?.result?.value);
        }
      } catch (e) {
        clearTimeout(timer);
        ws.close();
        reject(e);
      }
    });

    ws.addEventListener('error', (err) => {
      clearTimeout(timer);
      reject(err?.error || new Error('WebSocket 连接失败'));
    });
  });
}

const asset = path.join(__dirname, '../plugins/stellaris-gray/assets/chat-gray.webp');
let cached;
function overlay() {
  const stamp = [OVERLAY_PATH, asset].map(file => fs.statSync(file).mtimeMs).join(':');
  if (cached?.stamp !== stamp) {
    const css = buildOverlay(fs.readFileSync(OVERLAY_PATH, 'utf8'), fs.readFileSync(asset));
    const hash = createHash('sha256').update(css).digest('hex').slice(0, 16);
    cached = { stamp, hash, mount: buildMountExpr(css, hash) };
  }
  return cached;
}

function buildMountExpr(cssText, hash) {
  return `(() => {
    const id = ${JSON.stringify(STYLE_ID)};
    const css = ${JSON.stringify(cssText)};
    let el = document.getElementById(id);
    if (!el) {
      el = document.createElement('style');
      el.id = id;
      (document.head || document.documentElement).appendChild(el);
    }
    el.textContent = css;
    el.dataset.sgHash = ${JSON.stringify(hash)};
    return { ok: true, status: 'mounted' };
  })()`;
}

function buildRemoveExpr() {
  return `(() => {
    const el = document.getElementById(${JSON.stringify(STYLE_ID)});
    if (el) el.remove();
    return { ok: true, status: 'removed' };
  })()`;
}

async function syncOnce(silent = false) {
  const port = readDevToolsPort();
  if (!port) {
    if (!silent) {
      console.error('[Stellaris-Gray] 未检测到 DevToolsActivePort。请确认 Antigravity 启动参数包含 --remote-debugging-port=0');
    }
    return false;
  }
  const res = await fetch(`http://127.0.0.1:${port}/json/list`);
  const targets = await res.json();
  const pages = targets.filter((t) => t.type === 'page' && t.webSocketDebuggerUrl && !String(t.url || '').startsWith('devtools://'));
  const bundle = isRemove ? null : overlay();
  const probe = `document.getElementById(${JSON.stringify(STYLE_ID)})?.dataset.sgHash`;
  let count = 0;
  for (const page of pages) {
    try {
      const ws = page.webSocketDebuggerUrl;
      if (isRemove) await evalInPage(ws, buildRemoveExpr());
      else if (await evalInPage(ws, probe) !== bundle.hash) await evalInPage(ws, bundle.mount);
      count++;
      if (!silent) console.log(`[✓] 已${isRemove ? '移除' : '挂载'}悬浮侧栏样式: ${page.title || page.url}`);
    } catch (e) {
      if (!silent) console.warn(`[!] 跳过窗口 ${page.title || page.id}: ${e.message}`);
    }
  }
  return count > 0;
}

if (isWatch && !isRemove) {
  console.log('[Stellaris-Gray] 独立悬浮侧栏守护已启动 (每 2.5 秒巡检新窗口，按 Ctrl+C 退出)...');
  await syncOnce(false).catch(() => {});
  setInterval(() => { syncOnce(true).catch(() => {}); }, 2500);
} else {
  const ok = await syncOnce(false);
  process.exit(ok ? 0 : 1);
}
