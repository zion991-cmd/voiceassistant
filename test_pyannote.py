"""
直接测试 pyannote 模型加载
"""

from voice_assistant.core.config import SPEAKER_CONFIG

print("正在导入 pyannote.audio...")

try:
    from pyannote.audio import Pipeline
    print("✅ 导入成功")
except Exception as e:
    print(f"❌ 导入失败: {e}")
    exit(1)

print("\n正在加载模型...")

token = SPEAKER_CONFIG.get("huggingface_token", "")

try:
    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-community-1",
        token=token
    )
    print("✅ 模型加载成功")

    # 检查 pipeline 对象
    print(f"\nPipeline 类型: {type(pipeline)}")
    print(f"Pipeline 属性: {dir(pipeline)}")

    # 尝试移到 GPU
    import torch
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"\n移动到设备: {device}")

    pipeline.to(device)
    print("✅ 成功")

except Exception as e:
    print(f"\n❌ 加载失败: {e}")
    import traceback
    traceback.print_exc()
