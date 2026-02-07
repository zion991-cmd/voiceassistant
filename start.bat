@echo off
chcp 65001 >nul

:: 激活 conda 环境
call conda activate whisper

:: 检查 Ollama 是否运行
tasklist /FI "IMAGENAME eq ollama.exe" 2>NUL | find /I /N "ollama.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo ✅ Ollama 已运行
) else (
    echo 🚀 启动 Ollama 服务...
    start /B ollama serve
    timeout /t 3 /nobreak >nul
)

:: 运行语音助手
echo 🎙️  启动语音助手...
echo.
python main.py

pause
