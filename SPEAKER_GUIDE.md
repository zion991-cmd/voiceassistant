# 声纹识别集成指南

## 功能说明

本项目已集成 `pyannote.audio`，提供以下声纹识别功能：

1. **说话人分离 (Speaker Diarization)** - 区分音频中的不同说话人
2. **声纹注册 (Speaker Registration)** - 注册用户的声纹特征
3. **声纹验证 (Speaker Verification)** - 验证当前说话人身份
4. **说话人分离+文本** - 将说话人标签与 Whisper 识别结果结合
5. **主程序集成** - 语音助手会自动标注说话人身份

## 安装步骤

### 1. 安装依赖

```bash
conda activate fast-whisper
pip install pyannote.audio==4.0.3
```

### 2. 获取 Hugging Face Token

**注意**: pyannote 的预训练模型需要授权才能使用

1. 访问 [Hugging Face Token 页面](https://hf.co/settings/tokens)
2. 创建一个 `read` 权限的 token
3. 访问 [pyannote/speaker-diarization-community-1](https://huggingface.co/pyannote/speaker-diarization-community-1)
4. 接受用户协议（阅读并同意条款）

### 3. 设置环境变量

**Windows CMD:**
```bash
set HUGGINGFACE_TOKEN=your_token_here
```

**Windows PowerShell:**
```powershell
$env:HUGGINGFACE_TOKEN="your_token_here"
```

**永久设置（推荐）:**
```powershell
# 设置用户级环境变量
[System.Environment]::SetEnvironmentVariable('HUGGINGFACE_TOKEN', 'your_token_here', [System.EnvironmentVariableTarget]::User)
```

## 使用方法

### 1. 快速注册声纹（推荐）

使用麦克风快速注册声纹：

```bash
python register_speaker.py
```

按照提示输入说话人标识（如 "伟哥"），选择录音时长，然后按回车开始录制。

### 2. 测试声纹识别

```bash
python test_speaker_recognizer.py
```

进入交互式测试菜单：

```
============================================================
  声纹识别模块测试工具
============================================================

请选择操作:
  1. 说话人分离测试
  2. 注册新说话人
  3. 验证说话人
  4. 说话人分离 + 文本识别
  5. 列出已注册说话人
  6. 删除说话人
  0. 退出
```

### 3. 在主程序中启用声纹识别

#### 启用声纹识别

修改 `voice_assistant/core/config.py`:

```python
SPEAKER_CONFIG: Dict[str, Any] = {
    "enabled": True,  # 启用说话人识别
    "model": "pyannote/speaker-diarization-community-1",
    "device": "cuda",
    "verify_threshold": 0.7,
    "auto_register": False,
}
```

### 2. Python 代码示例

#### 说话人分离

```python
from voice_assistant import SpeakerRecognizer

recognizer = SpeakerRecognizer()
recognizer.load_pipeline()

# 分离音频中的说话人
results = recognizer.diarize("audio.mp3")

for result in results:
    print(f"{result['start']:.1f}s-{result['end']:.1f}s: {result['speaker']}")
```

#### 注册声纹

```python
from voice_assistant import SpeakerRecognizer

recognizer = SpeakerRecognizer()

# 注册"伟哥"的声纹（建议使用 10-30 秒纯净语音）
success = recognizer.register_speaker("recording.wav", "伟哥")

if success:
    print("声纹注册成功")
```

#### 验证说话人

```python
from voice_assistant import SpeakerRecognizer

recognizer = SpeakerRecognizer()

# 验证当前说话人
speaker_id, similarity = recognizer.verify_speaker("current_audio.wav")

if speaker_id != "UNKNOWN":
    print(f"识别说话人: {speaker_id} (相似度: {similarity:.3f})")
else:
    print("未知说话人")
```

#### 说话人分离 + 文本识别

```python
from voice_assistant import SpeakerRecognizer, SpeechRecognizer

# 初始化
recognizer = SpeakerRecognizer()
whisper = SpeechRecognizer()

# 获取 Whisper 文本识别结果
text_segments = whisper.transcribe_with_timestamps("audio.mp3")

# 结合说话人分离
results = recognizer.diarize_with_text("audio.mp3", text_segments)

# 打印结果
for result in results:
    print(f"[{result['speaker']}] {result['text']}")
```

### 3. 在主程序中启用声纹识别

#### 步骤 1: 注册声纹

```bash
python register_speaker.py
```

按照提示输入说话人标识（如 "伟哥"）并录制语音。

#### 步骤 2: 启用声纹识别功能

修改 `voice_assistant/core/config.py`:

```python
SPEAKER_CONFIG: Dict[str, Any] = {
    "enabled": True,  # 改为 True 启用
    "model": "pyannote/speaker-diarization-community-1",
    "device": "cuda",
    "verify_threshold": 0.7,
    "auto_register": False,
}
```

#### 步骤 3: 启动语音助手

```bash
python main.py
```

启动后会显示：

```
✅ 声纹识别已启用，已注册说话人: 伟哥
```

#### 步骤 4: 使用体验

现在每次对话时，系统会：

1. 自动识别当前说话人
2. 显示说话人身份和相似度
3. 在日志中记录说话人信息

显示效果：

```
👤 伟哥 (相似度: 0.85): 你好
🤖 助手: 你好！有什么我可以帮助你的吗？
```

如果说话人未知：

```
👤 未知用户: 你好
🤖 助手: 你好！有什么我可以帮助你的吗？
```

## 文件结构

集成后的文件结构：

```
fast-whisper/
├── voice_assistant/
│   ├── core/
│   │   ├── config.py                 # 添加 SPEAKER_CONFIG
│   │   ├── speaker_recognizer.py     # 新增：声纹识别模块
│   │   └── __init__.py               # 导出 SpeakerRecognizer
├── test_speaker_recognizer.py        # 新增：测试脚本
├── speaker_profiles/                 # 新增：声纹数据库目录（自动创建）
│   ├── 伟哥.npy
│   └── 张三.npy
└── SPEAKER_GUIDE.md                  # 新增：本指南
```

## 配置说明

### SPEAKER_CONFIG 配置项

| 参数 | 说明 | 默认值 |
|------|------|--------|
| enabled | 是否启用说话人识别 | False |
| model | pyannote 模型名称 | pyannote/speaker-diarization-community-1 |
| device | 设备 (cuda/cpu) | cuda |
| verify_threshold | 声纹验证阈值 (0-1) | 0.7 |
| auto_register | 是否自动注册未知说话人 | False |

### 调整阈值

```python
SPEAKER_CONFIG = {
    "verify_threshold": 0.8,  # 提高阈值，更严格
    # 或
    "verify_threshold": 0.5,  # 降低阈值，更宽松
}
```

## 常见问题

### 1. Import Error: 没有名为 'pyannote' 的模块

**解决**: 安装依赖
```bash
pip install pyannote.audio
```

### 2. 无法加载模型 - Token 错误

**原因**: 未设置 HUGGINGFACE_TOKEN 或未接受用户协议

**解决**:
1. 创建 token: https://hf.co/settings/tokens
2. 接受协议: https://huggingface.co/pyannote/speaker-diarization-community-1
3. 设置环境变量:
```bash
set HUGGINGFACE_TOKEN=your_token_here
```

### 3. CUDA out of memory

**原因**: GPU 内存不足

**解决**: 使用 CPU 模式
```python
SPEAKER_CONFIG = {
    "device": "cpu",  # 改用 CPU
}
```

### 4. 识别准确率低

**可能原因**:
- 音频质量差（噪声大）
- 录音时长太短（建议 10 秒以上）
- 多人同时说话

**解决**:
1. 使用高质量麦克风
2. 录音时保持安静环境
3. 延长录音时长
4. 调整验证阈值

### 5. 说话人分离速度慢

**原因**: 音频文件较大或 CPU 模式

**解决**:
1. 使用 GPU 加速（需要 NVIDIA 显卡）
2. 缩短音频长度
3. 考虑使用付费的 pyannoteAI 服务（速度更快）

## 性能参考

在 NVIDIA A2000 上的性能：

| 模型 | 音频长度 | 处理时间 |
|------|---------|---------|
| community-1 | 1 分钟 | ~30 秒 |
| community-1 | 5 分钟 | ~2.5 分钟 |

CPU 模式约为 GPU 的 3-5 倍慢。

## 高级功能

### 1. 使用自定义模型

```python
recognizer = SpeakerRecognizer()
recognizer.load_pipeline("your-custom-model")
```

### 2. 批量注册声纹

```python
import os
from voice_assistant import SpeakerRecognizer

recognizer = SpeakerRecognizer()

# 批量注册
audio_dir = "recordings/"
for file in os.listdir(audio_dir):
    if file.endswith(".wav"):
        speaker_id = file.replace(".wav", "")
        recognizer.register_speaker(os.path.join(audio_dir, file), speaker_id)
```

### 3. 实时声纹验证

结合录音器实现实时验证：
```python
from voice_assistant import AudioRecorder, SpeakerRecognizer

recorder = AudioRecorder()
recognizer = SpeakerRecognizer()

# 录音并验证
audio = recorder.start_and_stop()
speaker_id, similarity = recognizer.verify_speaker(audio)

if speaker_id == "伟哥":
    print("欢迎回来，伟哥！")
else:
    print("未知用户")
```

## 参考资料

- [pyannote.audio 官方文档](https://github.com/pyannote/pyannote-audio)
- [pyannote.ai 在线服务](https://pyannote.ai)
- [Hugging Face 模型库](https://huggingface.co/pyannote)
