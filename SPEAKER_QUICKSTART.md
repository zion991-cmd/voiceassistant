# 声纹识别快速开始

## ⚡ 30 秒快速启用声纹识别（自动注册模式）

### 第 1 步：安装依赖 (1 分钟)

```bash
conda activate fast-whisper
pip install pyannote.audio==4.0.3
```

### 第 2 步：启动语音助手

```bash
python main.py
```

**就这么简单！** 系统会自动：
- ✅ 使用配置的 Hugging Face Token 加载模型
- ✅ 检测到新说话人时自动注册为 "用户1"、"用户2"...
- ✅ 识别已注册的说话人

显示效果：

```
📖 使用说明:
----------------------------------------------------------------------
系统会持续监听麦克风输入
静音检测: 连续静音 2.0 秒后自动停止录音
最小录音时长: 0.5 秒（避免误触发）
日志文件: logs/
声纹识别: 已启用 | 暂无注册说话人 (将自动注册)
----------------------------------------------------------------------
按 q 或 Ctrl+C 退出程序

[10:30:15] 🎯 语音助手已就绪，开始持续监听...

[10:30:20] 👂 监听中...
👤 用户1 (新注册): 你好
🤖 助手: 你好！有什么我可以帮助你的吗？

[10:30:30] 👂 监听中...
👤 用户1 (相似度: 0.92): 再见
🤖 助手: 再见！下次见！

[10:30:40] 👂 监听中...
👤 用户2 (新注册): 你是谁
🤖 助手: 我是你的智能语音助手！
```

---

## 📝 手动注册声纹模式（可选）

如果想要给说话人起特定的名字（如 "伟哥"、"张三"），可以使用手动注册：

### 第 1 步：注册声纹

```bash
python register_speaker.py
```

按照提示：
1. 输入说话人标识（如 "伟哥"）
2. 选择录音时长（推荐 15 秒）
3. 按回车开始录音，清晰地说话
4. 确认注册

### 第 2 步：启用声纹识别

编辑 `voice_assistant/core/config.py`，修改：

```python
SPEAKER_CONFIG: Dict[str, Any] = {
    "enabled": True,  # 已启用
    "model": "pyannote/speaker-diarization-community-1",
    "device": "cuda",
    "verify_threshold": 0.7,
    "auto_register": False,  # 改为 False，禁用自动注册
}
```

### 第 3 步：启动语音助手

```bash
python main.py
```

现在系统会识别你手动注册的说话人：

```
👤 伟哥 (相似度: 0.85): 你好
🤖 助手: 你好！有什么我可以帮助你的吗？
```

## 常见问题

### Q: 提示无法加载模型？

**A:** 确保：
1. 已设置 `HUGGINGFACE_TOKEN` 环境变量
2. 已访问 https://huggingface.co/pyannote/speaker-diarization-community-1 并接受协议

### Q: 识别准确率低？

**A:** 尝试：
1. 录制时使用更长的音频（30 秒）
2. 在安静环境中录制
3. 调整验证阈值（降低更宽松，提高更严格）

### Q: 如何查看已注册的说话人？

```bash
python test_speaker_recognizer.py
# 选择 5 - 列出已注册说话人
```

### Q: 如何删除已注册的说话人？

```bash
python test_speaker_recognizer.py
# 选择 6 - 删除说话人
```

## 进阶功能

### 为多个说话人注册声纹

```bash
python register_speaker.py
# 输入 "伟哥"，注册

python register_speaker.py
# 输入 "张三"，注册

python register_speaker.py
# 输入 "李四"，注册
```

启动主程序后，系统会自动识别是哪个人在说话。

### 根据说话人定制回复

修改 `voice_assistant/core/config.py`，添加个性化提示词（需自行实现）：

```python
# 可以为不同说话人设置不同的系统提示词
SPEAKER_PROMPTS = {
    "伟哥": "你是伟哥的专属助手，请用亲切的语气回答",
    "张三": "你是张三的助手，请用专业语气回答",
}
```

## 技术支持

- 详细文档: `SPEAKER_GUIDE.md`
- 测试工具: `test_speaker_recognizer.py`
- 注册工具: `register_speaker.py`
- 模块源码: `voice_assistant/core/speaker_recognizer.py`
