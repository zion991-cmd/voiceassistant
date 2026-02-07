"""
简单的 pyannote 说话人分离测试
测试是否能正确分离不同说话人的语音段
"""

import os
import sys
import torch
import soundfile as sf
import numpy as np

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from voice_assistant.core.config import SPEAKER_CONFIG
from voice_assistant.utils.logger import get_logger

logger = get_logger("TestDiarization")


def test_diarization(audio_file: str = None):
    """测试说话人分离功能"""

    print("=" * 70)
    print("🎤 pyannote 说话人分离测试")
    print("=" * 70)

    # 1. 检查 token
    hf_token = SPEAKER_CONFIG.get("huggingface_token", "")
    if not hf_token:
        print("❌ 错误: 未设置 Hugging Face Token")
        print("请在 config.py 中设置 SPEAKER_CONFIG['huggingface_token']")
        return

    print(f"✅ Hugging Face Token: {hf_token[:10]}...")

    # 2. 加载模型
    print("\n📥 正在加载说话人分离模型...")
    try:
        from pyannote.audio import Pipeline

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"🖥️  使用设备: {device}")

        pipeline = Pipeline.from_pretrained(
            "pyannote/speaker-diarization-community-1",
            token=hf_token
        )
        pipeline.to(device)
        print("✅ 模型加载成功")

    except Exception as e:
        print(f"❌ 模型加载失败: {e}")
        return

    # 3. 准备测试音频
    if audio_file is None:
        # 录制真实音频进行测试
        audio_file = "test_diarization_recorded.wav"
        print(f"\n🎤 录制测试音频: {audio_file}")
        print("请说话测试（建议说 5-10 秒，可以模拟多人对话场景）")

        import pyaudio
        import wave

        # 录音参数
        sample_rate = 16000
        channels = 1
        chunk = 1024
        record_seconds = 8  # 录制8秒

        p = pyaudio.PyAudio()

        print("\n⏺️  3秒后开始录音...")
        import time
        time.sleep(3)

        print("🎙️  开始录音，请说话...")

        stream = p.open(format=pyaudio.paInt16,
                       channels=channels,
                       rate=sample_rate,
                       input=True,
                       frames_per_buffer=chunk)

        frames = []
        for i in range(0, int(sample_rate / chunk * record_seconds)):
            data = stream.read(chunk, exception_on_overflow=False)
            frames.append(data)

        print("✅ 录音完成")

        stream.stop_stream()
        stream.close()
        p.terminate()

        # 保存音频
        with wave.open(audio_file, 'wb') as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(p.get_sample_size(pyaudio.paInt16))
            wf.setframerate(sample_rate)
            wf.writeframes(b''.join(frames))

        print(f"✅ 测试音频已保存: {audio_file}")

    # 4. 检查音频文件
    if not os.path.exists(audio_file):
        print(f"❌ 音频文件不存在: {audio_file}")
        return

    print(f"\n🎵 加载音频: {audio_file}")
    waveform, sample_rate = sf.read(audio_file)
    duration = len(waveform) / sample_rate
    print(f"   时长: {duration:.2f}s")
    print(f"   采样率: {sample_rate}Hz")
    print(f"   形状: {waveform.shape}")

    if duration < 1.0:
        print("⚠️  警告: 音频时长过短，可能无法分离")

    # 5. 执行说话人分离
    print("\n🔍 执行说话人分离...")
    try:
        # 方法1: 传递音频数据字典（避免 AudioDecoder 问题）
        print("  方法1: 传递音频数据...")

        # 转换为 torch tensor
        if len(waveform.shape) == 1:
            waveform_tensor = waveform.reshape(1, -1)
        else:
            waveform_tensor = waveform.T

        audio_dict = {
            "waveform": torch.from_numpy(waveform_tensor).float(),
            "sample_rate": sample_rate
        }

        # 执行说话人分离，设置最少2个说话人
        print("  设置 min_speakers=2, max_speakers=5")
        diarization = pipeline(audio_dict, min_speakers=2, max_speakers=5)

        # 解析结果
        results = []
        if hasattr(diarization, 'speaker_diarization'):
            # 新版 API
            for turn, speaker in diarization.speaker_diarization:
                results.append({
                    "start": float(turn.start),
                    "end": float(turn.end),
                    "speaker": str(speaker)
                })
        elif hasattr(diarization, 'itertracks'):
            # 旧版 API
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                results.append({
                    "start": float(turn.start),
                    "end": float(turn.end),
                    "speaker": str(speaker)
                })
        else:
            print(f"⚠️  未知的输出格式: {type(diarization)}")
            return

        # 显示结果
        print(f"\n✅ 分离完成！识别到 {len(set(r['speaker'] for r in results))} 个说话人")
        print("\n📊 分离结果:")
        print("-" * 70)
        print(f"{'开始时间':<12} {'结束时间':<12} {'时长':<10} {'说话人'}")
        print("-" * 70)

        for seg in results:
            duration_seg = seg["end"] - seg["start"]
            print(f"{seg['start']:<12.2f} {seg['end']:<12.2f} {duration_seg:<10.2f} {seg['speaker']}")

        print("-" * 70)

        # 统计
        speakers = set(r['speaker'] for r in results)
        print(f"\n📈 统计:")
        print(f"   总片段数: {len(results)}")
        print(f"   说话人数: {len(speakers)}")
        for speaker in sorted(speakers):
            speaker_segments = [r for r in results if r['speaker'] == speaker]
            total_time = sum(r['end'] - r['start'] for r in speaker_segments)
            print(f"   - {speaker}: {len(speaker_segments)} 段, 总时长 {total_time:.2f}s")

        # 保存分离后的音频片段
        print("\n💾 保存分离的音频片段...")
        output_dir = "diarization_segments"
        os.makedirs(output_dir, exist_ok=True)

        for i, seg in enumerate(results):
            # 计算片段范围
            start_sample = int(seg["start"] * sample_rate)
            end_sample = int(seg["end"] * sample_rate)

            # 确保范围有效
            start_sample = max(0, start_sample)
            end_sample = min(end_sample, len(waveform))

            if end_sample <= start_sample:
                continue

            # 提取片段
            segment_waveform = waveform[start_sample:end_sample]

            # 保存为单独文件
            output_file = os.path.join(output_dir, f"segment_{i:02d}_{seg['speaker']}_{seg['start']:.2f}s_{seg['end']:.2f}s.wav")
            sf.write(output_file, segment_waveform, sample_rate)
            print(f"   ✅ {output_file} ({seg['end'] - seg['start']:.2f}s)")

        print(f"\n🎵 音频片段已保存到: {output_dir}/")
        print("   您可以用播放器打开这些文件验证分离效果")

        return results

    except Exception as e:
        print(f"❌ 说话人分离失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_with_real_audio():
    """使用真实音频文件测试"""
    print("\n" + "=" * 70)
    print("🎤 使用真实音频测试")
    print("=" * 70)

    # 查找测试音频
    test_files = [
        "test_audio.wav",
        "diarization_test.wav",
        "multi_speaker.wav"
    ]

    for audio_file in test_files:
        if os.path.exists(audio_file):
            print(f"\n找到测试音频: {audio_file}")
            return test_diarization(audio_file)

    print("❌ 未找到真实测试音频文件")
    print("可用的测试文件:")
    for f in test_files:
        exists = "✅" if os.path.exists(f) else "❌"
        print(f"  {exists} {f}")

    return None


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="测试 pyannote 说话人分离")
    parser.add_argument("--audio", "-a", help="音频文件路径")
    parser.add_argument("--real", "-r", action="store_true", help="使用真实音频测试")
    args = parser.parse_args()

    if args.real:
        test_with_real_audio()
    elif args.audio:
        test_diarization(args.audio)
    else:
        # 默认使用合成音频测试
        test_diarization()
