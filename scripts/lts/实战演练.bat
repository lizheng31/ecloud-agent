@echo off
chcp 65001 >nul
setlocal

REM ==================== 配置区域 ====================
REM 请在此处填入你的完整 AK/SK

set ECLOUD_AK=WVG770HRR2GXK4CDOXPE
set ECLOUD_SK=请在此处填入完整的 SK

set ECLOUD_PROJECT_NAME=CIDC-RP-12
set ECLOUD_PROJECT_ID=0c041f0a3582abcd2fd2c01cc6c3ad5c

REM ==================== 执行区域 ====================
cd /d %~dp0

echo ================================================================================
echo 🎯 实战演练：从告警到日志的完整链路
echo ================================================================================
echo.
echo 配置信息:
echo   AK: %ECLOUD_AK%
echo   SK: %ECLOUD_SK:~0,4%...%ECLOUD_SK:~-4%
echo   区域：%ECLOUD_PROJECT_NAME%
echo.

if "%ECLOUD_SK%"=="请在此处填入完整的 SK" (
    echo ❌ 错误：请先在批处理文件中填入完整的 SK
    echo.
    echo 编辑 %~nx0 文件，将第 7 行的 SK 替换为你的完整 SK
    pause
    exit /b 1
)

echo 开始执行...
echo.

python 实战演练.py

echo.
pause
