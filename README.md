# 🎙️ 本地语音助手 (多线程持续监听版 + 完整日志系统)

基于 fast-whisper + Ollama 本地模型 + Microsoft Edge TTS 的智能语音助手

> 💻 **本项目代码由 [CodeBuddy](https://codebuddy.ai) 生成**

## ✨ 核心特性

- 🎯 **持续监听**: 启动后自动持续监听麦克风，无需手动触发
- 🤫 **智能静音检测**: 连续静音 2 秒后自动停止录音并处理
- 👥 **说话人识别**: 基于 pyannote.audio 实现声纹验证，精准识别说话人
- 🔑 **声纹权限控制**: 只有激活的用户才能与助手对话，支持多用户切换
- 🆔 **唤醒词自动注册**: 使用 Porcupine 唤醒词时，自动检测并注册声纹（除非已保存）
- 🎤 **多种唤醒模式**:
  - Porcupine 音频唤醒词（<100ms 延迟，>95% 准确率）
  - 文本匹配唤醒词（支持模糊匹配和变体）
  - 直接对话模式（无需唤醒词）
- 🧵 **多线程处理**: 录音、识别、生成、播放并行处理，提高系统利用率
- 💾 **灵活存储**: 支持内存/临时文件两种音频中转方式（可配置）
- 🎨 **实时状态**: 界面实时显示监听状态、识别结果、AI回复
- 📝 **完整日志**: 内置日志系统，记录所有操作和错误
- 🔒 **完全本地**: 无需联网，保护隐私（TTS 和唤醒词除外）
- ⚡ **高效运行**: 最佳实践的多线程架构
- 📦 **模块化设计**: 采用 Python 包结构，便于维护和扩展
- 🧹 **智能文本整理**: 在语音识别后增加文本整理层，利用上下文修正识别错误，提高准确性
- 🧠 **对话历史记录**: LLM 支持上下文感知，保持对话连贯性，最多保存 50 轮历史记录

## 📋 系统要求

- Python 3.12
- Windows 10/11
- 麦克风
- 8GB+ RAM（推荐）
- (可选) NVIDIA 显卡用于 GPU 加速

## 🚀 快速开始

### 1. 环境准备

确保已安装:
- [Python 3.12](https://www.python.org/downloads/)
- [Anaconda/Miniconda](https://www.anaconda.com/)
- [Ollama](https://ollama.com/download)

### 2. 一键安装

```bash
setup.bat
```

### 3. 启动助手

**方式1: 使用主入口（推荐）**
```bash
python main.py
```

**方式2: 使用启动脚本**
```bash
start.bat
```

**方式3: 使用模块方式**
```bash
python -m voice_assistant.core.assistant
```

启动后会自动:
- 连接 Ollama 服务
- 加载 Whisper 模型
- 开始持续监听麦克风
- 创建日志目录

## 📁 项目结构

```
whisper/
├── voice_assistant/              # 主包目录
│   ├── __init__.py              # 包初始化，导出所有公共接口
│   ├── core/                    # 核心功能模块
│   │   ├── __init__.py         # 核心模块导出
│   │   ├── config.py           # 配置管理
│   │   ├── recorder.py         # 音频录制 + 静音检测 + Porcupine唤醒词
│   │   ├── recognizer.py       # 语音识别 (Whisper)
│   │   ├── llm_client.py      # LLM 客户端 (Ollama)
│   │   ├── tts_engine.py      # TTS 引擎 (Edge TTS)
│   │   ├── speaker_recognizer.py  # 说话人识别 (Pyannote)
│   │   ├── porcupine_wake_word.py # Porcupine 唤醒词引擎
│   │   └── assistant.py       # 主控制器（多线程控制）
│   └── utils/                   # 工具模块
│       ├── __init__.py         # 工具模块导出
│       └── logger.py           # 日志系统
│
├── speaker_profiles/            # 声纹数据库（自动生成）
│   └── speaker_embeddings.json # 声纹向量存储
│
├── tests/                       # 测试目录
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_logger.py
│   ├── test_audio_recorder.py
│   ├── test_speech_recognizer.py
│   ├── test_llm_client.py
│   ├── test_tts_engine.py
│   └── test_voice_assistant.py
│
├── main.py                      # 主入口（快速启动）
├── start.bat                    # Windows 启动脚本
├── setup.bat                    # 环境配置脚本
├── run_tests.py                 # 测试运行器
├── requirements.txt             # 依赖列表
├── README.md                    # 说明文档
├── TEST_README.md               # 测试文档
├── AUTO_REGISTER_GUIDE.md       # 声纹自动注册指南
├── SPEAKER_GUIDE.md             # 说话人识别指南
├── SPEAKER_QUICKSTART.md        # 说话人识别快速开始
├── PYANNOTE_ACCESS.md           # Pyannote 访问令牌获取
├── CREATE_TOKEN_GUIDE.md        # HuggingFace Token 创建指南
├── logs/                        # 日志目录（自动创建）
│   ├── VoiceAssistant_YYYY-MM-DD.log
│   ├── AudioRecorder_YYYY-MM-DD.log
│   ├── SpeechRecognizer_YYYY-MM-DD.log
│   ├── OllamaClient_YYYY-MM-DD.log
│   └── TTSEngine_YYYY-MM-DD.log
└── temp/                        # 临时文件目录（自动创建）
```

## 📊 日志系统

### 日志级别

| 级别 | 说明 | 示例 |
|--------|------|--------|
| DEBUG | 详细调试信息 | 音频数据大小、模型加载详情 |
| INFO | 一般信息 | 系统启动、识别结果、AI回复 |
| WARNING | 警告信息 | 未识别到语音、模型不存在 |
| ERROR | 错误信息 | 连接失败、识别失败 |
| CRITICAL | 严重错误 | 系统崩溃 |

### 日志输出

#### 控制台输出（彩色）

```
✅ INFO - 日志系统初始化完成，日志文件: logs/
✅ INFO - Ollama 服务连接成功
✅ INFO - 模型 'qwen2.5:7b' 已加载 (设备: 本地)
📥 INFO - 正在加载模型 'base'...
✅ INFO - 模型 'base' 加载成功 (设备: cpu)
✅ INFO - 系统初始化完成
✅ INFO - 系统启动完成
🎯 INFO - 语音助手已就绪，开始持续监听...
```

#### 文件输出（详细）

日志文件位置: `logs/{模块名}_YYYY-MM-DD.log`

```
2025-02-03 10:30:15 - VoiceAssistant - INFO - 日志系统初始化完成，日志文件: logs/
2025-02-03 10:30:15 - OllamaClient - INFO - ✅ Ollama 服务连接成功
2025-02-03 10:30:15 - OllamaClient - INFO - ✅ 模型 'qwen2.5:7b' 已加载 (设备: 本地)
2025-02-03 10:30:16 - SpeechRecognizer - INFO - 📥 正在加载模型 'base'...
2025-02-03 10:30:25 - SpeechRecognizer - INFO - ✅ 模型 'base' 加载成功 (设备: cpu)
2025-02-03 10:30:25 - VoiceAssistant - INFO - ✅ 系统初始化完成
2025-02-03 10:30:25 - VoiceAssistant - INFO - 🎯 语音助手已就绪，开始持续监听...
2025-02-03 10:30:25 - AudioRecorder - INFO - 🎤 开始录音
2025-02-03 10:30:25 - AudioRecorder - INFO - 👂 监听中...
```

### 日志记录的模块

1. **VoiceAssistant**: 主程序日志
   - 系统启动/停止
   - 对话流程
   - 资源清理

2. **AudioRecorder**: 音频录制日志
   - 录音开始/停止
   - 语音检测
   - 静音检测
   - 音频数据信息

3. **SpeechRecognizer**: 语音识别日志
   - 模型加载
   - 语音转录
   - 识别结果
   - 语言检测

4. **OllamaClient**: LLM 客户端日志
   - 服务连接
   - 模型检查
   - 对话请求
   - AI 回复

5. **TTSEngine**: 语音合成日志
   - TTS 合成
   - 播放控制
   - 音频文件操作

## 🎮 使用方法

### 自动化流程

#### 模式1: Porcupine 唤醒词模式（推荐）

1. **监听中**: 系统自动持续监听麦克风，每帧检测唤醒词
2. **唤醒词检测**: Porcupine 实时检测唤醒词（"jarvis" 或 "奔富"）
   - 检测到 → 提取声纹
     - 声纹已存在（相似度≥阈值）→ 使用已有声纹 → 验证并切换激活用户 → 回复"我在"
     - 声纹不存在 → 自动注册为新用户（"用户1"、"用户2"）→ 验证并切换激活用户 → 回复"我在"
   - 未检测到 ↓
3. **语音检测**: 检测到语音后自动开始录音
4. **静音停止**: 连续静音 2 秒后自动停止录音
5. **权限验证**: 验证说话人是否为激活用户（只有激活用户能对话）
6. **语音识别**: Whisper 识别语音为文本
7. **文本整理**: 使用大语言模型修正识别错误，利用上下文提高准确性
8. **AI 回复**: Ollama 生成本地模型回复
9. **语音播放**: Edge TTS 播放 AI 回复
10. **继续监听**: 自动返回监听状态

#### 模式2: 文本唤醒词模式

1. **监听中**: 系统自动持续监听麦克风
2. **语音检测**: 检测到语音后自动开始录音
3. **静音停止**: 连续静音 2 秒后自动停止录音
4. **语音识别**: Whisper 识别语音为文本
5. **触发词检测**: 检查文本中是否包含触发词（支持模糊匹配和变体）
   - 是 → 提取说话人声纹 → 验证并切换激活用户 → 回复"我在"
   - 否 ↓
6. **权限验证**: 验证说话人是否为激活用户
7. **文本整理**: 修正语音识别错误
8. **AI 回复**: Ollama 生成本地模型回复
9. **语音播放**: Edge TTS 播放 AI 回复
10. **继续监听**: 自动返回监听状态

#### 模式3: 直接对话模式

1. **监听中**: 系统自动持续监听麦克风
2. **语音检测**: 检测到语音后自动开始录音
3. **静音停止**: 连续静音 2 秒后自动停止录音
4. **语音识别**: Whisper 识别语音为文本
5. **文本整理**: 修正语音识别错误
6. **AI 回复**: Ollama 生成本地模型回复（与任何人对话，无需声纹验证）
7. **语音播放**: Edge TTS 播放 AI 回复
8. **继续监听**: 自动返回监听状态

### 界面显示示例

```
🎙️  语音助手启动中...
✅ INFO - 日志系统初始化完成，日志文件: logs/
✅ INFO - Ollama 服务连接成功
✅ INFO - 模型 'qwen2.5:7b' 已加载 (设备: 本地)
📥 INFO - 正在加载模型 'base'...
✅ INFO - 模型 'base' 加载成功 (设备: cpu)
✅ INFO - 系统初始化完成

📖 使用说明:
----------------------------------------------------------------------
系统会持续监听麦克风输入
静音检测: 连续静音 2.0 秒后自动停止录音
最小录音时长: 0.5 秒（避免误触发）
日志文件: logs/
----------------------------------------------------------------------
按 Ctrl+C 退出程序

[10:30:15] 🎯 语音助手已就绪，开始持续监听...
----------------------------------------------------------------------

[10:30:20] 👂 监听中...
✅ INFO - 🎯 检测到语音
[10:30:25] 🛑 监听完毕
✅ INFO - 🛑 录音停止 (时长: 3.52 秒)
[10:30:25] 🔄 正在识别语音...
✅ INFO - 录音完成 (时长: 3.52 秒，内存模式)
📝 INFO - 识别语言: zh (98.23%)
📝 INFO - 用户: 你好
[10:30:26] 📝 正在整理文本...
✅ INFO - 文本已整理: '你好' -> '你好'
[10:30:26] 🤖 AI 正在思考...
✅ INFO - 🤖 AI 正在思考...
✅ INFO - 🤖 助手: 你好！有什么我可以帮助你的吗？😊
[10:30:27] 🔊 正在合成语音...
✅ INFO - 🔊 正在合成语音...
✅ INFO - 语音合成完成 (时长: 2.13 秒, 模式: 内存模式)
[10:30:29] 👂 继续监听...
```

## ⚙️ 配置说明

### 配置文件位置

主配置文件位于: `voice_assistant/core/config.py`

### 主要配置项

```python
# 音频中转方式: "memory" (内存, 推荐) 或 "file" (临时文件)
AUDIO_TRANSFER_MODE = "memory"

# 静音检测配置
AUDIO_CONFIG = {
    "sample_rate": 16000,         # 采样率 (Whisper 需要 16kHz)
    "channels": 1,                 # 单声道
    "chunk": 1024,                # 音频块大小
    "silence_threshold": 300,     # 静音能量阈值 (0-32767)
    "silence_duration": 2.0,      # 静音持续时间 (秒)
    "min_recording_duration": 1.0, # 最小录音时长 (秒)
}

# Whisper 配置
WHISPER_CONFIG = {
    "model_size": "large-v3",      # 模型大小: tiny, base, small, medium, large, large-v2, large-v3
    "device": "cuda",              # cpu 或 cuda
    "compute_type": "float16",    # GPU推荐float16，CPU推荐int8
    "language": "zh",              # 语言: zh, en, auto
    "vad_filter": True,           # 启用语音活动检测
    "chunk_length": 60,            # 音频分块长度（秒）
}

# Ollama 配置
OLLAMA_CONFIG = {
    "model": "qwen2.5:7b",        # 模型名称: qwen2.5, llama3, mistral, deepseek
    "host": "http://localhost:11434",
    "options": {
        "temperature": 0.7,
        "top_p": 0.9,
        "num_predict": 500,       # 最大生成 token 数
    }
}

# 文本整理配置（用于修正语音识别结果）
CLEANUP_CONFIG = {
    "model": "qwen2.5:7b",        # 整理模型，可与主模型不同
    "host": "http://localhost:11434",
    "use_history": False,          # 是否使用对话历史进行文本整理
    "options": {
        "temperature": 0.3,        # 较低温度，确保整理结果稳定
        "top_p": 0.9,
        "num_predict": 200,        # 整理不需要太长输出
    }
}

# Edge TTS 配置
TTS_CONFIG = {
    "voice": "zh-CN-XiaoxiaoNeural",  # 中文女声
    "rate": "+0%",                     # 语速: -50% 到 +100%
    "pitch": "+0Hz",                   # 音调
    "volume": "+0%",                   # 音量
}

# 对话历史配置
HISTORY_CONFIG = {
    "max_history_items": 50,       # 最多保存的对话轮数
    "enabled": True,              # 是否启用历史记录
}

# 界面配置
UI_CONFIG = {
    "show_timestamp": True,       # 显示时间戳
    "clear_screen": True,         # 每次对话后清屏
    "show_debug_info": False,     # 显示调试信息
}

# 说话人识别配置
SPEAKER_CONFIG = {
    "enabled": True,                      # 是否启用说话人识别
    "model": "pyannote/speaker-diarization-community-1",
    "device": "cuda",                    # cuda 或 cpu
    "verify_threshold": 0.55,           # 声纹验证阈值 (0-1)
    "auto_register": True,              # 是否自动注册未知说话人
    "save_to_disk": False,               # 是否保存声纹到磁盘（False=仅内存）
    "huggingface_token": "your_token",   # Hugging Face Token
}

# 助手配置
ASSISTANT_CONFIG = {
    "name": "奔赴同学",                  # 助手名称
    "enable_trigger_word": True,         # 是否启用触发词检测（False=直接对话模式）
    "trigger_word_mode": "porcupine",    # 触发词模式: "text" 或 "porcupine"
    "trigger_word": "奔赴同学",          # 触发词（text模式使用）
    "trigger_variants": ["奔富", "奔赴", "本服", "崩服", "jarvis", "奔赴同学", "本服同学", "崩服同学"],
    "trigger_match_threshold": 0.6,      # 模糊匹配阈值（text模式使用）
    "porcupine_keywords": ["jarvis", "奔富"],  # Porcupine 唤醒词列表
    "porcupine_sensitivities": [0.5, 0.5],      # Porcupine 灵敏度（0-1）
    "porcupine_access_key": "your_key",         # Porcupine Access Key
    "response": "我在",                  # 响应语
}
```

### 对话历史配置

系统自动维护对话历史记录，用于：
1. **文本整理**: 修正语音识别错误，理解指代关系（可选）
2. **LLM对话**: 保持对话连贯性，提供上下文感知

默认配置：
- 最多保存 **50 轮** 对话历史
- 历史记录格式: `[(用户消息, 助手回复), ...]`
- 自动清理旧记录，保持最新对话

修改历史记录配置（在 `voice_assistant/core/config.py` 中）:
```python
HISTORY_CONFIG = {
    "max_history_items": 50,  # 改为保存50轮历史
    "enabled": True,           # 是否启用历史记录
}
```

如需禁用历史记录，将 `enabled` 设为 `False`。

### 唤醒词模式配置

系统支持三种唤醒词模式，可在 `voice_assistant/core/config.py` 中配置：

#### 1. Porcupine 唤醒词模式（推荐）
```python
ASSISTANT_CONFIG = {
    "enable_trigger_word": True,
    "trigger_word_mode": "porcupine",
    "porcupine_keywords": ["jarvis", "奔富"],
    "porcupine_sensitivities": [0.5, 0.5],
    "porcupine_access_key": "your_access_key",  # 从 Picovoice 获取
}
```

**特点**:
- 音频级别唤醒词检测，延迟 < 100ms
- 准确率 > 95%
- 支持"jarvis"和"奔富"两个唤醒词
- 需要注册 Picovoice 账户获取 Access Key

**获取 Access Key**:
1. 访问 [Picovoice Console](https://console.picovoice.ai/)
2. 注册账号并登录
3. 创建 Access Key
4. 在控制台中添加"jarvis"和"奔富"两个唤醒词
5. 复制 Access Key 到配置文件

#### 2. 文本唤醒词模式
```python
ASSISTANT_CONFIG = {
    "enable_trigger_word": True,
    "trigger_word_mode": "text",
    "trigger_word": "奔赴同学",
    "trigger_variants": ["奔富", "奔赴", "本服", "崩服", "jarvis", "奔赴同学"],
    "trigger_match_threshold": 0.6,
}
```

**特点**:
- 基于语音识别后的文本匹配
- 支持模糊匹配和变体
- 无需额外服务，完全本地运行
- 延迟较高（需等待语音识别完成）

#### 3. 直接对话模式
```python
ASSISTANT_CONFIG = {
    "enable_trigger_word": False,
}
```

**特点**:
- 无需唤醒词，任何人都可以直接对话
- 声纹识别功能不执行
- 最快的响应速度
- 适合私密环境或单人使用

### 声纹识别配置

声纹识别仅在启用唤醒词时才激活：

```python
SPEAKER_CONFIG = {
    "enabled": True,                      # 启用声纹识别
    "verify_threshold": 0.55,             # 声纹验证阈值
    "auto_register": True,                # 自动注册新用户
    "save_to_disk": False,                # 保存到磁盘（False=仅内存）
    "huggingface_token": "your_token",    # Pyannote 访问令牌
}
```

**获取 HuggingFace Token**:
- 参考文档: `PYANNOTE_ACCESS.md`

### 说话人识别

声纹识别功能仅在启用唤醒词时才激活。

#### 触发词逻辑

使用触发词控制系统，支持三种场景：

| 场景 | 行为 | 响应 |
|------|------|------|
| 首次触发 | 记录说话人声纹，设为激活用户，清空历史 | "我在" |
| 同一用户再次触发 | 恢复对话历史，继续对话 | "我在" |
| 不同用户触发 | 暂存当前对话，切换到新用户，清空历史 | "我在" |

#### 权限控制

- **只有激活用户**的声音会被处理
- 其他用户说话会被自动忽略
- 激活用户可以通过说唤醒词来切换

#### 详细文档
- 声纹自动注册指南: `AUTO_REGISTER_GUIDE.md`
- 说话人识别指南: `SPEAKER_GUIDE.md`
- 快速开始: `SPEAKER_QUICKSTART.md`
- Pyannote Token 获取: `PYANNOTE_ACCESS.md`

### 日志配置

日志系统自动创建，无需额外配置。日志文件位置：

- 默认目录: `logs/`
- 文件命名: `{模块名}_YYYY-MM-DD.log`
- 自动按天分割日志
- 支持多模块独立日志

## 🏗️ 架构设计

### 整体流程

```
启动程序
    ↓
初始化各模块 (Config → Recorder → Recognizer → LLM → TTS → SpeakerRecognizer → Porcupine)
    ↓
进入主循环监听
    ↓
┌─────────────────────────────────────────┐
│ 1. 录音监听                            │
│    - 实时采集音频流                     │
│    - VAD 检测语音活动                   │
│    - Porcupine 实时检测唤醒词（如启用） │
│    - 静音检测（连续静音N秒停止）         │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 2. 处理音频数据                         │
│   - 普通语音: 返回音频数据               │
│   - 唤醒词: 触发声纹验证逻辑            │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 3. 启动处理线程                          │
│    _process_conversation(audio_data)     │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 步骤1: 语音识别 (Whisper)               │
│    recognizer.transcribe()              │
│    → 将音频转换为文本                    │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 步骤2: 声纹验证 (Pyannote)              │
│    仅当 enable_trigger_word = True      │
│    speaker_recognizer.verify_speaker()   │
│    → 返回 speaker_id + similarity        │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 步骤3: 触发词检测 (仅文本模式)           │
│    _check_trigger_word(user_text)        │
│    - 精确匹配                            │
│    - 模糊匹配                            │
│    - 变体匹配                            │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 步骤4: 权限检查 (仅触发词模式)           │
│    检查 speaker_id 是否为激活用户         │
│    - UNKNOWN → 拒绝                      │
│    - 非激活用户 → 拒绝                   │
│    - 激活用户 → 继续                    │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 步骤5: 文本整理 (Ollama)                │
│    llm.cleanup_text(text, history)      │
│    → 修正语音识别错误                    │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 步骤6: LLM生成回复 (Ollama)              │
│    llm.chat(text, history)               │
│    → 调用 Ollama 服务                    │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 步骤7: 语音合成播放 (Edge TTS)           │
│    tts.synthesize_and_play(response)     │
│    → 播放 AI 回复                        │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│ 步骤8: 更新对话历史                       │
│    _update_conversation_history()        │
│    → 保存用户+助手回复                   │
└─────────────────────────────────────────┘
    ↓
返回主循环继续监听
```

### 多线程架构

```
主线程 (持续监听)
    ↓
    ├─ 录音循环 (AudioRecorder)
    │   ├─ 实时采集音频流
    │   ├─ VAD 语音活动检测
    │   ├─ Porcupine 唤醒词检测（每帧）
    │   └─ 静音检测
    │
    └─ 处理线程 (每次对话启动)
        ├─ 语音识别 (SpeechRecognizer)
        │   └─ Whisper 转文字
        ├─ 声纹验证 (SpeakerRecognizer)
        │   └─ Pyannote 验证声纹
        ├─ 文本整理 (OllamaClient)
        │   └─ 修正识别错误
        ├─ LLM 生成 (OllamaClient)
        │   └─ 生成回复
        └─ 语音合成播放 (TTSEngine)
            └─ 播放回复
```

### 日志流程

```
操作发生
    ↓
Logger 记录
    ↓
    ├─ 控制台: 彩色输出 (INFO 及以上)
    └─ 文件: 完整日志 (所有级别)
        └─ 按模块分类存储
```

## 🔍 日志分析

### 查看实时日志

```bash
# Windows PowerShell
Get-Content logs/VoiceAssistant_*.log -Wait -Tail 20

# Windows CMD (使用 tail 工具)
tail -f logs/VoiceAssistant_2025-02-03.log
```

### 查找错误日志

```bash
# 搜索所有 ERROR
findstr /C:"ERROR" /S /I logs\*.log

# 搜索特定模块的日志
findstr /C:"SpeechRecognizer" logs/SpeechRecognizer_*.log
```

## 👥 多用户语音识别

### 说话人分离能力

系统基于 **pyannote.audio** 实现说话人分离功能，支持多人同时说话的场景：

**核心优势**:
- ✅ 精准分离：能区分不同说话人的语音段
- ✅ 混音处理：多人同时说话时也能准确识别
- ✅ 声纹验证：只有激活用户的声音会被处理
- ✅ 无缝切换：支持多用户按需切换

### 触发词"jarvis"

使用触发词控制系统：

| 场景 | 行为 | 响应 |
|------|------|------|
| 首次触发 | 记录说话人声纹，设为激活用户 | "我在" |
| 同一用户再次触发 | 恢复对话历史，继续对话 | "我在" |
| 不同用户触发 | 暂存当前对话，切换到新用户 | "我在" |

### 权限控制

- **只有激活用户**的声音会被处理
- 其他用户说话会被自动忽略
- 激活用户可以通过说"jarvis"来切换

### 配置

```python
# voice_assistant/core/config.py

SPEAKER_CONFIG = {
    "enabled": True,              # 是否启用说话人识别
    "model": "pyannote/speaker-diarization-community-1",
    "device": "cuda",            # cuda 或 cpu
    "verify_threshold": 0.7,      # 声纹验证阈值 (0-1)
    "auto_register": True,        # 是否自动注册未知说话人
    "huggingface_token": "your_token",  # Hugging Face Token
}

ASSISTANT_CONFIG = {
    "name": "jarvis",
    "trigger_word": "jarvis",
    "response": "我在",
}
```

## 🔧 高级配置

### 1. 启用调试日志

```python
# voice_assistant/core/config.py
UI_CONFIG = {
    "show_debug_info": True,  # 启用调试信息
}
```

这将输出更多详细日志，包括：
- 音频数据大小
- 模型加载详情
- 识别原文
- AI 回复原文

### 2. 调整日志级别

修改 `voice_assistant/utils/logger.py`:

```python
# 控制台只显示 WARNING 及以上
console_handler.setLevel(logging.WARNING)

# 文件只记录 ERROR 及以上
file_handler.setLevel(logging.ERROR)
```

### 3. 自定义文本整理模型

文本整理模型用于修正语音识别错误，可以根据需要调整：

```python
# voice_assistant/core/config.py
CLEANUP_CONFIG = {
    "model": "gemma3:1b",          # 整理模型，可与主模型不同
    "host": "http://localhost:11434",
    "options": {
        "temperature": 0.3,        # 较低温度，确保整理结果稳定
        "top_p": 0.9,
        "num_predict": 200,        # 整理不需要太长输出
    }
}

# 调整整理提示词
CLEANUP_PROMPT = """你是一个文本整理助手..."""
```

调整建议：
- **提高准确性**: 降低 temperature (如 0.1)，减少随机性
- **处理长文本**: 增加 num_predict (如 500)
- **使用更强模型**: 使用更大的模型如 "qwen2.5:7b"

### 4. 自定义日志格式

修改 `voice_assistant/utils/logger.py` 中的格式化器：

```python
console_format = ColoredFormatter(
    '%(asctime)s - %(levelname)s - %(message)s',  # 添加时间戳
    datefmt='%H:%M:%S'
)
```

## 🐛 常见问题

### 1. 找不到日志文件

**原因**: 日志目录未创建

**解决**: 确保程序有写入权限，日志会在首次运行时自动创建

### 2. 日志显示乱码

**原因**: 终端编码问题

**解决**:
```bash
# Windows 设置 UTF-8
chcp 65001
```

### 3. 无法检测到语音

**原因**: 麦克风音量太低或阈值太高

**解决**:
```python
AUDIO_CONFIG = {
    "silence_threshold": 200,  # 降低阈值
}
```

### 4. 录音立即停止

**原因**: 最小录音时长设置太长

**解决**:
```python
AUDIO_CONFIG = {
    "min_recording_duration": 0.3,  # 缩短最小时长
}
```

## 📊 性能优化

### GPU 加速配置

如果你有 NVIDIA 显卡（如 A2000），可以启用 GPU 加速：

**修改配置文件** (`voice_assistant/core/config.py`):
```python
WHISPER_CONFIG = {
    "device": "cuda",           # 启用 GPU 加速
    "compute_type": "float16",  # GPU 推荐 float16
}
```

**安装 CUDA 版本的 PyTorch**:
```bash
# CUDA 12.1 (适用于大多数现代 NVIDIA 显卡）
pip install torch==2.5.1+cu121 torchaudio==2.5.1+cu121 --index-url https://download.pytorch.org/whl/cu121
```

**检查 GPU 是否可用**:
```python
import torch
print(f"CUDA 可用: {torch.cuda.is_available()}")
print(f"GPU 数量: {torch.cuda.device_count()}")
print(f"GPU 名称: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'N/A'}")
```

### 内存模式 vs 文件模式

| 模式 | 优点 | 缺点 | 适用场景 |
|------|------|------|----------|
| memory | 速度快，无磁盘 I/O | 占用内存 | 推荐，大多数场景 |
| file | 内存占用低 | 磁盘 I/O 开销 | 内存受限环境 |

### 推荐配置组合

**GPU 加速 (推荐 - NVIDIA A2000)**:
```python
AUDIO_TRANSFER_MODE = "memory"
WHISPER_CONFIG = {
    "device": "cuda",
    "compute_type": "float16",
    "model_size": "small"
}
OLLAMA_CONFIG = {"options": {"num_predict": 500}}
```

**快速响应 (CPU)**:
```python
AUDIO_TRANSFER_MODE = "memory"
WHISPER_CONFIG = {"model_size": "tiny", "compute_type": "int8"}
OLLAMA_CONFIG = {"options": {"num_predict": 200}}
```

**高质量 (CPU)**:
```python
AUDIO_TRANSFER_MODE = "memory"
WHISPER_CONFIG = {"model_size": "small", "compute_type": "float16"}
OLLAMA_CONFIG = {"options": {"num_predict": 500}}
```

**低配置设备**:
```python
AUDIO_TRANSFER_MODE = "file"
WHISPER_CONFIG = {"model_size": "tiny"}
OLLAMA_CONFIG = {"model": "phi3:mini"}
```

## 🧪 测试

### 单元测试

项目包含完整的单元测试套件，覆盖所有核心模块：

**运行所有测试**:
```bash
python run_tests.py
```

**运行特定模块**:
```bash
python run_tests.py --module test_config
```

**测试覆盖**:
- 配置文件: 16 个测试
- 日志系统: 28 个测试
- 音频录制: 16 个测试
- 语音识别: 13 个测试
- LLM 客户端: 16 个测试
- TTS 引擎: 15 个测试
- 语音助手: 13 个测试

**总计**: 117 个单元测试

详细测试文档请查看: [TEST_README.md](TEST_README.md)

### 功能测试

#### 1. 测试麦克风

```python
python -c "from voice_assistant.core.recorder import AudioRecorder; r = AudioRecorder(); r.start_continuous_recording(); input('按回车停止'); audio = r.process_audio_stream(); print(audio)"
```

#### 2. 测试语音识别

```python
python -c "from voice_assistant.core.recognizer import SpeechRecognizer; s = SpeechRecognizer(); print(s.transcribe('test.wav'))"
```

#### 3. 测试 LLM

```python
python -c "from voice_assistant.core.llm_client import OllamaClient; c = OllamaClient(); print(c.chat('你好'))"
```

#### 4. 测试 TTS

```python
python -c "from voice_assistant.core.tts_engine import TTSEngine; t = TTSEngine(); t.synthesize_and_play('你好')"
```

#### 5. 测试日志系统

```python
python -c "from voice_assistant.utils.logger import get_logger; log = get_logger('Test'); log.info('测试日志'); log.error('测试错误')"
```

## 📝 API 参考

### 从包导入

```python
from voice_assistant import (
    Config,
    AudioRecorder,
    SpeechRecognizer,
    OllamaClient,
    TTSEngine,
    VoiceAssistant,
    get_logger
)
```

### Logger 类

```python
from voice_assistant.utils.logger import get_logger

logger = get_logger("MyModule")

# 基础日志方法
logger.debug("调试信息")
logger.info("一般信息")
logger.warning("警告信息")
logger.error("错误信息")
logger.critical("严重错误")
logger.exception("异常信息")

# 便捷方法
logger.system_start("模块名")
logger.system_ready()
logger.system_stop()
logger.voice_detected()
logger.silence_detected(duration)
logger.recording_start()
logger.recording_stop(duration)
logger.transcribing()
logger.transcribed(text, lang, prob)
logger.llm_thinking()
logger.llm_response(response)
logger.tts_synthesizing()
logger.tts_complete(duration, mode)
logger.status_listening()
logger.status_processing()
logger.status_continue()
logger.model_loaded(name, device)
logger.model_loading(name)
logger.connection_success(service)
logger.connection_failed(service, error)
logger.file_deleted(filename)
logger.error_occurred(error_type, error_msg)
```

## 🔄 更新日志

### v4.0.0 (Porcupine 唤醒词集成版)
- ✅ 集成 Porcupine 唤醒词引擎（<100ms 延迟，>95% 准确率）
- ✅ 支持三种唤醒模式：Porcupine 音频唤醒、文本唤醒、直接对话
- ✅ 优化架构：录音 → Porcupine 唤醒词检测 → 语音识别 → 声纹验证
- ✅ 唤醒词支持"jarvis"和"奔富"两个关键词
- ✅ 声纹识别仅在启用唤醒词时激活
- ✅ 完全模块化设计，各层可独立替换
- ✅ 所有配置统一管理在 config.py

### v3.1.0 (文本整理层版)
- ✅ 增加智能文本整理层，修正语音识别错误
- ✅ 支持上下文感知，利用对话历史理解指代关系
- ✅ 独立整理模型配置，可单独调整参数
- ✅ 优化 Whisper 配置，增加 chunk_length 改善长音频识别
- ✅ 增加 LLM 对话历史记录功能，保持对话连贯性

### v3.0.0 (模块化重构版)
- ✅ 重构为 Python 包结构
- ✅ 采用最佳实践的目录组织
- ✅ 分离核心模块和工具模块
- ✅ 统一的导入接口
- ✅ 向后兼容性支持
- ✅ 完整的日志系统
- ✅ 117 个单元测试

### v2.1 (日志系统版)
- ✅ 完整的日志系统
- ✅ 模块化日志记录
- ✅ 彩色控制台输出
- ✅ 按天分割日志文件
- ✅ 支持多模块独立日志
- ✅ 日志级别管理
- ✅ 调试信息支持

### v2.0 (多线程版)
- ✅ 持续监听，无需手动触发
- ✅ 智能静音检测
- ✅ 多线程处理，提高利用率
- ✅ 支持内存/文件两种模式
- ✅ 实时状态显示
- ✅ 自动化流程

### v1.0 (快捷键版)
- 快捷键控制
- 手动触发录音

## 📝 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

---

**提示**: 日志文件会自动按天分割，建议定期清理旧日志以节省磁盘空间。
