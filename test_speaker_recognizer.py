"""
声纹识别模块测试脚本
演示如何使用 SpeakerRecognizer 进行说话人分离和声纹验证
"""

import os
import sys

# 确保可以导入项目模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from voice_assistant import SpeakerRecognizer


def print_section(title: str):
    """打印分节标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def test_speaker_diarization():
    """测试说话人分离功能"""
    print_section("测试 1: 说话人分离")

    # 检查是否有测试音频文件
    test_audio = "audio.mp3"  # 使用项目中的测试音频

    if not os.path.exists(test_audio):
        print(f"❌ 未找到测试音频文件: {test_audio}")
        print("请准备一个包含多个说话人的音频文件")
        return

    recognizer = SpeakerRecognizer()

    try:
        # 加载模型（需要 HUGGINGFACE_TOKEN）
        print("\n⚠️  注意: 首次使用需要设置 HUGGINGFACE_TOKEN")
        print("   1. 访问 https://hf.co/settings/tokens 创建 token")
        print("   2. 运行命令: set HUGGINGFACE_TOKEN=your_token_here")
        print()

        recognizer.load_pipeline()

        # 执行说话人分离
        results = recognizer.diarize(test_audio)

        if results:
            print(f"\n✅ 识别到 {len(set(r['speaker'] for r in results))} 个说话人:\n")
            for i, result in enumerate(results[:10]):  # 只显示前 10 个
                print(f"  [{i+1}] {result['start']:.1f}s - {result['end']:.1f}s: {result['speaker']}")
            if len(results) > 10:
                print(f"  ... 还有 {len(results) - 10} 个片段")
        else:
            print("❌ 说话人分离失败")

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        print("\n💡 解决方案:")
        print("   1. 确保已安装 pyannote.audio: pip install pyannote.audio")
        print("   2. 设置 HUGGINGFACE_TOKEN 环境变量")
        print("   3. 访问 https://huggingface.co/pyannote/speaker-diarization-community-1")
        print("      并接受用户协议")


def test_speaker_registration():
    """测试说话人声纹注册"""
    print_section("测试 2: 声纹注册")

    test_audio = "audio.mp3"

    if not os.path.exists(test_audio):
        print(f"❌ 未找到测试音频文件: {test_audio}")
        return

    recognizer = SpeakerRecognizer()

    speaker_id = input("\n请输入说话人标识（如 '伟哥'）: ").strip()

    if not speaker_id:
        print("❌ 说话人标识不能为空")
        return

    success = recognizer.register_speaker(test_audio, speaker_id)

    if success:
        print(f"\n✅ 声纹注册成功: {speaker_id}")
        print(f"   声纹文件保存在: speaker_profiles/{speaker_id}.npy")
    else:
        print("❌ 声纹注册失败")


def test_speaker_verification():
    """测试说话人验证"""
    print_section("测试 3: 声纹验证")

    recognizer = SpeakerRecognizer()

    # 加载已注册的说话人
    recognizer.load_speaker_db()
    speakers = recognizer.get_registered_speakers()

    if not speakers:
        print("❌ 没有已注册的说话人")
        print("   请先运行测试 2 注册声纹")
        return

    print(f"\n已注册的说话人: {', '.join(speakers)}")

    test_audio = "audio.mp3"
    if not os.path.exists(test_audio):
        print(f"❌ 未找到测试音频文件: {test_audio}")
        return

    # 验证说话人
    speaker_id, similarity = recognizer.verify_speaker(test_audio)

    if speaker_id != "UNKNOWN":
        print(f"\n✅ 识别说话人: {speaker_id}")
        print(f"   相似度: {similarity:.3f}")
    else:
        print(f"\n⚠️  未知说话人 (最高相似度: {similarity:.3f})")


def test_speaker_diarization_with_text():
    """测试带文本的说话人分离"""
    print_section("测试 4: 说话人分离 + 文本识别")

    from voice_assistant import SpeechRecognizer

    test_audio = "audio.mp3"
    if not os.path.exists(test_audio):
        print(f"❌ 未找到测试音频文件: {test_audio}")
        return

    try:
        recognizer = SpeakerRecognizer()
        recognizer.load_pipeline()

        # 获取 Whisper 文本识别结果
        whisper = SpeechRecognizer()
        text_segments = whisper.transcribe_with_timestamps(test_audio)

        if not text_segments:
            print("❌ 文本识别失败")
            return

        print(f"\n✅ Whisper 识别到 {len(text_segments)} 个文本段")

        # 结合说话人分离
        results = recognizer.diarize_with_text(test_audio, text_segments)

        if results:
            print(f"\n✅ 说话人分离 + 文本识别结果:\n")
            for i, result in enumerate(results[:10]):
                print(f"  [{i+1}] [{result['start']:.1f}s-{result['end']:.1f}s] "
                      f"{result['speaker']}: {result['text'].strip()}")
            if len(results) > 10:
                print(f"  ... 还有 {len(results) - 10} 个片段")
        else:
            print("❌ 说话人分离失败")

    except Exception as e:
        print(f"❌ 测试失败: {e}")


def list_registered_speakers():
    """列出所有已注册的说话人"""
    print_section("已注册的说话人")

    recognizer = SpeakerRecognizer()
    recognizer.load_speaker_db()
    speakers = recognizer.get_registered_speakers()

    if speakers:
        print(f"\n共有 {len(speakers)} 个已注册说话人:\n")
        for i, speaker in enumerate(speakers, 1):
            print(f"  {i}. {speaker}")
    else:
        print("\n暂无已注册的说话人")


def delete_speaker():
    """删除说话人"""
    print_section("删除说话人")

    recognizer = SpeakerRecognizer()
    recognizer.load_speaker_db()
    speakers = recognizer.get_registered_speakers()

    if not speakers:
        print("\n暂无已注册的说话人")
        return

    print(f"\n已注册的说话人:\n")
    for i, speaker in enumerate(speakers, 1):
        print(f"  {i}. {speaker}")

    choice = input("\n请输入要删除的说话人编号: ").strip()

    if not choice.isdigit() or int(choice) < 1 or int(choice) > len(speakers):
        print("❌ 无效的选择")
        return

    speaker_id = speakers[int(choice) - 1]
    confirm = input(f"\n确认删除 '{speaker_id}' 的声纹? (y/N): ").strip().lower()

    if confirm == 'y':
        success = recognizer.delete_speaker(speaker_id)
        if success:
            print(f"✅ 已删除: {speaker_id}")
        else:
            print(f"❌ 删除失败: {speaker_id}")


def main():
    """主菜单"""
    print("\n" + "=" * 60)
    print("  声纹识别模块测试工具")
    print("=" * 60)

    while True:
        print("\n请选择操作:")
        print("  1. 说话人分离测试")
        print("  2. 注册新说话人")
        print("  3. 验证说话人")
        print("  4. 说话人分离 + 文本识别")
        print("  5. 列出已注册说话人")
        print("  6. 删除说话人")
        print("  0. 退出")

        choice = input("\n请输入选项 (0-6): ").strip()

        if choice == '1':
            test_speaker_diarization()
        elif choice == '2':
            test_speaker_registration()
        elif choice == '3':
            test_speaker_verification()
        elif choice == '4':
            test_speaker_diarization_with_text()
        elif choice == '5':
            list_registered_speakers()
        elif choice == '6':
            delete_speaker()
        elif choice == '0':
            print("\n👋 再见!")
            break
        else:
            print("❌ 无效的选项")


if __name__ == "__main__":
    main()
