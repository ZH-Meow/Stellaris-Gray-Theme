@echo off
chcp 65001 >nul
title Stellaris: Gray (小灰 · 星环冷钢) 一键卸载
echo ========================================================
echo   Stellaris: Gray (小灰 · 星环冷钢) 卸载与还原向导
echo ========================================================
echo.
where node >nul 2>nul
if %errorlevel% neq 0 (
  if exist "%USERPROFILE%\.gemini\config\plugins\stellaris-gray" (
    rmdir /S /Q "%USERPROFILE%\.gemini\config\plugins\stellaris-gray"
    echo [✓] 已移除主题目录 %%USERPROFILE%%\.gemini\config\plugins\stellaris-gray
  )
  pause
  exit /b 0
)
node "%~dp0install.mjs" --uninstall
echo.
pause
