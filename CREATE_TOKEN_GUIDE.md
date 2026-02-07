# 创建 Fine-Grained Hugging Face Token

## 问题说明

新版本的 `huggingface-hub` (0.36.1+) 使用了**细粒度访问控制**，旧的 token 需要更新权限。

## 正确的 Token 创建步骤

### 步骤 1：访问 Token 创建页面

打开：
```
https://hf.co/settings/tokens
```

### 步骤 2：创建 Fine-grained Token

1. 点击 **"Create new token"** 按钮
2. 选择 **"Fine-grained"** 类型（不是 "Read" 类型）

### 步骤 3：配置权限

创建 Token 时，设置以下权限：

| 权限类别 | Repository access | 设置 |
|----------|------------------|--------|
| **Model permissions** | `pyannote/speaker-diarization-community-1` | ✅ 勾选 |

完整配置：
```
Type: Fine-grained
Name: fast-whisper (或任何名字)

Token permissions:
  ☑ Model access
      ☑ pyannote/speaker-diarization-community-1

Read access:  ☐ (不需要)
Write access:  ☐ (不需要)
```

### 步骤 4：复制 Token

创建后，复制 Token（格式如：`hf_...`）

### 步骤 5：更新配置

在 `voice_assistant/core/config.py` 中更新：

```python
SPEAKER_CONFIG = {
    "enabled": True,
    "model": "pyannote/speaker-diarization-community-1",
    "device": "cuda",
    "verify_threshold": 0.7,
    "auto_register": True,
    "huggingface_token": "hf_你的新token",  # 粘贴新 token
}
```

### 步骤 6：清理缓存（重要！）

需要清理旧的缓存：

**方法 1：使用 Python**
```bash
python -c "from pathlib import Path; import shutil; cache = Path.home() / '.cache' / 'huggingface' / 'hub'; [shutil.rmtree(p) for p in cache.glob('models--pyannote*') if p.is_dir()]; print('缓存已清理')"
```

**方法 2：手动删除**
```bash
# Windows
del /S /Q "%USERPROFILE%\.cache\huggingface\hub\models--pyannote--speaker-diarization-community-1"
```

### 步骤 7：重新运行

```bash
python main.py
```

## 验证 Token

运行测试：

```bash
python test_hf_token.py
```

应该看到：
```
✅ Token 有效！
✅ 模型可访问
```

## 常见问题

### Q: 旧 Token 有效吗？

**A:** 旧 Token 有效，但需要添加模型权限：
1. 访问 https://hf.co/settings/tokens
2. 找到旧 Token，点击编辑
3. 添加 `pyannote/speaker-diarization-community-1` 到 Model permissions

### Q: Fine-grained Token 和 Read Token 有什么区别？

**A:**
| 类型 | 优点 | 缺点 |
|------|-------|--------|
| Read Token | 简单 | 无法访问受限模型（如 pyannote） |
| Fine-grained | 精确控制权限 | 需要手动勾选特定模型 |

### Q: 还是 403 错误？

**A:**
1. 检查 Token 是否勾选了 `pyannote/speaker-diarization-community-1`
2. 检查是否在网页上同意了用户协议
3. 清理缓存后重试
4. 等待 1-2 分钟（授权可能有延迟）

### Q: Token 权限界面看不懂怎么办？

**A:** 使用旧版 Token 创建页面（如果还可用）：
```
https://hf.co/settings/tokens?type=read
```

或者直接联系 Hugging Face 支持。

## 快速检查清单

运行前确认：

- [ ] 已访问 https://hf.co/pyannote/speaker-diarization-community-1 并点击 "Agree and access repository"
- [ ] 已创建 Fine-grained Token
- [ ] Token 已勾选 `pyannote/speaker-diarization-community-1` 模型访问权限
- [ ] 已更新 `config.py` 中的 token
- [ ] 已清理 Hugging Face 缓存
- [ ] 已运行 `python test_hf_token.py` 验证
