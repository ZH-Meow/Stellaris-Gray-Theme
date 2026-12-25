@echo off
chcp 65001 >nul
title Stellaris: Gray (小灰 · 星环冷钢) 一键安装
echo ========================================================
echo   Stellaris: Gray (小灰 · 星环冷钢) Antigravity 主题安装包
echo ========================================================
echo.
where node >nul 2>nul
if %errorlevel% neq 0 (
  echo [!] 未检测到 Node.js 环境，无法运行自动注入脚本。
  echo     正在为您直接复制原生主题插件到 %%USERPROFILE%%\.gemini\config\plugins\stellaris-gray ...
  xcopy /E /I /Y "%~dp0plugins\stellaris-gray" "%USERPROFILE%\.gemini\config\plugins\stellaris-gray" >nul
  echo [✓] 原生主题与壁纸复制完成！请在 Antigravity 设置 - Appearance - Preset 中启用。
  pause
  exit /b 0
)
node "%~dp0install.mjs"
echo.
pause
