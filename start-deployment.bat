@echo off
REM Wise Agent 部署启动脚本
REM 用于在电脑重启后快速恢复 ngrok 部署

echo ========================================
echo Wise Agent 部署启动脚本
echo ========================================
echo.

echo 步骤 1: 启动本地应用...
start "Wise Agent App" cmd /k "cd /d D:\wise\hf-space && D:\wise\.venv\Scripts\python app.py"

echo 等待应用启动 (5秒)...
timeout /t 5 /nobreak >nul

echo 步骤 2: 启动 ngrok 隧道...
start "ngrok Tunnel" cmd /k "cd /d C:\Users\yoga\AppData\Local\Microsoft\WindowsApps && ngrok.exe http 7860"

echo.
echo ========================================
echo 部署启动完成！
echo ========================================
echo.
echo 请在 ngrok 窗口中查看 Forwarding URL
echo 复制该 URL 即可访问应用
echo.
echo 注意：
echo - 保持两个窗口打开（应用窗口和 ngrok 窗口）
echo - 如果关闭窗口，URL 会失效
echo - ngrok 免费版 URL 每次重启会变化
echo.
pause
