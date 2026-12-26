#!/usr/bin/env python3
"""Offline layout self-test for the adjacent overlay.css."""

import argparse
import base64
import re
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
#split { position:relative;display:flex;height:100vh;overflow:hidden }
html[data-ag-cs-style][data-ag-cs-sidebar=on] [data-testid=sidebar-split]>div:first-child,
[data-testid=sidebar-split]>:first-child,.bg-sidebar,[data-testid=sidebar-split] > [data-split-sash] { background:var(--sidebar)!important }
#side { position:relative;flex:none;width:var(--size);overflow:hidden }
.tween :is(#side,#sash,#header,#reserve) { transition:background-color 280ms }
#sash { position:relative;flex:none;width:1px;z-index:30 }
#handle { position:absolute;left:-3.5px;width:8px;height:100% }
[data-split-fill-edge=left] { position:relative;display:flex;flex:1 1 0%;min-width:308px;overflow:hidden }
#sheet { position:relative;display:flex;overflow:hidden }
#aux { display:flex;flex:1;min-width:0;--shell-canvas:#0d1017;--card-radius:10px;--card-gap:6px;--card-gap-left:0px;--card-gap-right:6px }
#main-fill { position:relative;flex:1 1 0;min-width:300px }
#aux-sash,#aux-right { position:relative;flex:none;width:0;overflow:hidden }
#aux.open > #aux-right { width:min(max(308px,calc(var(--split-root-size,100%) * var(--ratio) / 100)),calc(var(--split-root-size,100%) - 301px)) }
html[data-ag-cs-style] [data-testid=aux-pane-split][data-ag-cs-aux-dual="1"] > div:first-child:not([data-split-overlaid=true]) { min-width:min(332px,46%)!important }
html[data-ag-cs-style] [data-ag-cs-aux-dual="1"] > div:nth-child(2) { width:1px!important;background-color:#334455!important }
html[data-ag-cs-style] [data-ag-cs-aux-dual="1"] > div:last-child { max-width:calc(100% - min(332px,46%) - 1px)!important }
#aux-sash { background-color:var(--shell-canvas) }
#strip,#address-bar { flex:none;height:46px;background:#0d1017 }
#address-bar { height:40px;background:#243040 }
#side-body,#hole { flex:1;min-height:0 }
#aux:not([data-kind=Browser]) [data-testid=builtin-browser-pane],#aux[data-kind=Browser] #editor { display:none }
#main { --card-gap:var(--gap);--card-gap-left:var(--gap);--card-gap-right:var(--gap);
  margin:0 var(--card-gap-right) var(--card-gap) var(--card-gap-left);flex:1;min-height:0;overflow:hidden }
#header { flex:none;height:var(--titlebar-row-height,40px);background:var(--sidebar) }
#titlebar { height:100%;justify-content:space-between;container:titlebar / inline-size }
#reserve,#window-controls { width:104px;height:46px;background:#0d1017 }
#window-controls { position:fixed;top:0;right:0;pointer-events:none;background:transparent }
#seat { isolation:isolate }
#view { overflow-y:auto }
#view.agy-home { justify-content:center }
#photo { width:100%;height:100%;object-fit:cover;mask-image:linear-gradient(black 80%,transparent);opacity:.8 }
[data-ag-cs-glide-item] { height:4600px;animation:lens 180ms }
#sticky,#code b { position:sticky;top:0;display:block }
#code { height:80px;overflow:auto }
#scroll { scrollbar-width:none }
#viewport { overflow:auto;scrollbar-width:none }
#mcp-frame iframe { width:100%;height:100%;border:0 }
#view { position:relative;isolation:isolate;display:flex;flex-direction:column;align-items:center;width:100%;--conversation-nav-reserve:0px }
#wall { position:absolute;inset:0;z-index:-1;overflow:hidden;contain:strict;pointer-events:none }
#reading,#inputWrap { max-width:max(30vw,var(--max-conversation-width));margin:auto }
:where(#viewport,#composer,#column) { padding:0 1rem;transition:padding-left 500ms,padding-right 500ms }
#viewport { container-type:size;height:100% }
#ag-prism-periodic-picker-root[data-stage-mode=drawer] { position:relative;flex:none;width:100%;height:0;background:#234;overflow:hidden;transition:height 300ms }
.agy-overlay { animation:lens .2s }
@keyframes lens { from { transform:scale(.96) } }
@container style(--background: #10131a) { #scene { --probe:yes } }
</style>
<body data-agy-theme><div id="scene"><div class="agy-shell"><div class="agy-inset-shell relative" style="--titlebar-row-height:46px;--titlebar-row-top-padding:4px">
<div id="split" data-testid="sidebar-split" data-split-root="true">
<div id="side" class="flex"><div role="navigation" class="bg-sidebar w-full h-full"><strong class="sticky bg-sidebar">Workspace</strong><br><button class="bg-sidebar" data-selected="true">Selected</button></div></div>
<div id="sash" data-split-sash="true"><div id="handle" data-sash-handle="true" data-testid="sidebar-sash"></div></div>
<div id="fill" data-split-fill-edge="left"><div id="sheet" class="agy-sheet flex-1 min-w-0" data-sheet-inset="true">
<div id="aux" data-split-three-layer-slide="true" data-testid="aux-pane-split" data-split-root="true" class="flex flex-1 min-w-0">
<div id="main-fill" data-split-fill-edge="right" class="flex">
<div class="browser-hole-opaque flex flex-1 flex-col min-w-0"><div class="browser-hole-opaque flex flex-1 flex-col min-w-0">
<div id="header" data-main-content-header="true"><div id="titlebar" class="flex w-full overflow-hidden @container/titlebar">
<div class="agy-layout-vars pl-2" style="--static-cluster-width:150px"><button id="crumb">Conversation</button></div>
<div data-testid="titlebar-service-announcement-slot"></div><div data-testid="pane-titlebar-toolbar"><button>Tools</button></div></div></div>
<div id="main" data-main-content-body="true"><div id="tiling" class="relative overflow-hidden h-full">
<div data-tiling-pane class="absolute inset-0 overflow-auto"><div data-pane-id class="overflow-hidden h-full">
<div class="overflow-hidden h-full"><div id="overview" class="h-full"><div id="seat" class="h-full flex"></div></div></div>
</div></div></div></div></div></div></div>
<div id="aux-sash" data-split-sash="true"><div data-sash-handle="true" data-testid="side-panel-sash"></div></div>
<div id="aux-right"><div data-split-sized="aux" class="h-full"><div class="flex flex-col h-full">
<div id="strip" data-side-panel-strip="true"></div><div id="side-body" data-side-panel-body="true">
<div data-testid="builtin-browser-pane" class="flex flex-col h-full"><div id="address-bar"></div>
<div id="hole" data-testid="builtin-browser-placeholder"></div></div>
<div id="editor" data-main-content-body><div data-testid="conversation-view" style="padding-left:5px">
<div data-testid="conversation-navigator" style="position:absolute;left:9px"></div>
<div data-testid="autoscroll-viewport"><div class="mx-auto w-full" data-ag-cs-glide-item></div></div>
<div class="relative w-full px-4 pb-4"></div><div data-plugin-theme-wallpaper="chat"></div></div></div>
</div></div></div></div></div>
<div id="mcp-host" class="absolute inset-0 pointer-events-none overflow-clip z-20">
<div id="mcp-frame" data-testid="mcp-app-frame-slot" data-frame-key="global:test/open_panel" data-visible="false" style="display:none">
<iframe data-testid="mcp-app-view" srcdoc="<button>Plugin</button>"></iframe></div>
<div data-testid="mcp-app-frame-slot" data-frame-key="aux_pane:test"></div></div>
</div></div></div>
<div id="left-controls" class="absolute left-0 top-0 z-50"></div>
<div class="absolute right-0 top-0 z-50 flex items-center"><div id="cluster" class="relative flex items-center bg-[var(--shell-canvas)]" style="width:28px;height:28px;background:#0d1017"></div><div id="reserve" data-testid="window-controls-reserve"></div></div>
</div></div></div><div id="window-controls" data-testid="custom-window-controls" data-window-controls></div>
<template id="mcp-global"><div id="view" data-testid="mcp-app-global-view"><div data-testid="mcp-app-slot" class="h-full w-full"></div></div></template>
<template id="empty"></template><template id="settings"><div>Settings</div></template>
<template id="chat"><div id="view" data-testid="conversation-view" data-media-drop-scope>
<div id="wall" data-plugin-theme-wallpaper="chat"><div class="absolute inset-0"></div>
<div id="column" class="absolute inset-0 flex justify-center"><div style="width:calc(100% + 6rem);max-width:calc(max(30vw,var(--max-conversation-width)) + 6rem);margin:0 -3rem" class="shrink-0"><img data-testid="plugin-theme-chat-column-wallpaper"></div></div></div>
<div class="pointer-events-none absolute inset-y-0 left-0 z-10 w-7"><nav class="absolute inset-y-0 left-0 w-7" data-testid="conversation-navigator"></nav></div>
<div id="scroll" class="relative self-stretch flex-grow basis-0 min-h-0"><div data-autoscroll-overlay-host class="h-full"><div id="viewport" data-testid="autoscroll-viewport"><div id="reading" class="mx-auto w-full" data-ag-cs-glide-item><div id="sticky">Code header</div>
<div id="code"><b>Inner header</b><div style="height:1000px;width:3000px"></div></div>Conversation text</div></div></div></div>
<div id="composer" class="relative w-full px-4 pb-4 flex-shrink-0 flex flex-col items-center"><div id="inputWrap" class="w-full"><div data-testid="agent-input-box"><button data-testid="model-selector-trigger">Model</button></div></div></div>
</div></template>
<template id="home"><div id="view" class="agy-home"><div id="wall" data-plugin-theme-wallpaper="home"></div>
<div class="w-full" data-media-drop-scope><div class="w-full px-4"><h1 id="reading" class="w-full">Home</h1><div id="inputWrap" class="w-full"><div data-testid="agent-input-box">New conversation</div></div></div></div></div></template>
<script>
const src='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="2560" height="1440"><rect width="100%" height="100%" fill="#507090"/></svg>');
window.testPhoto=src;
function dock(kind, ratio=68, dual=true) {
  const aux=document.querySelector('#aux'), sheet=document.querySelector('#sheet'), hole=document.querySelector('#hole');
  aux.classList.toggle('open',!!kind);
  aux.dataset.kind=kind;
  aux.style.setProperty('--ratio',ratio);
  if (kind) sheet.dataset.sidePanelDocked='true'; else delete sheet.dataset.sidePanelDocked;
  if (kind && dual) aux.dataset.agCsAuxDual='1'; else delete aux.dataset.agCsAuxDual;
  if (kind==='Browser') hole.dataset.browserHole='true'; else delete hole.dataset.browserHole;
  for (let p=hole.parentElement;p;p=p.parentElement) {
    p.classList.add('browser-hole-ancestor');
    if (kind==='Browser') p.dataset.hasBrowserHole='true'; else delete p.dataset.hasBrowserHole;
  }
}
const pages = ['marketplace','installed','loading','offline','plugin-detail','skill-detail','theme-detail',
  'bundles-page','bundle-detail','automation-empty','automation-list','automation-search-empty',
  'automation-create','automation-detail','automation-cloud-detail','automation-runs','sidecar-detail','feeds','feeds-with-detail'];
const tiling = document.querySelector('#tiling');
function pageRoute(id) {
  const main=document.querySelector('#main');
  const card='<div class="agy-card bg-background" style="height:80px"><button data-testid="plugin-theme-apply" style="background:#123456"></button></div>';
  const scroll='id="scroll" class="flex-1 min-w-0 min-h-0 overflow-y-auto h-full custom-scrollbar"';
  const column=(classes,content)=>`<div id="page-column" class="mx-auto ${classes}">${content}<div style="height:1900px"></div></div>`;
  let html;
  if (id.startsWith('automation-')) {
    if (['automation-detail','automation-cloud-detail','automation-runs'].includes(id)) {
      const detail=`<div data-testid="automation-detail-page"><div data-testid="sidecar-detail"><section data-testid="automation-runs">${card}</section></div></div>`;
      html=`<div ${scroll}>${column('w-full max-w-[880px] px-4 pt-5', detail)}</div>`;
    } else {
      const create=id==='automation-create';
      const list=`<div data-testid="${id==='automation-list'?'sidecar-list':'sidecar-list-empty'}">${card}</div>`;
      html=`<div data-testid="sidecars-view" data-sidecar-type="automation" class="@container/sidecars flex h-full min-h-0 overflow-hidden bg-background">
        <div ${scroll} ${create?'data-testid="new-sidecar-modal" data-kind="local"':''}>${create?column('w-full max-w-2xl p-8',card):column('w-full max-w-[880px] px-4 pt-5',list)}</div></div>`;
    }
  } else if (id==='sidecar-detail') {
    html=`<div id="scroll" data-testid="sidecar-detail" class="overflow-y-auto bg-background h-full min-h-0">${column('max-w-[860px] px-10 pt-7',card)}</div>`;
  } else if (id.startsWith('feeds')) {
    html=`<div data-testid="feeds-view" class="flex h-full w-full min-h-0"><div ${scroll}>${column('flex flex-col w-full',card)}</div>
      ${id==='feeds'?'':'<div data-testid="feed-details" class="bg-card" style="background:#334455;width:120px"></div>'}</div>`;
  } else if (pages.includes(id)) {
    const catalog=['marketplace','installed'].includes(id), status=['offline','loading'].includes(id);
    const testid=catalog||status?'':`data-testid="${id.startsWith('bundle')?id:'plugin-detail'}"`;
    const sticky=`<div id="bar" class="sticky top-0 z-20 bg-background"><div class="w-full max-w-4xl mx-auto px-4 sm:px-8 pt-8 pb-4 flex flex-col gap-4">
      <div class="flex flex-wrap items-center justify-between gap-2 sm:gap-4"><h1>Plugins</h1><div class="flex items-center gap-2.5"><div class="contents"><nav class="agy-pill inline-flex h-8" data-testid="plugins-tabs"><button>Marketplace</button><button>Installed</button></nav></div></div></div><div class="contents"><input data-testid="customizations-search"></div></div></div>`;
    const content=catalog?`<div data-testid="customizations-${id}"><div id="grid" class="grid sm:grid-cols-2">${card}${card}</div></div>`:
      status?`<div data-testid="customizations-${id}-state">${card}</div>`:card;
    html=`<div ${testid} class="flex-1 flex flex-col overflow-hidden h-full min-h-0 bg-background"><div ${scroll}>${catalog?sticky:''}${column('w-full max-w-4xl px-4 sm:px-8 pt-2',content)}</div></div>`;
  } else {
    html=`<div data-testid="unknown-custom-view"><div role="dialog" class="bg-background"><div data-testid="plugin-detail" class="bg-background"></div></div></div>`;
  }
  main.innerHTML=`<div class="flex-1 min-h-0 h-full"><div class="relative h-full w-full"><div id="outlet" class="h-full w-full">${html}</div></div></div>`;
  if (id.startsWith('feeds')) document.querySelector('#page-column').style.maxWidth='max(30vw,var(--max-conversation-width))';
}
async function run(managed=false) {
  function selectors(css) {
    const sheet=new CSSStyleSheet(); sheet.replaceSync(css);
    const walk=rules=>Array.from(rules,r=>r.cssRules?.length ? walk(r.cssRules) : r.selectorText || r.name);
    return JSON.stringify(walk(sheet.cssRules));
  }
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
  if (!managed) check(selectors($('#original').textContent)===selectors($('#overlay').textContent),'Prism selector roundtrip');
  const shell=$('.agy-inset-shell'), header=$('#header'), main=$('#main'), cached=$('#mcp-frame');
  const aux=$('#aux'), mainFill=$('#main-fill'), rightPane=$('#aux-right'), auxSash=$('#aux-sash');
  const hole=$('#hole'), strip=$('#strip'), sideBody=$('#side-body');
  const hot=new Image(); hot.src=src; await hot.decode();
  function addPhoto(url=src) {
    const img=new Image(); img.id='photo'; img.dataset.testid=`plugin-theme-${wall.dataset.pluginThemeWallpaper}-wallpaper`;
    if (url) img.src=url;
    (wall.querySelector('.absolute:not(#column)') || wall).append(img);
    return img;
  }
  function mount(id, ready=true) {
    if (!tiling.isConnected) main.replaceChildren(tiling);
    $('#seat').replaceChildren($('#'+id).content.cloneNode(true));
    view = $('#view'); wall = $('#wall'); reading = $('#reading'); input = $('[data-testid=agent-input-box]');
    if (ready && wall) addPhoto();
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
    label = `${view?.className || 'Chat'} W${w} S${s} C${c} G${g} F${f}`;
  }
  function verify(enabled,w=1280,s=256,c=48,g=0,f=16,reserve=0,overview=0) {
    const state = typeof enabled==='boolean' ? {frame:enabled,view:enabled,art:enabled} : enabled;
    const d=s?s+1:0, a=rect(sheet), b=rect(fill), t=$('#reserve')?46:40;
    check(innerWidth>=w && near(rect(shell).width,w) && near(rect(split).width,w) && near(rect(side).width,s) && near(b.left,d) && near(b.right,w) && style(fill).position==='relative','native flex fill');
    check([side,$('[role=navigation]'),sash].every(el=>clear(el)===state.art),'sidebar surfaces');
    check(near(a.left,state.frame?0:d) && near(a.right,w),'sheet extent');
    const m=rect(mainFill).width;
    const home=view?.classList.contains('agy-home');
    const top=state.top ?? (state.art && Math.abs(w-innerWidth)<=1 && (!home ||
      ((innerHeight>=960 || m>=1707) && m>=.6*innerHeight && m*9<=innerHeight*21)));
    check(clear(header)===top && (!$('#reserve') || clear($('#reserve'))===(top && !sheet.dataset.sidePanelDocked && !aux.dataset.splitTransition)),'header and reserve');
    if (!state.frame) {
      check(style(fill).containerName!=='sg-free' && style(fill).overflow==='hidden','native fallback');
      return;
    }
    check(style(shell).containerName==='sg-frame' && style(fill).containerName==='sg-free' && style(fill).overflow==='visible','stable containers');
    check(style(shell).containerType==='inline-size' && style(fill).containerType==='inline-size','size queries');
    check(near(parseFloat(style(sheet).getPropertyValue('--sg-occupied')),d),'occupied');
    check(near(rect(aux).left,d) && near(rect(aux).width,w-d),'native aux extent');
    check(near(rect(mainFill).left,0) && near(rect(mainFill).right,rect(auxSash).left) && !clear(mainFill),'main backing');
    check(style(mainFill).containerName==='sg-main' && near(parseFloat(style(main).getPropertyValue('--sg-main-width')),m),'frozen main width');
    check(near(rect(header).top,0) && near(rect(header).height,t) && near(rect(main).top,t) && style(header).zIndex==='2','title flow');
    check(near(rect($('#crumb')).left,Math.max(150,d+11)),'header alignment');
    check(near(rect(main).left,state.view?0:d+g) && near(rect(main).right,state.view?m:m-g),'body bounds');
    if (!state.view) return;
    check(style(shell).getPropertyValue('--sg-view').trim()==='1' && (style(shell).getPropertyValue('--sg-art').trim()==='1')===state.art,'view / art');
    if (wall?.isConnected) {
      const box=rect(wall);
      check(near(box.left,0) && near(box.right,m) && near(box.top,top?0:t) && near(box.bottom,innerHeight),'wallpaper bounds '+JSON.stringify(box));
      check(style(wall).position===(top?'fixed':'absolute') && style(wall).pointerEvents==='none','wallpaper positioning');
      if (top) {
        check(style(wall).transitionProperty==='none' && style(wall).contain==='strict' && style(wall).zIndex==='-1','paint isolation');
        if (home) {
          const img=style($('#photo'));
          check(img.objectPosition==='50% 0%' && img.objectFit==='cover' && img.maskImage!=='none','Home crop');
          const scale=Math.max(m/2560,innerHeight/1440);
          check(72*scale>=48 && 142*scale>t && 949*scale<innerHeight,'Home composition');
        } else check(style(wall).backgroundColor==='rgb(16, 19, 26)','uniform chat base');
      }
    }
    const r=rect(reading), i=rect(input);
    const cap = Math.max(.3*innerWidth,c*f), left = Math.max(f,d+7);
    const right = Math.min(left,Math.max(f,m-left-cap));
    const width = Math.min(cap,m-left-right-reserve-overview);
    const x = (m+left+reserve-right-overview-width)/2;
    check(near(r.left,x) && near(r.width,width),`reading ${r.left}/${r.width} expected ${x}/${width}`);
    check(near(i.left,r.left) && near(i.width,r.width) && i.width>0,'composer alignment');
    check(Math.min(i.left,r.left)>=rect(handle).right+1 && Math.max(i.right,r.right)<=m-f+.5,'safe bounds');
    if ($('#column')) {
      const col = rect($('#column').firstElementChild);
      check(near(col.left+3*f,x) && near(col.width-6*f,width),'column wallpaper');
      check(rect($('nav')).left>=rect(handle).right+1,'navigator');
      check(near(rect($('#column')).top,t) && near(rect($('#column')).bottom,innerHeight),'column vertical band');
      check(near(rect($('#viewport')).top,t) && near(rect($('nav')).top,t),'chat origin');
    } else if (home && wall.isConnected) {
      check(style(view).getPropertyValue('--home-glow').trim()==='transparent','local glow');
      check(near(rect(view.lastElementChild).top+rect(view.lastElementChild).height/2,(innerHeight+t)/2),'Home center');
    }
  }
  root.dataset.agCsStyle='on'; root.dataset.agCsSidebar='on';
  // Clip in CSS coordinates first, then round both DIP endpoints as the host does.
  function rendererBounds(el) {
    let {left,top,right,bottom}=rect(el);
    for (let p=el.parentElement;p && p!==root;p=p.parentElement) {
      const b=rect(p), css=style(p);
      if (css.overflowX!=='visible') { left=Math.max(left,b.left); right=Math.min(right,b.right); }
      if (css.overflowY!=='visible') { top=Math.max(top,b.top); bottom=Math.min(bottom,b.bottom); }
    }
    left=Math.max(0,left); top=Math.max(0,top);
    return [Math.round(left),Math.round(top),Math.max(0,Math.round(Math.min(innerWidth,right)-left)),
      Math.max(0,Math.round(Math.min(innerHeight,bottom)-top))];
  }
  function dipBounds([l,t,w,h],z) {
    const x=Math.round(l*z), y=Math.round(t*z);
    return [x,y,Math.round((l+w)*z)-x,Math.round((t+h)*z)-y];
  }
  function nativePanel() {
    // The aux margin changes by design; its viewport rectangle must not.
    return [aux,auxSash,rightPane,strip,sideBody,$('#address-bar'),hole,$('#reserve'),
      $('#editor'),...document.querySelectorAll('#editor *')].map(el=>{
      const b=rect(el), css=style(el);
      return [b.left,b.top,b.right,b.bottom,b.width,b.height,el===aux?null:css.margin,css.borderRadius,css.boxShadow,
        css.clipPath,css.backgroundColor,css.backgroundImage,css.padding,css.position,css.animationName,css.transitionProperty];
    });
  }
  function compareDock(w=1707,s=256,c=48,f=16,nav=0,gutter=0) {
    root.style.setProperty('--sidebar','#0d1016');
    const baseline=nativePanel(), before=rendererBounds(hole);
    check(near(rect(sheet).left,s?s+1:0) && style(mainFill).containerName!=='sg-main','solid baseline');
    root.style.setProperty('--sidebar','#0d1017');
    verify(!!c,w,s,c,0,f,nav,gutter);
    const after=nativePanel();
    baseline.forEach((row,i)=>check(JSON.stringify(row)===JSON.stringify(after[i]),`native panel ${i}: ${row} vs ${after[i]}`));
    if (aux.dataset.kind==='Browser') {
      const bounds=rendererBounds(hole);
      for (const zoom of [.8,.9,1,1.1,1.25,1.5])
        check(String(dipBounds(before,zoom))===String(dipBounds(bounds,zoom)),`integer WCV ${zoom}`);
      for (let p=hole.parentElement;p;p=p.parentElement) check(clear(p),'transparent hole ancestor '+p.id);
      if (c) {
        check([mainFill.firstElementChild,mainFill.firstElementChild.firstElementChild,$('[data-pane-id]')].every(clear),'left wrappers');
        check(style(main).clipPath==='none' && style(main).boxShadow==='none' && style(main).borderRadius==='0px' &&
          style(main).margin==='0px' && getComputedStyle(main,'::after').display==='none','left card reset');
        check(!clear(strip) && !clear(auxSash) && !clear($('#reserve')),'right opaque surfaces');
      }
    }
    if (c) {
      check(rect(wall).right<=rect(rightPane).left+.01 && !fixedRisks(wall).length,'local wall only');
      check(style(cached).display==='none' && (!$('#viewport') || style(reading).animationName==='none'),'no stale frame or Glide');
    }
  }
  const host=mainFill.firstElementChild;
  const art=()=>getComputedStyle(host,'::before');
  function pageCheck(id,w,s,f) {
    const d=s?s+1:0, m=rect(mainFill).right, b=rect(main), col=rect($('#page-column'));
    const port=$('#scroll'), bar=$('#bar');
    label=`${id} W${w} S${s} F${f} ${aux.dataset.kind}`;
    check(near(b.left,d)&&near(b.right,m)&&near(b.top,46)&&near(b.bottom,innerHeight),`clip ${b.left}..${b.right} y=${b.top}..${b.bottom} vs ${d}..${m}`);
    check(style(main).overflow==='hidden' && style(main).borderRadius==='0px' && getComputedStyle(main,'::after').display==='none','card reset');
    check([side,sash,header,host,host.firstElementChild,main,$('#outlet').firstElementChild].every(clear)&&!clear(mainFill),'surfaces');
    check(['#cluster','#reserve'].every(k=>clear($(k))===!sheet.dataset.sidePanelDocked),'window controls');
    check(art().position==='fixed' && near(parseFloat(art().width),m) && near(parseFloat(art().height),innerHeight) && art().opacity==='0.24' && art().backgroundImage.includes('data:image/webp'),'fixed art '+art().opacity);
    check(!fixedRisks(host.firstElementChild).length && !host.getAnimations().length,'fixed ancestors');
    check(!clear($('.agy-card')) && style($('[data-testid=plugin-theme-apply]')).backgroundColor==='rgb(18, 52, 86)','preserve card and seed');
    if (id.startsWith('feeds')) {
      check(col.left>=d-.1 && col.right<=m+.1 && (!$('#outlet [data-testid=feed-details]') || !clear($('[data-testid=feed-details]'))),'native feed split');
    } else {
      const cap=id==='automation-create'?42*f:id.startsWith('automation-')?880:id==='sidecar-detail'?860:56*f;
      check(near(col.left,Math.max(d,(m-cap)/2)) && near(col.width,Math.min(cap,m-d)),`column ${col.left}+${col.width} D=${d} M=${m} cap=${cap}`);
    }
    check(port.scrollWidth===port.clientWidth && main.scrollHeight===main.clientHeight,'no secondary scroll '+port.scrollWidth+'/'+port.clientWidth);
    port.scrollTop=500;
    check(port.scrollTop===500 && !port.contains(document.elementFromPoint(d+10,45)) && (!s || side.contains(document.elementFromPoint(30,300))),'scroll clip');
    if (bar) {
      const sticky=rect(bar.firstElementChild);
      check(clear(bar)&&near(sticky.top,46)&&near(sticky.left,col.left)&&near(sticky.width,col.width)&&style(bar.firstElementChild).backdropFilter==='blur(12px)','sticky glass');
      if (m-d<640) check(style($('#grid')).gridTemplateColumns.split(' ').length===1 && style($('[data-testid=plugins-tabs]')).flexWrap==='wrap','narrow catalog');
    }
  }
  for (const id of pages) {
    theme(); pageRoute(id); dock(null);
    let i=0;
    for (const w of [1151,1152,1200,1280,1366,1393,1394,1409,1410,1440,1600,1707,1920,2560,3440]) {
      const s=[0,52,256,298,456][i%5], f=[14,16,18][i++%3];
      resize(w,s,48,8,f);
      if (w<1152) {
        if (managed) for (const a of side.getAnimations()) a.finish();
        verify(false,w,s);
      } else pageCheck(id,w,s,f);
    }
    resize(1707,256,48,8);
    // Flush the 456 -> 256 drag before switching to Prism's animated native preset.
    check(near(rect(side).width,256),'settled sidebar before dock');
    for (const [kind,ratio] of [['Editor',50],['Review',68],...[30,50,60,68,75].map(r=>['Browser',r])]) {
      dock(kind,ratio); theme('#0d1016'); const baseline=nativePanel(); theme();
      pageCheck(id,1707,256,16);
      check(JSON.stringify(nativePanel())===JSON.stringify(baseline),'unchanged WCV');
    }
    dock(null);
    for (const [token,opacity,prism] of [['#0d1017',.24],['#0A0C13',.108],['#0d1016',0],['#0a0c12',0],['#202124',0],['#0d1017',.24],['#0d1017',0,'on'],['#0d1017',.24,'off']]) {
      theme(token); if (prism) root.dataset.agPrismWallpaper=prism;
      check(clear(side)===!!opacity && (opacity?+art().opacity===opacity:art().content==='none'),id+' preset '+token+' '+prism);
    }
  }
  pageRoute('unknown-custom-view'); check(!clear(side)&&!clear($('[role=dialog]')),'unknown view containing detail modal');
  for (const base of ['marketplace','unknown-custom-view']) {
    pageRoute(base);
    for (const id of ['settings','detail-modal']) {
      const modal=document.createElement('div');
      modal.className='fixed inset-0 settings-modal-backdrop';
      modal.style.backgroundColor='rgba(0,0,0,.5)';
      modal.innerHTML=`<div role="dialog" class="settings-modal-container bg-background"><div class="bg-background" data-testid="${id==='settings'?'settings':'plugin-detail'}"></div></div>`;
      document.body.append(modal);
      check([modal,modal.firstChild,modal.firstChild.firstChild].every(el=>!clear(el)) && clear(side)===(base==='marketplace'),base+' '+id);
      modal.remove();
    }
  }
  pageRoute('marketplace'); $('#bar').querySelectorAll('.contents').forEach(el=>el.replaceChildren());
  check(clear(side) && clear($('#bar')),'before Portal mount');
  if (managed) return {count};
  mount('chat'); theme();
  let n=0;
  for (const w of [1152,1280,1366,1440,1707,1707.33,1920,2560]) for (const s of [0,52,256,298,380,456])
    for (const ratio of [20,35,50,60,68,75,90]) for (const dual of [false,true]) {
      const f=[14,16,18][n%3], c=[40,48,60][Math.floor(n++/3)%3];
      resize(w,s,c,0,f); dock('Browser',ratio,dual); label+=` ratio=${ratio} dual=${dual}`;
      compareDock(w,s,c,f);
    }
  resize(1707,256,0); compareDock(1707,256,0);
  resize(1707,256);
  for (const [el,key,value='true'] of [[main,'browserHole'],[main,'hasBrowserHole'],[header,'hasBrowserHole'],
    [side,'hasBrowserHole'],[mainFill.firstElementChild,'hasBrowserHole'],[scene,'browserHole'],[sideBody,'browserHole'],[hole,'wcvThreeLayer'],[root,'hasThreeLayerBrowserHole'],
    [sheet,'hasDrawerBrowserHole'],[mainFill,'splitOverlaid'],[sheet,'sidePanelMaximized'],[scene,'splitPanes'],
    [aux,'splitTransition','maximizing'],[aux,'splitTransition','restoring']]) {
    el.dataset[key]=value; label=key; verify(false,1707); delete el.dataset[key];
  }
  hole.dataset.browserHole='false'; verify(false,1707); dock('Browser');
  for (const id of ['home','chat']) {
    mount(id);
    for (const [w,h,ratio] of [[1707,1019,68],[1707,900,68],[1707,1100,90],[2560,900,35],[3200,900,20]]) {
      frameElement.height=h; resize(w,256); dock('Browser',ratio); compareDock(w);
    }
    frameElement.height=1019; resize(1707,256);
    for (const kind of ['Artifacts','Review','Terminal','Browser']) {
      dock(kind); compareDock();
      const target=rect(rightPane).width+'px';
      for (const opening of [true,false]) {
        aux.dataset.splitTransition=opening?'opening':'closing';
        if (!opening && kind!=='Browser') delete sheet.dataset.sidePanelDocked;
        const animation=rightPane.animate({width:opening?['0px',target]:[target,'0px']},{duration:500,fill:'both'});
        animation.pause();
        for (let ms=0;ms<=500;ms+=25) {
          animation.currentTime=ms; await frame(); label=`${id} ${kind} ${aux.dataset.splitTransition} ${ms}`;
          compareDock();
        }
        animation.cancel(); delete aux.dataset.splitTransition;
      }
      dock(null); verify(true,1707);
    }
  }
  for (const kind of ['Browser','Review','Browser','Terminal','Browser']) {
    dock(kind); await frame(); compareDock();
  }
  for (const ratio of [20,35,50,60,68,75,90,68]) {
    dock('Browser',ratio); await frame(); compareDock();
  }
  mount('mcp-global'); verify({frame:true,view:false,art:false},1707);
  mount('chat'); compareDock();
  dock(null);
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
    for (const [el,key] of [[root,'data-has-drawer-browser-hole'],[document.body,'data-has-three-layer-browser-hole'],[scene,'data-split-panes'],[document.body,'data-has-browser-hole'],[sheet,'data-has-browser-hole'],[root,'data-has-browser-hole'],[shell,'data-has-browser-hole'],[sheet,'data-side-panel-maximized']]) {
      el.setAttribute(key,'true');
      verify(false);
      if (key.endsWith('maximized')) {
        sheet.insertAdjacentHTML('beforeend','<div class="agy-floating-composer-host absolute flex justify-center px-4" data-testid="aux-pane-floating-composer-host"><div class="w-full" data-testid="agent-input-box">Aux</div></div>');
        const host = $('.agy-floating-composer-host');
        check(rect(host.firstChild).left>rect(handle).right && rect(host).right<=rect(sheet).right,'maximized auxiliary composer');
        host.remove();
      }
      el.removeAttribute(key);
    }
    resize(1280,256);
    wall.remove(); verify({frame:true,view:true,art:false}); view.prepend(wall);
    for (const key of ['bottom-terminal-panel','hole']) {
      const node=document.createElement('div'); node.dataset.testid=key;
      if (key==='hole') node.dataset.browserHole='true';
      main.append(node); verify(false); node.remove();
    }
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
  dock('Browser',50); compareDock(1280,256,48,16,56,80);
  const modal=document.createElement('div'); modal.style.cssText='position:fixed;inset:0';
  $('#overview').append(modal);
  check(near(rect(modal).width,innerWidth) && near(rect(modal).top,0),'overview fixed overlay');
  modal.remove(); dock(null);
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
  dock('Browser'); await frame(); compareDock(1280);
  check(near(rect(drawer).left,264) && near(rect(drawer).right,rect(mainFill).right),'docked picker'); dock(null);
  drawer.remove(); delete root.dataset.agPpOpen; await tick();
  for (const s of [0,52,256,456]) {
    resize(1200,s); view.append(drawer); drawer.style.height='392px'; await frame(); verify(true,1200,s);
    check(rect(drawer).left>=rect(handle).right+1 && near(rect(drawer).right,1200),'drawer during resize');
  }
  drawer.remove();
  drawer.dataset.stageMode='fullscreen'; drawer.style.cssText='position:fixed;inset:0'; document.body.append(drawer);
  check(near(rect(drawer).width,innerWidth),'fullscreen picker'); drawer.remove();
  resize(1707,298); verify(true,1707,298);
  const solid={frame:true,view:false,art:false}, pending={frame:true,view:true,art:false};
  const painted={frame:true,view:true,art:true}, horizontal={...painted,top:false};
  for (const id of ['home','chat']) {
    mount(id);
    for (const [w,h,safe] of [[1707,1019,true],[1920,1080,true],[1600,1000,true],[1600,960,true],
        [1600,959,false],[1152,800,false],[1366,768,false],[1706,900,false],[1707,900,true],
        [2100,900,true],[2101,900,false],[2560,1080,false],[3440,1440,false],[1151,1019,false]]) {
      frameElement.height=h; resize(w,256); label+=` H${h}`;
      verify(w<1152?false:{...painted,top:id==='chat'||safe},w);
    }
    frameElement.height=1019; resize(1707,256);
    for (const [key,value] of [['agPrismWallpaper','on'],['agCsConvRipple','1']]) {
      root.dataset[key]=value; verify(key==='agPrismWallpaper'?false:horizontal,1707); delete root.dataset[key];
    }
    const notice=$('[data-testid=titlebar-service-announcement-slot]');
    notice.textContent='News'; verify(horizontal,1707); notice.replaceChildren();
    const bar=document.createElement('div'); bar.dataset.testid='auto-locale-butter-bar';
    document.body.append(bar); verify(horizontal,1707); bar.remove(); verify(painted,1707);
    frameElement.width=1708; verify(painted,1707);
    frameElement.width=1709; verify(horizontal,1707);
  }
  resize(1707,256);
  const reserve=$('#reserve'), controls=reserve.parentElement;
  reserve.remove(); shell.style.removeProperty('--titlebar-row-height'); verify(painted,1707);
  controls.append(reserve); shell.style.setProperty('--titlebar-row-height','46px');
  const viewport=$('#viewport'),code=$('#code');
  code.scrollTop=100;
  check(code.scrollTop===100 && near(rect($('#code b')).top,rect(code).top),'nested code sticky');
  viewport.scrollTop=400;
  check(viewport.scrollTop===400 && near(rect($('#sticky')).top,rect(viewport).top) &&
    rect($('#sticky')).top>=rect(header).bottom && near(rect(wall).top,0),'sticky scrollport');
  for (const sel of ['#main','#tiling','[data-pane-id]','[data-pane-id] > div'])
    check(style($(sel)).overflow==='hidden',sel+' clipping');
  check(style($('[data-tiling-pane]')).overflow==='auto' && style(view).overflowY==='auto','tiling scroll');
  viewport.append(document.createElement('div'));
  check(style(reading).animationName==='lens','preserve local Glide');

  function fixedRisks(el) {
    const risks=[];
    for (let p=el.parentElement;p;p=p.parentElement) {
      const s=style(p);
      if (['transform','translate','rotate','scale','perspective','filter','backdropFilter'].some(k=>s[k]!=='none') ||
          /\b(layout|paint|strict|content)\b/.test(s.contain) || /transform|translate|rotate|scale|filter|perspective|contain/.test(s.willChange) ||
          s.contentVisibility==='auto' || s.transformStyle==='preserve-3d') risks.push(p.id || p.tagName);
      check(s.opacity==='1' && s.visibility==='visible' && s.clipPath==='none' && s.maskImage==='none','visible '+p.id);
    }
    return risks;
  }
  main.style.transform='translateY(0px)';
  check(fixedRisks(wall).includes('main') && near(rect(wall).top,46),'capture detector negative control');
  main.style.transform='';
  mount('mcp-global'); delete root.dataset.agCsStyle;
  for (const s of [0,256]) {
    resize(1707,s,48,8); verify(solid,1707,s,48,8);
    check(near(rect(main).bottom,innerHeight-8),'native card bottom');
  }
  root.dataset.agCsStyle='on'; resize(1707,256);
  scene.classList.add('tween');
  function showFrame(show) {
    cached.dataset.visible=String(show);
    cached.style.cssText=`position:absolute;top:46px;left:257px;width:1450px;height:973px;display:${show?'block':'none'};visibility:visible;pointer-events:auto`;
  }
  async function sample(name,state,ms=0) {
    label=name;
    const start=performance.now();
    for (let n=0;;n++) {
      verify(state,1707);
      const live=!!$('[data-testid=mcp-app-slot]'), visible=live && cached.dataset.visible==='true';
      check(style(cached).display===(visible?'block':'none') && (live || style(cached).pointerEvents==='none'),'cached global frame');
      check(style($('[data-frame-key^="aux_pane:"]')).display==='block','aux pane unaffected');
      if (visible) {
        check(near(rect(cached).left,257) && near(rect(cached).right,1707) && style(cached).visibility==='visible' &&
          document.elementFromPoint(270,60)===cached.firstElementChild,'plugin iframe hit');
      }
      check([root,sheet,view].filter(Boolean).every(el=>style(el).opacity==='1'),'no fade');
      check([side,sash,header].every(el=>!el.getAnimations().length),'no background tween');
      if ($('#viewport')) check(style(reading).animationName==='none','no whole-column Glide');
      if (wall?.isConnected) {
        const risks=fixedRisks(wall);
        check(!risks.length,'fixed capture '+risks);
      }
      if (n>=4 && performance.now()-start>=ms) break;
      await frame();
    }
  }
  showFrame(true); await sample('mcp-global',solid);
  $('[data-testid=mcp-app-slot]').remove(); await sample('slot removed before global view',solid);
  mount('empty'); await sample('empty',solid);
  mount('chat',false); wall.remove(); await sample('chat before wallpaper',pending);
  view.prepend(wall); await sample('column only',pending);
  const cold=addPhoto(''); await sample('missing src',pending);
  cold.src=src.replace('507090','507091'); await sample('delayed Chat',painted,700); await cold.decode();
  showFrame(false); await sample('cache retired',painted);
  mount('mcp-global'); await sample('plugin before frame',solid);
  showFrame(true); await sample('plugin restored',solid,700);
  mount('home',false); await sample('pending Home',pending);
  await addPhoto().decode(); await sample('delayed Home',painted,700);
  for (const id of ['mcp-global','chat','settings','home','mcp-global','home','chat','home','mcp-global','chat']) {
    mount(id);
    if (wall) {
      const img=$('#photo');
      check(img.complete && img.naturalWidth===2560,'hot cache '+id);
    }
    await sample('hot '+id,wall?painted:solid,wall?700:0);
  }
  for (const id of ['marketplace','installed','plugin-detail','automation-list','automation-create','automation-detail','mcp-global','marketplace','chat','home','chat']) {
    if (pages.includes(id)) pageRoute(id); else mount(id);
    const start=performance.now();
    do {
      check(clear(side)===(id!=='mcp-global') && +art().opacity===(pages.includes(id) ? .24 : 0),'instant route '+id);
      check((style(cached).display==='none')===(id!=='mcp-global'),'orphan frame '+id);
      check([host,side,header,$('#cluster'),$('#reserve')].every(el=>!el.getAnimations().length),'no route tween '+id);
      await frame();
    } while (performance.now()-start<700);
  }
  dock('Browser',60);
  for (const id of ['marketplace','automation-list','mcp-global','automation-create','chat']) {
    if (pages.includes(id)) pageRoute(id); else mount(id);
    await frame();
    check(clear(side)===(id!=='mcp-global') && (style(cached).display==='none')===(id!=='mcp-global') && !clear($('#cluster')),'docked switch '+id);
  }
  dock(null);
  // Leave the stale frame marked visible for the final paint probe.
  return {count};
}
if (parent.location.hash==='#test') run().catch(error=>({error:String(error)+' '+error.stack})).then(result=>parent.fetch('/',{method:'POST',body:JSON.stringify(result)}));
else if (parent.location.hash==='#shot') prepareShot();
function prepareShot() {
  document.documentElement.style.cssText='--background:#10131a;--primary:#89aee8;--sidebar:#0d1017;--size:298px;--gap:0px;--max-conversation-width:48rem';
  document.querySelector('#seat').append(document.querySelector('#chat').content.cloneNode(true));
  const img=new Image(); img.src=src; img.id='photo'; img.dataset.testid='plugin-theme-chat-wallpaper';
  document.querySelector('#wall').firstElementChild.append(img);
}
</script>'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--shot', type=Path, help='optional new screenshot path')
    args = parser.parse_args()
    if args.shot and (args.shot.exists() or not args.shot.parent.is_dir()):
        raise FileExistsError('Screenshot must be a new file in an existing folder')
    here = Path(__file__).resolve().parent
    package = here.parent if here.name == 'floating-sidebar' else here / 'dist/Stellaris-Gray-Theme-v1.0.0'
    helper = package / 'floating-sidebar/build-overlay.mjs'
    asset = package / 'plugins/stellaris-gray/assets/chat-gray.webp'
    raw = (here / 'overlay.css').read_text('ascii')
    if asset.stat().st_size != 311602:
        raise AssertionError('Unexpected chat-gray.webp size')
    script = r"""
    import {readFileSync} from 'node:fs';
    import {pathToFileURL} from 'node:url';
    import assert from 'node:assert/strict';
    const {buildOverlay} = await import(pathToFileURL(process.argv[1]));
    const bytes = readFileSync(process.argv[2]), raw = readFileSync(0,'utf8');
    assert.throws(()=>buildOverlay(raw,Buffer.alloc(12)));
    assert.throws(()=>buildOverlay(raw,Buffer.alloc(0)));
    assert.throws(()=>buildOverlay(raw+raw,bytes));
    assert.throws(()=>buildOverlay('',bytes));
    assert.throws(()=>buildOverlay(raw+'\u0080',bytes));
    process.stdout.write(buildOverlay(raw,bytes));
    """
    overlay = subprocess.check_output(['node','--input-type=module','-e',script,helper,asset], input=raw.encode()).decode('ascii')
    compiler = Path.home() / '.gemini/config/plugins/obsidian-prism/src/compiler/css-pack.cjs'
    variants = {'source': overlay}
    if compiler.is_file():
        script = """
        const pack = require(process.argv[1]);
        const css = require('fs').readFileSync(0, 'ascii');
        const expr = pack.packCssJsExpr(css);
        if (Buffer.byteLength(expr) >= 2*1024*1024) throw Error('CH1 size');
        const packed = Function('return (' + expr + ')')();
        if (packed !== pack.minifyCss(pack.flattenNestedCss(css))) throw Error('Prism roundtrip');
        process.stdout.write(packed);
        """
        managed = subprocess.check_output(['node',package/'install.mjs','--dry-run','--print-css'])
        for name, css in [('Prism',overlay.encode()), ('managed',managed)]:
            variants[name] = subprocess.check_output(['node','-e',script,compiler],input=css).decode('ascii')
    else:
        print('Prism compiler not installed; testing source only')
    tailwind = extract_tailwind().decode()
    for name, css in variants.items():
        urls = re.findall(r'data:image/webp;base64,([A-Za-z0-9+/=]+)', css)
        if len(urls) != 1 or base64.b64decode(urls[0], validate=True) != asset.read_bytes():
            raise AssertionError(f'{name}: WebP mismatch')
        styles = f'<style id="original" type="text/plain">{overlay}</style><style id="overlay">{css}</style>'
        fixture = '<!doctype html><html class="dark"><meta charset="utf-8"><style>' + tailwind + '</style>' + FIXTURE.replace('</style>', '</style>' + styles, 1)
        print(name, end=': ', flush=True)
        if name == 'managed':
            fixture = fixture.replace("run().catch", "run(true).catch")
        run_variant(fixture, args.shot if name == 'source' else None, name, raw)


def check_pages(tab, image, raw, managed=False):
    frame = tab.frames[1]
    frame.evaluate(r"""() => {
      prepareShot(); dock(null);
      document.documentElement.dataset.agCsStyle='on';
      document.documentElement.style.setProperty('--size','256px');
      const css=document.createElement('style');
      css.textContent='#titlebar > *,[role=navigation] > *,#page-column > *,#bar .contents > * {visibility:hidden}';
      document.head.append(css);
      window.preset=(sidebar,prism='off')=>{
        document.documentElement.style.setProperty('--sidebar',sidebar);
        document.documentElement.dataset.agPrismWallpaper=prism;
      };
    }""")
    count = 0

    def capture():
        return image.open(io.BytesIO(tab.screenshot())).convert('RGB')

    def probe(shot, points, expected, label):
        nonlocal count
        for point in points:
            rgb = shot.getpixel(point)
            if any(abs(x-y)>2 for x,y in zip(rgb,expected)):
                raise AssertionError(f'{label} {point}: {rgb} vs {expected}')
            count += 1

    side = [(80,300),(256,300)]
    top = [(853,20),(853,45),(1657,20),(1589,20)]
    body = [(258,300),(853,46),(1687,300),(853,990)]
    # First paint after switching from Chat, compared with an independent cover image.
    frame.evaluate("pageRoute('automation-list')")
    first = capture()
    frame.evaluate(r"""async () => {
      const ref=new Image(); ref.id='reference';
      ref.src=getComputedStyle(document.querySelector('.agy-shell')).getPropertyValue('--sg-chat-wallpaper-url').match(/data:image\/webp;base64,[A-Za-z0-9+/=]+/)[0];
      await ref.decode();
      ref.style.cssText='width:100%;height:100%;object-fit:cover;opacity:.24';
      const layer=document.createElement('div'); layer.style.cssText='position:fixed;inset:0;background:#10131a;z-index:9999';
      document.body.append(layer); layer.append(ref);
    }""")
    reference = capture()
    for point in side+top+body+[(x,y) for x in range(50,1700,140) for y in range(140,990,170)]:
        probe(first,[point],reference.getpixel(point),'real cover')
    frame.evaluate(r"""() => {
      document.querySelector('#reference').parentElement.remove();
      document.querySelector('.agy-shell').style.setProperty('--sg-chat-wallpaper-url',`url("${src}")`);
    }""")
    for route in frame.evaluate('pages'):
        frame.evaluate('id=>pageRoute(id)',route)
        shot = capture()
        points = side+top+body
        if route in ('marketplace','installed'):
            points.remove((853,46))  # inside the frosted column
            if shot.getpixel((256,100)) != shot.getpixel((258,100)):
                raise AssertionError('Sticky seam '+route)
            probe(shot,[(256,100),(258,100)],(31,41,54),route)
            frame.evaluate("document.querySelector('#scroll').scrollTop=500")
            probe(capture(),points,(31,41,54),route+' scrolled')
        if route=='feeds-with-detail':
            points.remove((1687,300))
        probe(shot,points,(31,41,54),route)
    frame.evaluate("pageRoute('automation-detail')")
    for token, prism, color in [('#0a0c13','off',(23,29,39)),('#0d1016','off',(13,16,22)),
                                 ('#0a0c12','off',(10,12,18)),('#202124','off',(32,33,36)),
                                 ('#0d1017','on',(13,16,23)),('#0d1017','off',(31,41,54))]:
        frame.evaluate('args=>preset(...args)',[token,prism])
        shot = capture()
        if token in ('#0a0c13','#0d1017') and prism=='off':
            probe(shot,side+top+body,color,token)
        else:
            # In native mode Prism paints its own 1px resize sash.
            probe(shot,side[:1] if managed else side,color,token+prism)
            probe(shot,[(853,300)],(16,19,26),token)
    frame.evaluate(r"""raw=>{
      document.querySelector('#overlay').textContent=raw;
      document.querySelector('.agy-shell').style.removeProperty('--sg-chat-wallpaper-url');
      pageRoute('marketplace');
    }""",raw)
    probe(capture(),side,(13,16,23),'unexpanded')
    frame.evaluate("document.querySelector('#main').replaceChildren(tiling); document.querySelector('#seat').replaceChildren(); prepareShot()")
    probe(capture(),side+top,(67,93,120),'unexpanded Chat')
    frame.evaluate(r"""async () => {
      const seat=document.querySelector('#seat');
      seat.replaceChildren(document.querySelector('#home').content.cloneNode(true));
      const img=new Image(); img.id='photo'; img.dataset.testid='plugin-theme-home-wallpaper'; img.src=src;
      document.querySelector('#wall').append(img); await img.decode();
    }""")
    probe(capture(),side+top,(67,93,120),'unexpanded Home')
    return count


def check_pixels(browser, page, image):
    # Magenta desktop and green WCV live behind the transparent iframe.
    count = 0
    for scale in (1, 1.25, 1.5, 2):
        tab = browser.new_page(viewport={'width': 1707, 'height': 1019}, device_scale_factor=scale, offline=True)
        tab.set_content(page.decode())
        boundary = tab.evaluate(r"""async () => {
          const f=frames[0], doc=f.document;
          f.prepareShot(); doc.documentElement.dataset.agCsStyle='on';
          // M=836 lands on a physical pixel at every scale, even when the sash does not.
          doc.documentElement.style.setProperty('--size','256px'); f.dock('Browser',60);
          await doc.querySelector('#photo').decode();
          const css=doc.createElement('style');
          css.textContent='#titlebar > *,[role=navigation] > *,#reading,#composer { visibility:hidden }';
          doc.head.append(css);
          const r=doc.querySelector('#hole').getBoundingClientRect();
          document.body.style.background='#ff00ff';
          const proxy=document.createElement('div');
          proxy.style.cssText=`position:absolute;left:${r.left}px;top:${r.top}px;width:${r.width}px;height:${r.height}px;background:#00ff00`;
          document.body.prepend(proxy); document.querySelector('iframe').style.position='relative';
          return doc.querySelector('#main-fill').getBoundingClientRect().right;
        }""")

        def capture():
            return image.open(io.BytesIO(tab.screenshot())).convert('RGB')

        painted = capture()
        tab.evaluate("frames[0].document.querySelector('#wall').style.visibility='hidden'")
        backing = capture()
        tab.evaluate("frames[0].document.documentElement.style.setProperty('--sidebar','#0d1016')")
        native = capture()
        tab.evaluate(r"""() => {
          const f=frames[0], doc=f.document;
          doc.documentElement.style.setProperty('--sidebar','#0d1017');
          f.pageRoute('automation-list');
          doc.querySelector('.agy-shell').style.setProperty('--sg-chat-wallpaper-url',`url("${f.testPhoto}")`);
          doc.querySelector('.agy-card').style.visibility='hidden';
        }""")
        catalog = capture()
        for y, color in [(20, (13, 16, 23)), (65, (36, 48, 64)), (150, (0, 255, 0)),
                         (300, (0, 255, 0)), (1009, (0, 255, 0))]:
            for x in range(painted.width):
                point = (x, round(y * scale))
                rgb, base = painted.getpixel(point), backing.getpixel(point)
                if x < round(boundary * scale):
                    ok = base == (16, 19, 26) and (y > 800 or all(abs(a-b)<=2 for a,b in zip(rgb, (67, 93, 120))))
                else:
                    # Rounded card edges and fractional sash edges are antialiased.
                    ok = all(pixel != (255, 0, 255) and not all(abs(a-b)<=2 for a,b in zip(pixel, (67, 93, 120)))
                             for pixel in (rgb, base))
                    if (boundary + 3)*scale <= x < 1690*scale:
                        ok = all(all(abs(a-b)<=2 for a,b in zip(pixel,color)) for pixel in (rgb,base,native.getpixel(point)))
                pixel = catalog.getpixel(point)
                if x < round(boundary * scale):
                    ok = ok and all(abs(a-b)<=2 for a,b in zip(pixel,(31,41,54)))
                elif (boundary+3)*scale <= x < 1690*scale:
                    ok = ok and all(abs(a-b)<=2 for a,b in zip(pixel,native.getpixel(point)))
                else:
                    ok = ok and pixel != (255,0,255) and any(abs(a-b)>2 for a,b in zip(pixel,(31,41,54)))
                count += 1
                if not ok:
                    raise AssertionError(f'paint scale={scale} M={boundary} at {point}: {rgb}, C3={pixel}, base={base}, native={native.getpixel(point)}')
                count += 1
        tab.close()
    return count


def run_variant(fixture, shot, name, raw):
    page = ('<!doctype html><body style="margin:0"><iframe width="1707" height="1019" '
            'style="border:0" srcdoc="' + html.escape(fixture) + '"></iframe>').encode()
    chrome = find_chrome()
    # Use an existing automation runtime when available; plain Chrome needs no packages.
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('Playwright unavailable; pixel probes skipped', flush=True)
        result = run_chrome(chrome, page, shot)
    else:
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch(executable_path=str(chrome))
            tab = browser.new_page(viewport={'width': 1707, 'height': 1000}, offline=True)
            tab.set_content(page.decode())
            try:
                from PIL import Image
            except ImportError:
                Image = None
                print('Pillow unavailable; pixel probes skipped', flush=True)
            pixels = 0
            if Image:
                pixels = check_pages(tab, Image, raw, name == 'managed')
                tab.set_content(page.decode())
            result = tab.evaluate('managed=>frames[0].run(managed)', name=='managed')
            result['count'] += pixels
            # Sample actual paint across the title seam, sidebar, stale iframe and reserve.
            if Image and name != 'managed':
                image = Image.open(io.BytesIO(tab.screenshot())).convert('RGB')
                for point in [(850, 20), (850, 45), (850, 46), (80, 300), (270, 60), (1650, 20)]:
                    rgb = image.getpixel(point)
                    if any(abs(x-y)>2 for x,y in zip(rgb, (67, 93, 120))):
                        raise AssertionError(f'Chat paint at {point}: {rgb}')
                    result['count'] += 1
                result['count'] += check_pixels(browser, page, Image)
            if shot:
                tab.screenshot(path=shot)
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
            self.send_header('Content-Security-Policy', "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; frame-src 'self'")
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
                        if not done.wait(150):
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
