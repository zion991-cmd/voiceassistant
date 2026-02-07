"""
测试 Hugging Face Token 是否有效
用于验证 pyannote 模型访问权限
"""

import os
from voice_assistant.core.config import SPEAKER_CONFIG

print("=" * 60)
print("  Hugging Face Token 测试")
print("=" * 60)

# 从配置获取 token
token = SPEAKER_CONFIG.get("huggingface_token", "") or os.environ.get("HUGGINGFACE_TOKEN", "")

print(f"\nToken 状态: {'已设置' if token else '未设置'}")

if token:
    # 只显示 token 的前 8 位和后 4 位，保护隐私
    masked = f"{token[:8]}...{token[-4:]}" if len(token) > 12 else "***"
    print(f"Token 值: {masked}")
else:
    print("\n⚠️  Token 未设置！")
    print("\n请设置 Token:")
    print("  方式1: 在 config.py 中设置 SPEAKER_CONFIG['huggingface_token']")
    print("  方式2: 设置环境变量: $env:HUGGINGFACE_TOKEN='your_token_here'")
    print("\n获取 Token: https://hf.co/settings/tokens")
    print("接受协议: https://hf.co/pyannote/speaker-diarization-community-1")
    exit(1)

print("\n正在测试模型访问...")

try:
    from huggingface_hub import whoami

    # 测试 token 是否有效
    user_info = whoami(token=token)
    print(f"\n✅ Token 有效！")
    print(f"   用户: {user_info.get('name', 'Unknown')}")
    print(f"   类型: {user_info.get('type', 'Unknown')}")

    # 检查是否有访问 pyannote 模型的权限
    print(f"\n正在检查模型访问权限...")

    from huggingface_hub import model_info
    model_id = "pyannote/speaker-diarization-community-1"

    try:
        info = model_info(model_id, token=token)
        print(f"✅ 模型可访问")
        print(f"   模型: {model_id}")
        print(f"   作者: {info.author}")
        print(f"   状态: {'Gated' if info.cardData.get('gated', False) else '公开'}")

        if info.cardData.get('gated', False):
            print(f"\n⚠️  模型需要授权访问")
            print(f"   请访问 https://hf.co/pyannote/speaker-diarization-community-1")
            print(f"   点击 'Agree and access repository' 接受用户协议")

    except Exception as e:
        print(f"❌ 无法访问模型: {e}")
        print(f"\n可能的原因:")
        print(f"   1. Token 权限不足（需要 read 权限）")
        print(f"   2. 未接受用户协议")
        print(f"   3. 网络连接问题")

    print("\n" + "=" * 60)
    print("  测试完成")
    print("=" * 60)

except Exception as e:
    print(f"\n❌ Token 无效或过期: {e}")
    print(f"\n解决方法:")
    print(f"   1. 访问 https://hf.co/settings/tokens")
    print(f"   2. 删除旧 token，创建新的 read 权限 token")
    print(f"   3. 更新 config.py 中的 token 或环境变量")
    exit(1)
