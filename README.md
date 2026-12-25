# Stellaris: Gray（小灰 · 星环冷钢）— Antigravity 主题 & 透明悬浮侧边栏

<p align="center">
  <img src="plugins/stellaris-gray/assets/logo.svg" width="84" alt="Stellaris Gray Logo" />
</p>

灵感源自《群星（Stellaris）》L-星团纳米实体**小灰（Gray）**的定制 Antigravity 深色 UI 主题与宽屏全幅悬浮侧边栏套装。

## 壁纸与视觉预览

| Home 首页壁纸 | Chat 对话壁纸 |
| :---: | :---: |
| ![Home Wallpaper](plugins/stellaris-gray/assets/home-gray.webp) | ![Chat Wallpaper](plugins/stellaris-gray/assets/chat-gray.webp) |

### 核心特性
- **星环冷钢配色体系（全项通过 WCAG AA+ 高对比度校验）**：深空钢灰底色 `#10131a`、纳米霜白正文 `#e9edf5`（`15.8:1` 对比度）、星门冰蓝 `#89aee8` 与环带青蓝 `#7ec4cf` 语法高亮，辅以星尘浅紫 `#c4a7e7` 与遗迹暗金 `#dfb678`。
- **针对 Antigravity 渲染机制深度定制的双壁纸**：
  - **Home 首页**：针对首页内置纵向渐隐遮罩做了云海与银发剪影逆向提亮补偿，并对 `STELLARIS` 标题区做去雾锐化与 `homeGlow` 顶雾消除。
  - **Chat 对话页**：`opacity: 0.24` 低干扰深空底图 + 对话列边缘轻量动态 SVG 纳米星尘微光（`nanite-dust.svg`，原生支持 `prefers-reduced-motion`）。
- **两档预设一键切换「常规侧栏 / 宽屏透明悬浮侧栏」**：
  - 选择 **`Stellaris: Gray (星环冷钢)`**：保持传统实体侧边栏布局。
  - 选择 **`Stellaris: Gray (星环冷钢 · 悬浮侧栏)`**：在 Home 或 Chat 有壁纸、主分栏宽度 `>= 1152px` 且阅读宽度为 `40rem`、`48rem` 或 `60rem` 时启用悬浮。低于断点、全文宽 `100%`、分屏、内置浏览器穿孔、右侧面板停靠或最大化时保留原生分栏。

原生 Flex Fill 保留实际剩余宽度。两个容器分别测量主分栏和剩余空间，得到 `--sg-frame-width` 与 `--sg-occupied`。只有 `.agy-sheet` 用负边距向左铺展，让壁纸覆盖全幅。正文和输入框优先居中，空间不足时先向右避让，再同步缩窄。以 `48rem`、16px 字号、零卡片间距为例，1200px 窗口下将侧栏从 256px 拖至 456px，正文从 768px 缩至 720px。

对话列壁纸和导航轨道跟随安全区；周期表流内抽屉不会伸入侧栏下方。模型菜单外层取消重复入场动画，保留其他弹层动效。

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
> 2. **自动兼容与集成 Obsidian Prism（黑曜棱镜）**：若检测到已安装 `~/.gemini/config/plugins/obsidian-prism`，会先备份原样式表为 `.style.css.stellaris-gray.bak`，再幂等注入**「透明悬浮侧边栏 + 首页壁纸防塌缩与去顶雾补丁」**，自动重编译 `.bundle-cache.json` 并平滑热重启后台守护进程刷新当前窗口，无需重启客户端即可永久生效！
> 3. 先运行 `node install.mjs --dry-run` 可预演旧版全局 Home 规则迁移、重复注入和 ASCII 校验，不写入插件或缓存。首页去雾仅作用于带壁纸的页面。
> 4. 若只想安装原生主题与壁纸、不注入悬浮侧栏 CSS，运行：`node install.mjs --theme-only`。

---

## 二、 在 Antigravity 中启用与切换预设

打开 Antigravity，进入 **Settings > Appearance > Preset**（或在对话中点击 `customization://stellaris-gray`），按需选择其中一档点击 **Apply**：

- **`Stellaris: Gray (星环冷钢 · 悬浮侧栏)`**：开启宽屏全幅壁纸 + 透明悬浮侧边栏（窄窗或停靠右侧面板时自动回退为实体侧栏）。
- **`Stellaris: Gray (星环冷钢)`**：使用常规固定实体侧边栏。

---

## 三、 未安装 Obsidian Prism 时如何开启透明悬浮侧边栏？

由于 Antigravity 原生主题插件（`themes/*.json`）目前仅开放颜色 Token 与壁纸配置、不直接加载外部布局 CSS，若未安装 Obsidian Prism 又想使用 **`Stellaris: Gray (星环冷钢 · 悬浮侧栏)`** 的透明悬浮效果：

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
- **离线自动化布局自检（13,927 项断言）**：在装有 Antigravity 2.43.1 和 Chrome 的 Windows 上运行。覆盖 1000–3200px 视口、0–456px 侧栏、双预设、Home/Chat 切换及菜单、抽屉逐帧几何检查：
  ```bash
  python floating-sidebar/check.py
  ```
