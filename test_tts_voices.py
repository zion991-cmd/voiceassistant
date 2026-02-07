"""
测试 TTS 语音可用性
"""

import asyncio
from voice_assistant.core.tts_engine import TTSEngine

async def test_all_voices():
    """测试所有中文语音"""
    engine = TTSEngine()

    print("正在获取可用语音列表...")
    voices = await engine.list_voices()

    print("\n" + "=" * 80)
    print("开始测试语音...")
    print("=" * 80)

    # 测试前10个语音
    results = []
    for i, voice in enumerate(voices[:10], 1):
        print(f"\n[{i}/{min(10, len(voices))}] 测试 {voice['Name']}...")
        is_available = await engine.test_voice(voice['Name'])
        results.append({
            'name': voice['Name'],
            'friendly_name': voice['FriendlyName'],
            'available': is_available
        })

    # 显示结果
    print("\n" + "=" * 80)
    print("测试结果汇总:")
    print("=" * 80)
    available_voices = [r for r in results if r['available']]
    print(f"\n✅ 可用语音 ({len(available_voices)} 个):")
    for v in available_voices:
        print(f"   {v['name']} - {v['friendly_name']}")

    unavailable_voices = [r for r in results if not r['available']]
    if unavailable_voices:
        print(f"\n❌ 不可用语音 ({len(unavailable_voices)} 个):")
        for v in unavailable_voices:
            print(f"   {v['name']} - {v['friendly_name']}")

    # 推荐一个可用的语音
    if available_voices:
        recommended = available_voices[0]
        print(f"\n💡 推荐使用: {recommended['name']}")
        print(f"   修改 voice_assistant/core/config.py 中的 voice 设置")

if __name__ == "__main__":
    asyncio.run(test_all_voices())
