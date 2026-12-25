# Stellaris: Gray（小灰 · 星环冷钢）— Antigravity 主题 & 透明悬浮侧边栏

<p align="center">
  <img src="plugins/stellaris-gray/assets/logo.svg" width="84" alt="Stellaris Gray Logo" />
</p>

灵感源自《群星（Stellaris）》L-星团纳米实体**小灰（Gray）**的定制 Antigravity 深色 UI 主题与宽屏全幅悬浮侧边栏套装。

## 壁纸与视觉预览

| Home 首页壁纸（`2560×1440` · 悬崖垂足仰望银河 + 首页遮罩亮度补偿） | Chat 对话壁纸（大远景巨构残骸深空孤影 · 柔光护眼不挡代码） |
| :---: | :---: |
| ![Home Wallpaper](plugins/stellaris-gray/assets/home-gray.webp) | ![Chat Wallpaper](plugins/stellaris-gray/assets/chat-gray.webp) |

### 核心特性
- **星环冷钢配色体系（全项通过 WCAG AA+ 高对比度校验）**：深空钢灰底色 `#10131a`、纳米霜白正文 `#e9edf5`（`15.8:1` 对比度）、星门冰蓝 `#89aee8` 与环带青蓝 `#7ec4cf` 语法高亮，辅以星尘浅紫 `#c4a7e7` 与遗迹暗金 `#dfb678`。
- **针对 Antigravity 渲染机制深度定制的双壁纸**：
  - **Home 首页**：针对首页内置纵向渐隐遮罩做了云海与银发剪影逆向提亮补偿，并对 `STELLARIS` 标题区做去雾锐化与 `homeGlow` 顶雾消除。
  - **Chat 对话页**：`opacity: 0.24` 低干扰深空底图 + 可选边缘轻量动态 SVG 纳米星尘微光（`nanite-dust.svg`，原生支持 `prefers-reduced-motion`）。
- **宽屏无接缝透明悬浮侧边栏（可选增强模块）**：
  - 基于 CSS `@container` 容器查询：当窗口宽度充足且右侧未停靠面板时（`40rem` 列 ≥ `1568px`、`48rem` 列 ≥ `1696px`、`60rem` 列 ≥ `1888px`），Home 与 Chat 壁纸全幅铺满整个窗口（`left: 0` 至 `right: 0`），左侧边栏化为全透明悬浮层，阅读列与输入框锁定全窗正中央，开关或拖拽侧边栏时正文 **0 像素位移**。
  - 窗口缩窄、开启分屏、打开内置浏览器或停靠右侧 Artifact 面板时，**自动回退为 `#0d1016` 常规实体分栏**，绝不压字。

---

## 一、 快速安装

直接前往右侧 **[Releases](https://github.com/ZH-Meow/Stellaris-Gray-Theme/releases)** 下载最新 `Stellaris-Gray-Theme-v1.0.0.zip` 解压（或 `git clone https://github.com/ZH-Meow/Stellaris-Gray-Theme.git`）：

### Windows 一键安装（推荐）
双击运行根目录下的 **`install-windows.bat`**。

### macOS / Linux / 命令行安装
```bash
node install.mjs
```

> **安装脚本会自动完成什么？**
> 1. 将原生主题插件安装至 `~/.gemini/config/plugins/stellaris-gray`。
> 2. **自动兼容与集成 Obsidian Prism（黑曜棱镜）**：若检测到已安装 `~/.gemini/config/plugins/obsidian-prism`，会先备份原样式表为 `.style.css.stellaris-gray.bak`，再幂等注入**「透明悬浮侧边栏 + 首页壁纸防塌缩与去顶雾补丁」**，自动重编译 `.bundle-cache/ch1.json` 并热刷新当前窗口，无需重启客户端即可生效！
> 3. 若只想安装原生主题与壁纸、不注入悬浮侧栏 CSS，运行：`node install.mjs --theme-only`。

---

## 二、 在 Antigravity 中启用主题

1. 打开 Antigravity，进入 **Settings > Appearance > Preset**（或在对话中点击 `customization://stellaris-gray`）。
2. 任选一档预设点击 **Apply**：
   - **`Stellaris: Gray (星环冷钢)`** *(推荐)*：首页遮罩提亮版壁纸 + 对话页壁纸 + 边缘动态纳米星尘。
   - **`Stellaris: Gray (星环冷钢 · 纯静)`**：同上，去除动态 SVG 星尘层，纯静态专注编码。
   - **`Stellaris: Gray (星环冷钢 · 原图直出)`**：首页采用未做底部遮罩逆向提亮的原图，风格更幽暗深沉。
   - **`Stellaris: Gray (星环冷钢 · 悬浮侧栏)`**：同首档配置，便于单独标记悬浮侧栏预设。

---

## 三、 未安装 Obsidian Prism 时如何开启透明悬浮侧边栏？

由于 Antigravity 原生主题插件（`themes/*.json`）目前仅开放颜色 Token 与壁纸配置、不直接加载外部布局 CSS，若未安装 Obsidian Prism 又想开启透明悬浮侧边栏：

1. 为 Antigravity 快捷方式添加启动参数：`--remote-debugging-port=0`，重启一次客户端。
2. 使用 Node.js 22+ 运行内置的零依赖独立守护脚本：
   ```bash
   # 单次挂载到当前窗口
   node floating-sidebar/inject-standalone.mjs

   # 或后台常驻监听（新建/刷新窗口自动挂载）
   node floating-sidebar/inject-standalone.mjs --watch
   ```
   *(若使用其他自定义 CSS 注入工具，也可直接加载 `floating-sidebar/overlay.css`。)*

---

## 四、 卸载与客户端升级回归测试

- **一键卸载**：Windows 双击 **`uninstall-windows.bat`**，或命令行执行 `node install.mjs --uninstall`（自动清理主题目录并无损移除 Obsidian Prism 中的悬浮侧栏样式块、热刷新恢复原貌）。
- **离线自动化布局自检（156 项断言）**：若后续 Antigravity 版本更新改动了工作台 DOM 选择器，可运行无头 Chrome 自检脚本快速定位需适配的节点：
  ```bash
  python floating-sidebar/check.py
  ```
