@echo off
REM Wise Agent 静默启动脚本（用于计划任务）
REM 此脚本会在后台运行，不显示窗口

REM 启动本地应用（后台运行）
start /min "" "D:\wise\.venv\Scripts\python.exe" "D:\wise\hf-space\app.py"

REM 等待应用启动
timeout /t 5 /nobreak >nul

REM 启动 ngrok 隧道（后台运行）
start /min "" "C:\Users\yoga\AppData\Local\Microsoft\WindowsApps\ngrok.exe" http 7860

REM 脚本结束（窗口自动关闭）
