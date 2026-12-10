@echo off
chcp 65001 >nul
echo ========================================
echo  凉山彝文 OCR 软件 - Windows 打包脚本
echo ========================================
echo.

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.9+
    pause
    exit /b 1
)

echo [1/4] 安装/更新打包依赖...
pip install -U pyinstaller pillow opencv-python-headless numpy psutil pyyaml PyQt6 -q
pip install paddlepaddle paddleocr -q

echo.
echo [2/4] 清理旧构建...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

echo.
echo [3/4] 开始打包（可能需要较长时间，请耐心等待）...
pyinstaller --noconfirm build_tools\LiangshanYiOCR.spec

echo.
echo [4/4] 打包完成！
echo.
echo 可执行文件位置: dist\LiangshanYiOCR\
echo 把整个 dist\LiangshanYiOCR 文件夹发给用户即可运行。
echo.
pause
