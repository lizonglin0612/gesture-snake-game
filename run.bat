@echo off
REM ============================================================
REM   手势贪吃蛇 - 一键启动脚本 (Windows CMD 版)
REM   功能: 检测 Python / 装依赖 (清华源) / 启动游戏
REM ============================================================

chcp 65001 >nul
setlocal

echo.
echo ============================================
echo    手势识别贪吃蛇  -  一键启动
echo ============================================
echo.

REM ---- 1. 检测 Python ----
where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到 Python!
    echo.
    echo 请先安装 Python 3.8 或更高版本,并确保勾选 "Add Python to PATH"
    echo 下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo [1/3] Python 已就绪:
python --version
echo.

REM ---- 2. 检测依赖 ----
python -c "import cv2, mediapipe, numpy" >nul 2>&1
if not errorlevel 1 (
    echo [2/3] 依赖已安装,跳过安装步骤
    goto :run
)

echo [2/3] 首次运行,正在通过清华源安装依赖...
echo       (国内网络大概 1-2 分钟,海外网络会自动用默认源)
echo.

python -m pip install --upgrade pip ^
    -i https://pypi.tuna.tsinghua.edu.cn/simple ^
    --timeout 60
if errorlevel 1 goto :pip_fail

python -m pip install -r requirements.txt ^
    -i https://pypi.tuna.tsinghua.edu.cn/simple ^
    --upgrade --timeout 60
if errorlevel 1 goto :pip_fail

echo.
echo [OK] 依赖安装完成!
echo.

REM ---- 3. 启动游戏 ----
:run
echo [3/3] 启动游戏...
echo       (按 r 重新开始,按 q 退出,先点一下窗口获得焦点)
echo       (死后也可以张开五指 0.5 秒自动重开)
echo.
python snake_game.py

if errorlevel 1 (
    echo.
    echo [ERROR] 游戏异常退出,错误码: %errorlevel%
    echo 常见原因: 摄像头被占用 / 权限不足 / 依赖版本不对
    echo 详细排查请看 README.md 的"常见问题"章节
    echo.
)

endlocal
pause
exit /b 0

:pip_fail
echo.
echo [ERROR] pip 安装失败!
echo.
echo 试试手动执行:
echo   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
echo.
echo 或者换其他源:
echo   阿里:  https://mirrors.aliyun.com/pypi/simple
echo   腾讯:  https://mirrors.cloud.tencent.com/pypi/simple
echo   豆瓣:  https://pypi.doubanio.com/simple
echo.
pause
exit /b 1
