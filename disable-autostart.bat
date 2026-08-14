@echo off
REM 禁用 Wise Agent 开机自动启动

echo ========================================
echo 禁用 Wise Agent 开机自动启动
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

echo [信息] 正在删除计划任务...
echo.

schtasks /delete /tn "WiseAgentAutoStart" /f

if %errorlevel% equ 0 (
    echo.
    echo [成功] 计划任务已删除！
    echo.
    echo 开机自动启动已禁用。
    echo.
) else (
    echo.
    echo [错误] 计划任务删除失败！
    echo 可能任务不存在。
    echo.
)

pause
