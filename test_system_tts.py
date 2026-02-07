"""
使用 Windows 系统 TTS 测试（无需网络）
"""

import pyttsx3

def test_system_tts():
    """测试系统 TTS"""
    try:
        engine = pyttsx3.init()

        # 获取可用声音
        voices = engine.getProperty('voices')
        print("🎙️  可用系统语音:")
        print("-" * 80)
        for i, voice in enumerate(voices):
            print(f"[{i}] {voice.name}")
            print(f"    ID: {voice.id}")
            print(f"    语言: {voice.languages}")
            print("-" * 40)

        # 设置中文语音
        zh_voice = None
        for voice in voices:
            if 'zh' in str(voice.id).lower() or 'chinese' in voice.name.lower():
                zh_voice = voice
                print(f"\n✅ 找到中文语音: {zh_voice.name}")
                break

        if zh_voice:
            engine.setProperty('voice', zh_voice.id)
        else:
            print("\n⚠️  未找到中文语音，使用默认语音")

        # 设置语速和音量
        engine.setProperty('rate', 150)  # 语速
        engine.setProperty('volume', 0.9)  # 音量

        # 测试发音
        test_text = "你好，我是语音助手。TTS 测试成功！"
        print(f"\n🔊 正在朗读: {test_text}")
        engine.say(test_text)
        engine.runAndWait()

        print("\n✅ 系统 TTS 测试完成")

        return engine

    except ImportError:
        print("❌ 请先安装 pyttsx3: pip install pyttsx3")
        return None
    except Exception as e:
        print(f"❌ TTS 测试失败: {e}")
        return None

if __name__ == "__main__":
    engine = test_system_tts()
