@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 正在生成新版本文档脱敏工具，历史版本将保留...
python build.py
if errorlevel 1 (
    echo 打包失败，请检查上方错误信息。
    pause
    exit /b 1
)
echo.
echo 打包完成，请查看当前目录下的版本化 exe 文件。
pause
