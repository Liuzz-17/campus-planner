@echo off
chcp 65001 >nul
title 大学学习规划 - 启动中
cd /d "%~dp0"
echo ==========================================
echo   大学学习规划 启动工具
echo ==========================================
echo.

:: --- 检查 Python ---
echo [1/3] 检查 Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo.
    echo [X] 错误：找不到 Python！
    echo.
    echo 解决方法：
    echo   1. 安装 Python 3.10+ (勾选 "Add to PATH")
    echo   2. 安装后重启电脑
    echo   3. 重新运行此文件
    echo.
    echo 下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)
python --version
echo [OK] Python 已找到
echo.

:: --- 检查并安装依赖 ---
echo [2/3] 检查依赖...
python -c "import streamlit" >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Streamlit 未安装，正在安装依赖...
    echo 这可能需要几分钟，请等待...
    echo.
    python -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo.
        echo [X] 依赖安装失败！请检查网络连接。
        echo 可手动运行: pip install -r requirements.txt
        pause
        exit /b 1
    )
    echo [OK] 依赖安装完成
) else (
    echo [OK] 依赖已就绪
)
echo.

:: --- 启动 ---
echo [3/3] 启动 Streamlit...
echo [i] 浏览器将自动打开
:: 清空旧数据文件中的格式问题
echo [i] 如果之前报错过，请手动删除 data 文件夹后重试
echo.
echo ==========================================
echo.

python -m streamlit run app.py --server.headless false --browser.gatherUsageStats false

:: 如果 Streamlit 启动失败
echo.
echo ==========================================
echo [X] Streamlit 启动失败，错误代码: %errorlevel%
pause
