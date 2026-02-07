@echo off
chcp 65001 >nul
echo ====================================
echo 语音助手环境配置脚本
echo ====================================
echo.

:: 检查是否在 conda 环境
echo [1/5] 检查 conda 环境...
conda info >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到 conda，请先安装 Anaconda 或 Miniconda
    pause
    exit /b 1
)

:: 检查是否在 whisper 环境中
echo 当前 conda 环境: %CONDA_DEFAULT_ENV%
if "%CONDA_DEFAULT_ENV%" neq "whisper" (
    echo.
    echo 检测到不在 whisper 环境中，正在创建/切换环境...
    conda create -n whisper python=3.12 -y
    conda activate whisper
)

echo ✅ 环境检查通过
echo.

:: 安装 PyTorch (CPU 版本)
echo [2/5] 安装 PyTorch...
pip install torch==2.5.1 torchaudio==2.5.1 --index-url https://download.pytorch.org/whl/cpu
echo ✅ PyTorch 安装完成
echo.

:: 安装其他依赖
echo [3/5] 安装 Python 依赖包...
pip install -r requirements.txt
echo ✅ 依赖包安装完成
echo.

:: 检查 Ollama
echo [4/5] 检查 Ollama 安装...
ollama --version >nul 2>&1
if errorlevel 1 (
    echo ⚠️  未检测到 Ollama
    echo.
    echo 请手动安装 Ollama:
    echo 1. 访问 https://ollama.com/download
    echo 2. 下载并安装 Windows 版本
    echo 3. 安装后重启此脚本
    echo.
    pause
    exit /b 1
)
echo ✅ Ollama 已安装
echo.

:: 拉取模型
echo [5/5] 拉取 LLM 模型 (qwen2.5:7b)...
echo 这可能需要几分钟，请耐心等待...
ollama pull qwen2.5:7b
echo ✅ 模型下载完成
echo.

:: 创建必要的目录
if not exist "logs" mkdir logs
if not exist "cache" mkdir cache

echo ====================================
echo ✅ 环境配置完成！
echo ====================================
echo.
echo 下一步:
echo 1. 启动 Ollama 服务: ollama serve
echo 2. 运行语音助手: python -m voice_assistant.core.assistant
echo.
echo 按任意键退出...
pause >nul
