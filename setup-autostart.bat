@echo off
REM 设置 Wise Agent 开机自动启动
REM 需要以管理员权限运行

echo ========================================
echo Wise Agent 开机自动启动设置
echo ========================================
echo.

REM 检查管理员权限
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 需要以管理员权限运行此脚本！
    echo.
    echo 请右键点击此文件，选择"以管理员身份运行"
    echo.
    pause
    exit /b 1
)

echo [信息] 正在创建计划任务...
echo.

REM 删除已存在的任务（如果存在）
schtasks /delete /tn "WiseAgentAutoStart" /f >nul 2>&1

REM 创建新的计划任务
REM /sc ONLOGON - 用户登录时运行
REM /delay 0000:30 - 延迟30秒（等待网络就绪）
REM /rl HIGHEST - 以最高权限运行
REM /f - 强制创建（覆盖已存在的任务）

schtasks /create ^
    /tn "WiseAgentAutoStart" ^
    /tr "\"D:\wise\start-deployment-silent.bat\"" ^
    /sc ONLOGON ^
    /delay 0000:30 ^
    /rl HIGHEST ^
    /f

if %errorlevel% equ 0 (
    echo.
    echo [成功] 计划任务创建成功！
    echo.
    echo 任务详情：
    echo   - 任务名称: WiseAgentAutoStart
    echo   - 触发条件: 用户登录时
    echo   - 延迟时间: 30秒（等待网络就绪）
    echo   - 执行脚本: D:\wise\start-deployment-silent.bat
    echo.
    echo 下次重启电脑后，应用将自动启动。
    echo.
    echo 如需禁用，运行: disable-autostart.bat
    echo 如需手动测试，运行: schtasks /run /tn "WiseAgentAutoStart"
    echo.
) else (
    echo.
    echo [错误] 计划任务创建失败！
    echo.
)

pause
