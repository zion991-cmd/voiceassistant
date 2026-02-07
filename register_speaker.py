"""
快速注册声纹脚本
使用麦克风录制用户语音并注册声纹
"""

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from voice_assistant import AudioRecorder, SpeakerRecognizer


def record_for_speaker(speaker_id: str, duration: int = 15) -> str:
    """
    录制指定时长的音频用于声纹注册

    Args:
        speaker_id: 说话人标识
        duration: 录音时长（秒），建议 10-30 秒

    Returns:
        录音文件路径
    """
    print(f"\n{'=' * 60}")
    print(f"  录制声纹: {speaker_id}")
    print(f"{'=' * 60}")
    print(f"请准备录制 {duration} 秒的语音")
    print("建议朗读以下内容：")
    print("  - 介绍自己的名字")
    print("  - 说一些日常问候语")
    print("  - 用不同的语速和音调说话")
    print(f"\n按回车键开始录制...")
    input()

    # 初始化录音器
    recorder = AudioRecorder()

    print(f"\n🎤 正在录音... ({duration} 秒)")
    print("请清晰地说话...")

    # 开始录音
    import tempfile
    temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    temp_file.close()

    try:
        recorder.start_continuous_recording()
        time.sleep(duration)
        audio_data = recorder.process_audio_stream()
        recorder.stop_recording()

        if audio_data:
            # 保存音频
            import soundfile as sf
            import numpy as np

            if isinstance(audio_data, dict):
                audio = np.frombuffer(audio_data["data"], dtype=np.int16)
                sf.write(temp_file.name, audio, audio_data["sample_rate"])
            else:
                import shutil
                shutil.copy(audio_data, temp_file.name)

            print(f"\n✅ 录音完成！文件: {temp_file.name}")
            return temp_file.name
        else:
            print("\n❌ 录音失败，没有检测到音频")
            return None

    except Exception as e:
        print(f"\n❌ 录音失败: {e}")
        return None


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("  声纹注册工具")
    print("=" * 60)

    # 获取说话人标识
    speaker_id = input("\n请输入说话人标识（如 '伟哥'）: ").strip()

    if not speaker_id:
        print("❌ 说话人标识不能为空")
        return

    # 选择录音时长
    print("\n请选择录音时长:")
    print("  1. 10 秒（快速注册，识别准确率较低）")
    print("  2. 15 秒（推荐）")
    print("  3. 30 秒（高准确率）")

    duration_choice = input("\n请选择 (1-3，默认 2): ").strip() or "2"

    duration_map = {"1": 10, "2": 15, "3": 30}
    duration = duration_map.get(duration_choice, 15)

    # 录制音频
    audio_file = None
    while True:
        audio_file = record_for_speaker(speaker_id, duration)

        if not audio_file:
            retry = input("\n是否重试？(y/N): ").strip().lower()
            if retry != 'y':
                print("❌ 取消注册")
                return
        else:
            break

    # 确认注册
    print(f"\n{'=' * 60}")
    print("  确认声纹信息")
    print(f"{'=' * 60}")
    print(f"说话人: {speaker_id}")
    print(f"录音文件: {audio_file}")
    print(f"录音时长: {duration} 秒")

    confirm = input(f"\n确认注册声纹？(y/N): ").strip().lower()

    if confirm != 'y':
        print("❌ 取消注册")
        # 清理临时文件
        if os.path.exists(audio_file):
            os.remove(audio_file)
        return

    # 注册声纹
    print(f"\n正在注册声纹...")
    recognizer = SpeakerRecognizer()

    success = recognizer.register_speaker(audio_file, speaker_id)

    if success:
        print(f"\n✅ 声纹注册成功！")
        print(f"   说话人: {speaker_id}")
        print(f"   声纹文件: speaker_profiles/{speaker_id}.npy")
        print(f"\n现在启动语音助手时，系统会自动识别 '{speaker_id}' 的声音")
    else:
        print(f"\n❌ 声纹注册失败")

    # 清理临时文件
    if os.path.exists(audio_file):
        os.remove(audio_file)
        print(f"\n已清理临时文件: {audio_file}")

    print("\n👋 注册完成！")


if __name__ == "__main__":
    main()
