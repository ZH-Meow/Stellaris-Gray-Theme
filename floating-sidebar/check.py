#!/usr/bin/env python3
"""Offline layout self-test for the adjacent overlay.css."""

import argparse
import html
import io
import json
import mmap
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Thread

LOCAL = Path(os.environ["LOCALAPPDATA"])
BUNDLE = LOCAL / "Programs/antigravity/resources/bin/language_server.exe"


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


FIXTURE = r'''
<style>
@property --sidebar-width { syntax:'<length>'; inherits:false; initial-value:0px }
.agy-layout-vars,.agy-portaled-layout-vars { --sidebar-width:var(--size) }
html,body { margin:0;overflow:hidden;background:var(--background);color:white;--home-glow:blue }
* { box-sizing:border-box }
#split { position:relative;display:flex;height:900px;overflow:hidden }
html[data-ag-cs-style][data-ag-cs-sidebar=on] [data-testid=sidebar-split]>div:first-child,
.bg-sidebar,[data-split-sash] { background:var(--sidebar)!important }
#side { position:relative;flex:none;width:var(--size);overflow:hidden }
#sash { position:relative;flex:none;width:1px;z-index:30 }
#handle { position:absolute;left:-3.5px;width:8px;height:100% }
[data-split-fill-edge=left] { position:relative;display:flex;flex:1 1 0%;min-width:308px;overflow:hidden }
#sheet { position:relative;display:flex;overflow:hidden }
#main { --card-gap:var(--gap);flex:1;min-height:0;display:flex }
#view { position:relative;isolation:isolate;display:flex;flex-direction:column;align-items:center;width:100%;--conversation-nav-reserve:0px }
#wall { position:absolute;inset:0;z-index:-1;overflow:hidden;background:linear-gradient(130deg,#182437,#34435b) }
#reading,#inputWrap { max-width:max(30vw,var(--max-conversation-width));margin:auto }
:where(#viewport,#composer,#column) { padding:0 1rem;transition:padding-left 500ms,padding-right 500ms }
#viewport { container-type:size;height:100% }
#ag-prism-periodic-picker-root[data-stage-mode=drawer] { position:relative;flex:none;width:100%;height:0;background:#234;overflow:hidden;transition:height 300ms }
.agy-overlay { animation:lens .2s }
@keyframes lens { from { transform:scale(.96) } }
@container style(--background: #10131a) { #scene { --probe:yes } }
</style>
<body data-agy-theme><div id="scene"><div class="agy-shell"><div class="agy-inset-shell">
<div id="split" data-testid="sidebar-split" data-split-root="true">
<div id="side" class="flex"><div role="navigation" class="bg-sidebar w-full h-full"><strong class="sticky bg-sidebar">Workspace</strong><br><button class="bg-sidebar" data-selected="true">Selected</button></div></div>
<div id="sash" data-split-sash="true"><div id="handle" data-sash-handle="true" data-testid="sidebar-sash"></div></div>
<div id="fill" data-split-fill-edge="left"><div id="sheet" class="agy-sheet flex-1" data-sheet-inset="true">
<div data-testid="aux-pane-split" data-split-root="true" class="flex flex-1 min-w-0">
<div data-split-fill-edge="right" class="flex flex-col flex-1 min-w-0">
<div data-main-content-header><div class="agy-layout-vars pl-2" style="--static-cluster-width:150px;height:40px"><button>Conversation</button></div></div>
<div id="main" data-main-content-body></div></div><aside hidden style="width:320px">Panel</aside></div>
</div></div></div></div></div></div>
<template id="chat"><div id="view" data-testid="conversation-view" data-media-drop-scope>
<div id="wall" data-plugin-theme-wallpaper="chat"><div class="absolute inset-0"></div>
<div id="column" class="absolute inset-0 flex justify-center"><div style="width:calc(100% + 6rem);max-width:calc(max(30vw,var(--max-conversation-width)) + 6rem);margin:0 -3rem" class="shrink-0"><img data-testid="plugin-theme-chat-column-wallpaper"></div></div></div>
<div class="pointer-events-none absolute inset-y-0 left-0 z-10 w-7"><nav class="absolute inset-y-0 left-0 w-7" data-testid="conversation-navigator"></nav></div>
<div id="scroll" class="relative self-stretch flex-grow basis-0 min-h-0"><div data-autoscroll-overlay-host class="h-full"><div id="viewport" data-testid="autoscroll-viewport"><div id="reading" class="mx-auto w-full">Conversation text</div></div></div></div>
<div id="composer" class="relative w-full px-4 pb-4 flex-shrink-0 flex flex-col items-center"><div id="inputWrap" class="w-full"><div data-testid="agent-input-box"><button data-testid="model-selector-trigger">Model</button></div></div></div>
</div></template>
<template id="home"><div id="view" class="agy-home"><div id="wall" data-plugin-theme-wallpaper="home"></div>
<div class="w-full" data-media-drop-scope><div class="w-full px-4"><h1 id="reading" class="w-full">Home</h1><div id="inputWrap" class="w-full"><div data-testid="agent-input-box">New conversation</div></div></div></div></div></template>
<script>
async function run() {
  const $ = selector => document.querySelector(selector);
  const root = document.documentElement, scene = $('#scene'), split = $('#split'), fill = $('#fill');
  const sheet = $('#sheet'), side = $('#side'), sash = $('#sash'), handle = $('#handle');
  const style = el => getComputedStyle(el), rect = el => el.getBoundingClientRect();
  const clear = el => style(el).backgroundColor === 'rgba(0, 0, 0, 0)';
  const near = (x,y) => Math.abs(x-y) < .5;
  const frame = () => new Promise(requestAnimationFrame);
  let count = 0, label = '', view, wall, reading, input;
  function check(ok, what) {
    if (!ok) throw Error(`${label}: ${what} (check ${count+1})`);
    count++;
  }
  function mount(id) {
    $('#main').replaceChildren($('#'+id).content.cloneNode(true));
    view = $('#view'); wall = $('#wall'); reading = $('#reading'); input = $('[data-testid=agent-input-box]');
  }
  function theme(sidebar='#0d1017', bg='#10131a', primary='#89aee8', space='') {
    root.setAttribute('style',`--background:${space}${bg};--primary:${space}${primary};--sidebar:${space}${sidebar}`);
  }
  function resize(w,s,c=48,g=0,f=16) {
    // Match the actual viewport for vw units; also test a smaller split below.
    frameElement.width = Math.ceil(w);
    scene.style.width = w+'px';
    scene.style.setProperty('--size',s+'px'); sash.style.display = s ? '' : 'none';
    sheet.toggleAttribute('data-sidebar-closed',!s);
    root.style.fontSize = f+'px'; scene.style.setProperty('--gap',g+'px');
    scene.style.setProperty('--max-conversation-width',c ? c+'rem' : '100%');
    label = `${view.className || 'Chat'} W${w} S${s} C${c} G${g} F${f}`;
  }
  function verify(active,w=1280,s=256,c=48,g=0,f=16,reserve=0,overview=0) {
    const d = s ? s+1 : 0, a = rect(sheet), b = rect(fill), r = rect(reading), i = rect(input);
    check(innerWidth>=w && near(rect(split).width,w) && near(rect(side).width,s) && near(b.left,d) && near(b.right,w) && style(fill).position==='relative','native flex fill');
    check(clear(side)===active && clear($('[role=navigation]'))===active && clear(sash)===active,'sidebar surfaces');
    check(near(a.left,active?0:d) && near(a.right,w),'sheet extent');
    if (!active) {
      check(!style(split).containerName.includes('sg-frame') || style(fill).containerName!=='sg-free','native fallback');
      return;
    }
    check(style(split).containerName==='sg-frame' && style(fill).containerName==='sg-free' && style(fill).overflow==='visible','stable containers');
    check(style(split).containerType==='inline-size' && style(fill).containerType==='inline-size','size queries');
    check(near(parseFloat(style(sheet).getPropertyValue('--sg-occupied')),d),'occupied');
    check(near(rect(wall).left,g) && near(rect(wall).right,w-g) && rect(wall).height>0,'wallpaper');
    const cap = Math.max(.3*innerWidth,c*f), left = Math.max(g+f,s+8);
    const right = Math.min(left,Math.max(g+f,w-left-cap));
    const width = Math.min(cap,w-left-right-reserve-overview);
    const x = (w+left+reserve-right-overview-width)/2;
    check(near(r.left,x) && near(r.width,width),`reading ${r.left}/${r.width} expected ${x}/${width}`);
    check(near(i.left,r.left) && near(i.width,r.width) && i.width>0,'composer alignment');
    check(Math.min(i.left,r.left)>=rect(handle).right+1 && Math.max(i.right,r.right)<=w,'safe bounds');
    if ($('#column')) {
      const col = rect($('#column').firstElementChild);
      check(near(col.left+3*f,x) && near(col.width-6*f,width),'column wallpaper');
      check(rect($('nav')).left>=rect(handle).right+1,'navigator');
    } else check(style(sheet).getPropertyValue('--home-glow').trim()==='transparent','local glow');
  }
  root.dataset.agCsStyle='on'; root.dataset.agCsSidebar='on';
  for (const id of ['chat','home']) {
    mount(id); theme();
    for (const w of [1000,1151,1152,1200,1280,1295,1296,1300,1366,1440,1568,1600,1680,1695,1696,1706,1707,1707.33,1888,2000,3200])
      for (const s of [0,52,256,298,320,380,420,456])
        for (const c of [40,48,60,0]) {
          resize(w,s,c); verify(w>=1152 && !!c,w,s,c);
        }
    for (const f of [14,16,18]) for (const g of [0,8]) for (const w of [1152,1707]) {
      resize(w,456,48,g,f); verify(true,w,456,48,g,f);
    }
    for (const [token,bg,primary,space,active] of [
      ['#0d1017','#10131a','#89aee8','',true], ['#0a0c13','#10131a','#89aee8',' ',true],
      ['#0D1017','#10131A','#89AEE8',' ',true], ['#0A0C13','#10131A','#89AEE8','',true],
      ['#0d1016'],['#0a0c12'],['#0D1016'],['#0A0C12'],['#0d1017ff'],['#0d1017','#ffffff'],['#0d1017','#10131a','#abcdef']
    ]) {
      theme(token,bg,primary,space); resize(1280,256); label += ' '+token;
      check((style(scene).getPropertyValue('--probe')==='yes')===(bg===undefined || bg==='#10131a'),'case-sensitive style query');
      verify(!!active);
      resize(2000,298); verify(!!active,2000,298);
    }
    theme(); resize(1151,256); frameElement.width=1707; verify(false,1151);
    resize(1280,256); frameElement.width=1707; verify(true);
    for (const [el,key] of [[scene,'data-split-panes'],[document.body,'data-has-browser-hole'],[sheet,'data-side-panel-docked'],[sheet,'data-side-panel-maximized']]) {
      el.setAttribute(key,'true'); $('aside').hidden = !key.endsWith('docked');
      verify(false);
      if (key.endsWith('docked')) check(near(rect($('aside')).width,320),'docked panel');
      if (key.endsWith('maximized')) {
        sheet.insertAdjacentHTML('beforeend','<div class="agy-floating-composer-host absolute flex justify-center px-4" data-testid="aux-pane-floating-composer-host"><div class="w-full" data-testid="agent-input-box">Aux</div></div>');
        const host = $('.agy-floating-composer-host');
        check(rect(host.firstChild).left>rect(handle).right && rect(host).right<=rect(sheet).right,'maximized auxiliary composer');
        host.remove();
      }
      el.removeAttribute(key); $('aside').hidden=true;
    }
    wall.remove(); verify(false); view.prepend(wall);
    for (const s of [0,52,256,298,380,456,420,320,256,456,256,52,0]) {
      resize(1200,s); await frame(); verify(true,1200,s);
    }
  }
  mount('chat'); resize(1280,256);
  check(style($('.agy-layout-vars')).getPropertyValue('--sidebar-width')==='256px' &&
    [sheet,view,$('#viewport'),input].every(el=>style(el).getPropertyValue('--sidebar-width')==='0px'),'non-inherited sidebar width');
  check(!clear($('[data-selected]')) && clear($('.sticky')),'selected and sticky backgrounds');
  check(document.elementFromPoint(256,200)===handle && document.elementFromPoint(20,200).closest('[role=navigation]'),'sash and navigation hits');
  const title = $('.agy-layout-vars button');
  check(rect(title).left>rect(handle).right && document.elementFromPoint(rect(title).left+1,rect(title).top+1)===title,'header hit');
  view.style.setProperty('--conversation-nav-reserve','56px'); view.style.paddingRight='80px';
  $('#scroll').style.marginRight='-80px'; $('#viewport').style.paddingRight='96px'; $('#column').style.paddingRight='96px'; $('#column').style.paddingLeft='72px';
  verify(true,1280,256,48,0,16,56,80);
  mount('chat');
  resize(1280,256);
  const trigger = $('[data-testid=model-selector-trigger]'), portal = document.createElement('div');
  const drawer = document.createElement('div'); drawer.id='ag-prism-periodic-picker-root'; drawer.dataset.stageMode='drawer'; drawer.dataset.inFlow='1';
  const tick = async () => {
    await frame(); verify(true);
    if (drawer.isConnected) check(near(rect(drawer).left,264) && near(rect(drawer).right,1280),'drawer bounds');
    if (portal.isConnected && portal.querySelector('.agy-overlay')) check(style($('.agy-overlay')).animationName==='none','single menu entrance');
  };
  trigger.setAttribute('aria-expanded','true'); trigger.dataset.popupOpen=''; await tick();
  portal.dataset.baseUiPortal=''; document.body.append(portal); scene.dataset.baseUiInert=''; await tick();
  portal.innerHTML='<div style="position:fixed;z-index:6000"><div class="agy-overlay" role="menu" data-starting-style><div data-testid="model-selector-panel">'+'<button>Model</button>'.repeat(96)+'</div></div></div>';
  root.dataset.agCsModelMenu='1'; await tick();
  $('.agy-overlay').removeAttribute('data-starting-style'); await tick();
  portal.remove(); delete root.dataset.agCsModelMenu; delete scene.dataset.baseUiInert;
  trigger.setAttribute('aria-expanded','false'); delete trigger.dataset.popupOpen; await tick();
  root.dataset.agPpHolding='1'; await tick(); delete root.dataset.agPpHolding;
  root.dataset.agPpOpen='1'; view.append(drawer); await tick();
  drawer.innerHTML='<canvas></canvas>'+'<button>Model</button>'.repeat(96); await tick();
  for (const h of [392,0]) {
    drawer.style.height=h+'px';
    const animation=drawer.getAnimations().find(a=>a.transitionProperty==='height');
    check(!!animation,'drawer height transition');
    animation.pause();
    for (let ms=0;ms<=300;ms+=15) { animation.currentTime=ms; await tick(); }
    animation.finish(); check(near(rect(drawer).height,h),'drawer height');
  }
  drawer.remove(); delete root.dataset.agPpOpen; await tick();
  for (const s of [0,52,256,456]) {
    resize(1200,s); view.append(drawer); drawer.style.height='392px'; await frame(); verify(true,1200,s);
    check(rect(drawer).left>=rect(handle).right+1 && near(rect(drawer).right,1200),'drawer during resize');
  }
  drawer.remove();
  drawer.dataset.stageMode='fullscreen'; drawer.style.cssText='position:fixed;inset:0'; document.body.append(drawer);
  check(near(rect(drawer).width,innerWidth),'fullscreen picker'); drawer.remove();
  resize(1707,298); verify(true,1707,298);
  return {count};
}
if (parent.location.hash==='#test') run().catch(error=>({error:String(error)+' '+error.stack})).then(result=>parent.fetch('/',{method:'POST',body:JSON.stringify(result)}));
else if (parent.location.hash==='#shot') {
  document.documentElement.style.cssText='--background:#10131a;--primary:#89aee8;--sidebar:#0d1017;--size:298px;--gap:0px;--max-conversation-width:48rem';
  document.querySelector('#main').append(document.querySelector('#chat').content.cloneNode(true));
}
</script>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shot', type=Path, help='optional new screenshot path')
    args = parser.parse_args()
    if args.shot and (args.shot.exists() or not args.shot.parent.is_dir()):
        raise FileExistsError('Screenshot must be a new file in an existing folder')
    overlay = Path(__file__).with_name('overlay.css').read_text(encoding='ascii')
    fixture = (b'<!doctype html><html class="dark"><meta charset="utf-8"><style>' + extract_tailwind() +
            b'</style>' + FIXTURE.replace('</style>', '</style><style>' + overlay + '</style>').encode())

    page = ('<!doctype html><body style="margin:0"><iframe width="1707" height="950" '
            'style="border:0" srcdoc="' + html.escape(fixture.decode()) + '"></iframe>').encode()
    chrome = find_chrome()
    # Use an existing automation runtime when available; plain Chrome needs no packages.
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        result = run_chrome(chrome, page, args.shot)
    else:
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch(executable_path=str(chrome))
            tab = browser.new_page(viewport={'width': 1707, 'height': 1000}, offline=True)
            tab.set_content(page.decode())
            result = tab.evaluate('frames[0].run()')
            if args.shot:
                tab.screenshot(path=args.shot)
            browser.close()
    if 'error' in result:
        raise AssertionError(result['error'])
    count = result['count']
    print(f'Checks: {count}/{count} passed')


def run_chrome(chrome, page, shot):
    # Keep the page alive across real animation frames instead of dumping DOM at load.
    done = Event()

    class Fixture(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; frame-src 'self'")
            self.end_headers()
            self.wfile.write(page)

        def do_POST(self):
            self.server.result = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            self.send_response(204)
            self.end_headers()
            done.set()

    with ThreadingHTTPServer(('127.0.0.1', 0), Fixture) as server:
        url = f'http://127.0.0.1:{server.server_port}/'
        cmd = [str(chrome), '--headless=new', '--no-first-run', '--disable-background-networking',
               '--disable-extensions', '--disable-sync', '--force-device-scale-factor=1', '--window-size=1707,1000']
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
                with subprocess.Popen(cmd + [f'--user-data-dir={profile}', url+'#test']) as browser:
                    try:
                        if not done.wait(60):
                            raise RuntimeError('Chrome did not return measurements')
                    finally:
                        browser.terminate()
            if shot:
                with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
                    subprocess.run(cmd + [f'--user-data-dir={profile}', f'--screenshot={shot.resolve()}', url+'#shot'], check=True, timeout=30)
            return server.result
        finally:
            server.shutdown()


if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        sys.exit(f'Self-test failed: {error}')
