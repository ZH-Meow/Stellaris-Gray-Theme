#!/usr/bin/env python3
"""Offline layout self-test for the adjacent overlay.css."""

import argparse
import html
import io
import json
import mmap
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import quote

LOCAL = Path(os.environ["LOCALAPPDATA"])
BUNDLE = LOCAL / "Programs/antigravity/resources/bin/language_server.exe"

MEASURE_JS = r"""
(() => {
  const checks = [];
  const check = (name, ok, detail = '') => checks.push({name, ok: !!ok, detail});
  const close = (a, b, tolerance = .5) => Math.abs(a - b) < tolerance;
  const box = el => el.getBoundingClientRect();
  const scene = document.querySelector('#scene');
  const split = document.querySelector('[data-testid="sidebar-split"]');
  const sidebar = split.querySelector(':scope > .flex');
  const sash = split.querySelector(':scope > [data-split-sash="true"]');
  const handle = sash.querySelector('[data-sash-handle="true"][data-testid="sidebar-sash"]');
  const nav = document.querySelector('[role="navigation"]');
  const sheet = document.querySelector('.agy-sheet');
  const auxRoot = document.querySelector('[data-testid="aux-pane-split"]');
  const main = document.querySelector('[data-main-content-body]');
  const conversation = document.querySelector('[data-testid="conversation-view"]');
  const wallpaper = document.querySelector('[data-plugin-theme-wallpaper="chat"]');
  const reading = document.querySelector('[data-testid="chat-content"]');
  const composer = document.querySelector('[data-testid="conversation-composer"]');
  const composerHost = document.querySelector('.agy-floating-composer-host');
  const panel = document.querySelector('[data-side-panel]');
  const expectedWidth = Number(new URLSearchParams(location.search).get('expected'));
  const viewportLabel = `${expectedWidth}px viewport`;

  const title = document.querySelector('[data-main-content-header] .agy-layout-vars');
  const flag = (el, key, on) => on ? el.setAttribute(key, 'true') : el.removeAttribute(key);
  function layout({width = 298, theme = 'target', column = '48rem', docked, maximized, panes, browser, noWall} = {}) {
    sidebar.style.width = width ? `min(max(256px, ${width}px), min(456px, calc(100% - 309px)))` : '0px';
    sidebar.style.visibility = width ? '' : 'hidden';
    sash.style.display = width ? '' : 'none';
    title.style.setProperty('--sidebar-width', `${width}px`);
    flag(sheet, 'data-sidebar-closed', !width);
    flag(sheet, 'data-side-panel-docked', docked);
    flag(sheet, 'data-side-panel-maximized', maximized);
    flag(scene, 'data-split-panes', panes);
    flag(document.body, 'data-has-browser-hole', browser);
    wallpaper.dataset.pluginThemeWallpaper = noWall ? 'home' : 'chat';
    const root = document.documentElement;
    root.classList.toggle('dark', theme !== 'light');
    root.style.setProperty('--background', theme === 'light' ? '#f7f8fb' : '#10131a');
    root.style.setProperty('--primary', theme === 'other-dark' ? '#ee6677' : '#89aee8');
    const surface = theme === 'strong' ? '#0a0c12' : theme === 'light' ? '#e6e9ef' : '#0d1016';
    root.style.setProperty('--sidebar', surface);
    root.style.setProperty('--shell', surface);
    document.querySelector('#react-theme-vars').textContent = `:root { --max-conversation-width: ${column}; }`;
    panel.style.display = docked ? 'block' : 'none';
    document.querySelector('[data-aux-sash]').style.display = docked ? 'block' : 'none';
    // Compare settled layouts, not the first frame of the native 500 ms card transition.
    for (const animation of main.getAnimations()) {
      if (animation instanceof CSSTransition) animation.finish();
    }
    return {
      split: box(split), side: box(sidebar), sash: box(sash), handle: box(handle), sheet: box(sheet),
      fill: box(split.querySelector(':scope > [data-split-fill-edge="left"]')),
      aux: box(auxRoot), main: box(main), view: box(conversation), wall: box(wallpaper),
      reading: box(reading), composer: box(composer), host: box(composerHost), panel: box(panel)
    };
  }

  function checkOverlay(label, b) {
    check(`${label}: split root fills viewport`, close(b.split.left, 0) && close(b.split.width, innerWidth));
    check(`${label}: full-width fill`, close(b.fill.left, b.split.left) && close(b.fill.width, b.split.width));
    check(`${label}: wallpaper covers conversation`, b.wall.height > 0 && close(b.wall.left, b.view.left) && close(b.wall.width, b.view.width));
    check(`${label}: original closed-state wallpaper bounds`, close(b.wall.left, 8) && close(b.wall.right, innerWidth - 8),
      `wall=[${b.wall.left}, ${b.wall.right}], main=[${b.main.left}, ${b.main.right}], margins=${getComputedStyle(main).margin}, viewport=${innerWidth}`);
    check(`${label}: floating composer host uses sheet insets`, getComputedStyle(composerHost).position === 'absolute' &&
      close(b.host.left, b.sheet.left + 8) && close(b.host.right, b.sheet.right - 8) && close(b.host.bottom, b.sheet.bottom - 28));
    check(`${label}: reading and composer centered`, [b.reading, b.composer].every(r => close((r.left + r.right) / 2, innerWidth / 2)));
    check(`${label}: transparent navigation`, getComputedStyle(nav).backgroundColor === 'rgba(0, 0, 0, 0)');
    if (b.side.width) {
      check(`${label}: sidebar clears content`, Math.min(b.reading.left, b.composer.left) > b.handle.right);
      const action = box(title.firstElementChild);
      check(`${label}: title action accessible`, action.left >= b.handle.right &&
        document.elementFromPoint(action.left + 1, action.top + action.height / 2) === title.firstElementChild,
        `button=${action.left}, handle ends at ${b.handle.right}`);
      check(`${label}: no opaque seam`, getComputedStyle(sash).backgroundColor === 'rgba(0, 0, 0, 0)');
      check(`${label}: clear group header`, getComputedStyle(nav.querySelector('.sticky')).backgroundColor === 'rgba(0, 0, 0, 0)');
      check(`${label}: visible selected row`, getComputedStyle(nav.querySelector('[data-selected]')).backgroundColor !== 'rgba(0, 0, 0, 0)');
      const button = nav.querySelector('button');
      button.focus();
      check(`${label}: navigation button can receive focus`, document.activeElement === button);
      const n = box(nav), h = b.handle;
      const navHit = document.elementFromPoint(n.left + Math.min(24, n.width / 2), n.top + 40);
      const handleHit = document.elementFromPoint(h.left + h.width / 2, h.top + h.height / 2);
      check(`${label}: navigation hit test`, !!navHit && navHit.closest('[role="navigation"]') === nav);
      check(`${label}: sash handle hit test`, !!handleHit && handleHit.closest('[data-sash-handle="true"]') === handle && handleHit.closest('[data-split-sash="true"]') === sash);
    }
  }

  function checkStable(label, before, after) {
    for (const key of ['wall', 'reading', 'composer']) {
      check(`${label}: ${key} left/width drift <0.5px`, close(before[key].left, after[key].left) && close(before[key].width, after[key].width),
        `left Δ=${(after[key].left - before[key].left).toFixed(3)}px, width Δ=${(after[key].width - before[key].width).toFixed(3)}px`);
    }
  }

  function checkFallback(label, options) {
    const b = layout(options);
    check(`${label}: normal split`, close(b.side.width, 298) && b.fill.left >= b.side.right && close(b.fill.right, innerWidth));
    check(`${label}: original navigation`, getComputedStyle(nav).backgroundColor !== 'rgba(0, 0, 0, 0)');
    if (options.column === '100%') check(`${label}: full-width reading`, close(b.reading.width, b.view.width));
    if (options.docked) {
      check(`${label}: true docked-panel attribute`, sheet.getAttribute('data-side-panel-docked') === 'true');
      check(`${label}: right panel occupies dock`, close(b.panel.right, b.aux.right) && b.panel.width >= 319);
    }
  }

  try {
    check(`${viewportLabel}: actual innerWidth`, innerWidth === expectedWidth, `innerWidth=${innerWidth}`);
    if (expectedWidth >= 1706) {
      const baseline = layout();
      checkOverlay(`${viewportLabel} baseline`, baseline);
      check(`${viewportLabel}: default sidebar is 298px`, close(baseline.side.width, 298));
      check(`${viewportLabel}: 48rem reading and composer`, close(baseline.reading.width, 768) && close(baseline.composer.width, 768));
      const closed = layout({width: 0});
      checkOverlay(`${viewportLabel} closed`, closed);
      check(`${viewportLabel}: former sidebar and handle return to chat`, [100, 298].every(x => conversation.contains(document.elementFromPoint(x, 240))));
      checkStable(`${viewportLabel} closed`, baseline, closed);
      const dragged = layout({width: 456});
      check(`${viewportLabel}: resized sidebar is 456px`, close(dragged.side.width, 456));
      checkOverlay(`${viewportLabel} resized`, dragged);
      checkStable(`${viewportLabel} resized`, baseline, dragged);
      if (expectedWidth === 1706) {
        checkOverlay('strong contrast, 40rem', layout({theme: 'strong', column: '40rem'}));
        for (const options of [{theme: 'light'}, {theme: 'other-dark'}, {docked: true}, {maximized: true},
            {column: '100%'}, {column: '60rem'}, {panes: true}, {browser: true}, {noWall: true}]) {
          checkFallback(`${viewportLabel} ${JSON.stringify(options)}`, options);
        }
      } else {
        checkOverlay('2000px 60rem', layout({column: '60rem', width: 456}));
        // The split, rather than the outer window, determines how much space is available.
        for (const [column, threshold] of [['40rem', 1568], ['48rem', 1696], ['60rem', 1888]]) {
          for (const w of [threshold - 1, threshold]) {
            scene.style.width = `${w}px`;
            const b = layout({column, width: 456});
            const floats = close(b.fill.width, w) && close(b.fill.left, 0) && b.reading.left > b.handle.right;
            check(`${column} at ${w}px`, close(b.split.width, w) && (w === threshold ? floats : b.fill.left >= b.side.right));
          }
        }
        scene.style.width = '';
      }
    } else {
      checkFallback(`${viewportLabel} narrow`, {});
    }
  } catch (error) {
    checks.push({name: `${viewportLabel}: measurement completed`, ok: false, detail: String(error)});
  }

  layout();
  const result = document.querySelector('#selftest-results');
  result.textContent = JSON.stringify(checks, null, 2);
  result.dataset.status = checks.every(item => item.ok) ? 'pass' : 'fail';
})();
"""


def find_chrome():
    candidates = [os.environ.get("CHROME_PATH"), shutil.which("chrome.exe"), shutil.which("chrome")]
    for root in (os.environ.get("PROGRAMW6432"), os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), str(LOCAL)):
        if root:
            candidates.append(str(Path(root) / "Google/Chrome/Application/chrome.exe"))
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate).resolve()
    raise FileNotFoundError("Chrome not found; set CHROME_PATH to chrome.exe")


def extract_tailwind():
    if not BUNDLE.is_file():
        raise FileNotFoundError(f"Antigravity bundle not found: {BUNDLE}")
    with BUNDLE.open("rb") as source, mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
        end = data.rfind(b"PK\x05\x06")
        if end < 0:
            raise RuntimeError("Embedded ZIP end record not found in language_server.exe")
        size, offset = struct.unpack_from("<II", data, end + 12)
        archive = bytes(data[end - size - offset:end + 22])
    with zipfile.ZipFile(io.BytesIO(archive)) as bundle:
        return bundle.read("compiled_tailwind.css")


def chrome_command(chrome, profile, page, width, frame, shot=None):
    command = [
        str(chrome), "--headless=new", "--disable-background-networking", "--disable-component-update",
        "--disable-sync", "--disable-extensions", "--no-first-run", "--no-default-browser-check",
        "--force-device-scale-factor=1", f"--window-size={width + frame},1000", f"--user-data-dir={profile}",
        "--virtual-time-budget=1500", "--dump-dom",
    ]
    if shot:
        command.append(f"--screenshot={shot}")
    command.append(f"{page.as_uri()}?expected={width}")
    return command


def main():
    parser = argparse.ArgumentParser(description="Run an offline overlay.css layout self-test")
    parser.add_argument("--shot", type=Path, help="optional screenshot path; must not already exist")
    args = parser.parse_args()
    overlay = Path(__file__).resolve().with_name("overlay.css")
    if not overlay.is_file():
        raise FileNotFoundError(f"Write the adjacent stylesheet first: {overlay}")
    chrome = find_chrome()
    if args.shot and (args.shot.exists() or not args.shot.parent.is_dir()):
        raise FileExistsError(f"Screenshot must be a new file in an existing folder: {args.shot}")

    run_dir = Path(tempfile.mkdtemp(prefix="stellaris-gray-selftest-"))
    resources = run_dir / "resources"
    resources.mkdir()
    (resources / "compiled_tailwind.css").write_bytes(extract_tailwind())
    shutil.copyfile(overlay, resources / "overlay.css")

    svg = '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="800"><defs><linearGradient id="g" x2="1" y2="1"><stop stop-color="#182437"/><stop offset="1" stop-color="#34435b"/></linearGradient></defs><rect width="1200" height="800" fill="url(#g)"/><g fill="#dce8ff" opacity=".72"><circle cx="95" cy="110" r="2"/><circle cx="380" cy="240" r="2"/><circle cx="710" cy="95" r="2"/><circle cx="1030" cy="330" r="2"/><circle cx="550" cy="610" r="2"/><circle cx="940" cy="690" r="2"/></g></svg>'
    wallpaper = "data:image/svg+xml;charset=utf-8," + quote(svg, safe="")
    fixture_css = r"""
html,body{width:100%;height:100%;margin:0;overflow:hidden}*{box-sizing:border-box}
body{background:var(--background);color:var(--foreground);font-family:Arial,sans-serif}
#scene{width:100%;height:900px;margin:0;overflow:hidden;container-type:inline-size}
.agy-shell,.agy-inset-shell,[data-testid=sidebar-split],[data-split-sized]{width:100%;height:100%}
[role=navigation]{overflow:auto;background:var(--sidebar);color:var(--foreground);padding:16px}
[data-split-sash=true]{position:relative;z-index:30;flex:0 0 1px;width:1px;background:var(--shell)}
[data-sash-handle=true]{position:absolute;z-index:31;left:calc(50% - 6px);top:0;width:12px;height:100%;cursor:col-resize}
.agy-sheet{position:relative;display:flex;flex:1;min-width:0;min-height:0;overflow:hidden;background:var(--background)}
[data-testid=aux-pane-split]{position:relative;display:flex;flex:1;min-width:0;min-height:0}
[data-main-content-body]{position:relative;display:flex;flex:1;flex-direction:column;gap:12px;min-width:0;min-height:0}
[data-testid=conversation-view]{position:relative;isolation:isolate;display:flex;flex:1;flex-direction:column;min-width:0;min-height:0;overflow-y:auto}
[data-plugin-theme-wallpaper=chat]{position:absolute;inset:0;z-index:-10;overflow:hidden;contain:strict;pointer-events:none}
[data-wallpaper-inner],[data-testid=plugin-theme-chat-wallpaper]{position:absolute;inset:0;width:100%;height:100%}
[data-testid=plugin-theme-chat-wallpaper]{object-fit:cover;opacity:.24}
[data-testid=chat-content]{width:100%;max-width:var(--max-conversation-width);margin:32px auto;color:var(--foreground)}
.agy-floating-composer-host{z-index:1;display:flex;align-items:center;justify-content:center;padding:0 16px 20px}
[data-testid=conversation-composer]{width:100%;max-width:var(--max-conversation-width);padding:18px 20px;border:1px solid #475267;border-radius:12px;background:var(--card);color:var(--foreground)}
[data-side-panel]{display:none;flex:0 0 320px;width:320px;padding:20px;background:var(--card);border-left:1px solid #475267}
#selftest-results{display:none}
"""
    page = run_dir / "page.html"
    measure = run_dir / "measure.js"
    measure.write_text(MEASURE_JS, encoding="utf-8")
    page.write_text(f'''<!doctype html>
<html lang="en" class="dark" style="--background:#10131a;--primary:#89aee8;--shell:#0d1016;--shell-canvas:var(--shell);--sidebar:#0d1016;--card:#181c26;--foreground:#e9edf5;font-size:16px">
<head><meta charset="utf-8"><style id="react-theme-vars">:root {{ --background:#10131a;--shell:#0d1016;--sidebar:#0d1016;--card:#181c26;--foreground:#e9edf5;--max-conversation-width:48rem; }}</style>
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src file: 'unsafe-inline'; script-src file:; img-src data:; font-src 'none'; connect-src 'none'; object-src 'none'; media-src 'none'; frame-src 'none'; form-action 'none'; base-uri 'none'">
<link rel="stylesheet" href="{(resources / 'compiled_tailwind.css').as_uri()}"><style>{fixture_css}</style><link rel="stylesheet" href="{(resources / 'overlay.css').as_uri()}">
</head><body data-agy-theme>
<div id="scene"><div class="agy-shell"><div class="agy-inset-shell">
<div data-testid="sidebar-split" data-split-root="true" style="position:relative;display:flex;height:100%;width:100%;overflow:hidden">
<div class="flex" style="position:relative;flex-shrink:0;overflow:hidden;width:min(max(256px, 298px), min(456px, calc(100% - 309px)))">
<div data-split-sized><div class="contents" style="--color-sidebar:var(--shell-canvas);--sidebar:var(--shell-canvas)"><div role="navigation" class="bg-sidebar w-full h-full"><strong class="sticky bg-sidebar">Workspace</strong><p class="agy-sidebar-row" data-selected="true" aria-current="page">Selected conversation</p><button type="button">Stub navigation item</button></div></div></div></div>
<div data-split-sash="true"><div data-sash-handle="true" data-testid="sidebar-sash"></div></div>
<div data-split-fill-edge="left" style="position:relative;flex-grow:1;flex-basis:0;min-width:308px;display:flex"><div class="agy-sheet" data-sheet-inset="true">
<div data-testid="aux-pane-split" data-split-root="true"><div data-split-fill-edge="right" class="flex flex-1 flex-col min-w-0">
<div data-main-content-header><div class="agy-layout-vars flex items-center pl-2" style="height:40px;padding-left:max(8px, calc(var(--static-cluster-width, 150px) - var(--sidebar-width) - var(--card-gap-left, 0px)))"><button>Conversation</button></div></div>
<div data-main-content-body>
<div data-testid="conversation-view" class="relative isolate overflow-y-auto">
<div data-plugin-theme-wallpaper="chat" class="absolute inset-0 -z-10 overflow-hidden" style="contain:strict"><div class="absolute inset-0" data-wallpaper-inner><img data-testid="plugin-theme-chat-wallpaper" alt="Local gradient and stars wallpaper placeholder" src="{wallpaper}"></div></div>
<div data-testid="chat-content"><h1>Local styling fixture</h1><p>Representative conversation text. No account data or screenshots are loaded.</p></div></div>
</div></div><div data-aux-sash style="display:none;flex:0 0 1px;width:1px;background:var(--shell)"></div><aside data-side-panel>Right auxiliary panel stub</aside></div>
<div class="agy-floating-composer-host absolute"><div data-testid="conversation-composer" role="textbox" aria-label="Fake conversation composer">Message composer placeholder</div></div>
</div></div></div>
</div></div></div><pre id="selftest-results" data-status="pending"></pre><script src="{measure.as_uri()}"></script></body></html>''', encoding="utf-8")

    all_checks = []
    shot = args.shot.resolve() if args.shot else run_dir / "screenshot.png"
    # Chrome on Windows includes the non-client frame in --window-size.
    frame = 0
    for width in (2000, 1706, 1000):
        with tempfile.TemporaryDirectory(dir=run_dir, prefix='profile-') as profile:
            for attempt in range(2):
                command = chrome_command(chrome, profile, page, width, frame, shot if width == 1706 else None)
                result = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120)
                match = re.search(r'<pre id="selftest-results" data-status="(pass|fail)">(.*?)</pre>', result.stdout, re.S)
                if result.returncode or not match:
                    raise RuntimeError(f'Chrome failed at {width}px: {result.stderr[-1000:]}')
                checks = json.loads(html.unescape(match.group(2)))
                if not checks:
                    raise RuntimeError('The fixture did not run any checks')
                if width != 2000 or attempt or checks[0]['ok']:
                    break
                measured = re.fullmatch(r'innerWidth=(\d+)', checks[0]['detail'])
                if not measured or not 0 < width - int(measured[1]) < 100:
                    break
                frame = width - int(measured[1])
        all_checks.extend(checks)

    for item in all_checks:
        print(f"{'PASS' if item['ok'] else 'FAIL'}: {item['name']}" + (f" ({item['detail']})" if not item['ok'] and item['detail'] else ""))
    print(f"Checks: {sum(item['ok'] for item in all_checks)}/{len(all_checks)} passed")
    if not shot.is_file() or not shot.stat().st_size:
        print("Screenshot capture failed.", file=sys.stderr)
        return 1
    print(f"Screenshot: {shot}")
    print(f"Temporary run folder: {run_dir}")
    return 0 if all(item["ok"] for item in all_checks) else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"Self-test setup failed: {error}", file=sys.stderr)
        raise SystemExit(1)
