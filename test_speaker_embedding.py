"""
声纹识别测试 - 基于 pyannote.audio
测试声纹提取、注册和验证功能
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

logger = get_logger("TestSpeakerEmbedding")


def record_audio(prompt: str, duration: int = 5) -> str:
    """录制音频"""
    print(f"\n{prompt}")
    print(f"⏺️  {duration}秒后开始录音...")
    import time
    time.sleep(3)

    print("🎙️  开始录音，请说话...")

    import pyaudio
    import wave

    sample_rate = 16000
    channels = 1
    chunk = 1024

    p = pyaudio.PyAudio()
    stream = p.open(format=pyaudio.paInt16,
                   channels=channels,
                   rate=sample_rate,
                   input=True,
                   frames_per_buffer=chunk)

    frames = []
    for i in range(0, int(sample_rate / chunk * duration)):
        data = stream.read(chunk, exception_on_overflow=False)
        frames.append(data)

    print("✅ 录音完成")

    stream.stop_stream()
    stream.close()
    p.terminate()

    # 保存音频
    filename = f"test_embedding_{int(time.time())}.wav"
    with wave.open(filename, 'wb') as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(p.get_sample_size(pyaudio.paInt16))
        wf.setframerate(sample_rate)
        wf.writeframes(b''.join(frames))

    return filename


def extract_embedding(audio_file: str, hf_token: str, device: torch.device) -> np.ndarray:
    """提取声纹嵌入向量"""
    from pyannote.audio import Model, Inference

    # 加载模型
    model = Model.from_pretrained("pyannote/wespeaker-voxceleb-resnet34-lm", token=hf_token)
    inference = Inference(model, window="whole")
    inference.to(device)

    # 读取音频
    waveform, sample_rate = sf.read(audio_file)

    # 转换为 torch tensor
    if len(waveform.shape) == 1:
        waveform = waveform.reshape(1, -1)
    else:
        waveform = waveform.T

    waveform_tensor = torch.from_numpy(waveform).float().to(device)

    # 提取嵌入向量
    with torch.no_grad():
        embedding = inference({"waveform": waveform_tensor, "sample_rate": sample_rate})
        if isinstance(embedding, torch.Tensor):
            embedding = embedding.cpu().numpy()
        if embedding.ndim == 1:
            embedding = embedding.reshape(1, -1)

    return embedding


def cosine_similarity(emb1: np.ndarray, emb2: np.ndarray) -> float:
    """计算余弦相似度"""
    # 确保是1维向量
    if emb1.ndim > 1:
        emb1 = emb1.flatten()
    if emb2.ndim > 1:
        emb2 = emb2.flatten()

    # 计算余弦相似度
    dot_product = np.dot(emb1, emb2)
    norm1 = np.linalg.norm(emb1)
    norm2 = np.linalg.norm(emb2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    return float(dot_product / (norm1 * norm2))


def test_speaker_recognition():
    """测试声纹识别功能"""

    print("=" * 70)
    print("🎤 声纹识别测试")
    print("=" * 70)

    # 1. 检查 token
    hf_token = SPEAKER_CONFIG.get("huggingface_token", "")
    if not hf_token:
        print("❌ 错误: 未设置 Hugging Face Token")
        return

    print(f"✅ Hugging Face Token: {hf_token[:10]}...")

    # 2. 设置设备
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"🖥️  使用设备: {device}")

    # 3. 录制第一段音频（说话人A）
    print("\n" + "=" * 70)
    print("👤 步骤1: 录制说话人A的第一段音频（用于注册）")
    print("=" * 70)
    audio_a1 = record_audio("请说话人A说话（建议说5-10秒，例如：今天天气不错）", duration=8)

    # 4. 录制第二段音频（说话人A，验证用）
    print("\n" + "=" * 70)
    print("👤 步骤2: 录制说话人A的第二段音频（用于验证同一人）")
    print("=" * 70)
    audio_a2 = record_audio("请说话人A再次说话（可以说不同的内容）", duration=8)

    # 5. 录制第三段音频（说话人B）
    print("\n" + "=" * 70)
    print("👤 步骤3: 录制说话人B的音频（用于验证不同人）")
    print("=" * 70)
    audio_b = record_audio("请说话人B说话", duration=8)

    # 6. 提取声纹
    print("\n" + "=" * 70)
    print("🔍 步骤4: 提取声纹特征")
    print("=" * 70)

    print("\n📥 正在加载声纹模型...")
    try:
        emb_a1 = extract_embedding(audio_a1, hf_token, device)
        print(f"✅ 说话人A-第一段: 向量形状 {emb_a1.shape}")

        emb_a2 = extract_embedding(audio_a2, hf_token, device)
        print(f"✅ 说话人A-第二段: 向量形状 {emb_a2.shape}")

        emb_b = extract_embedding(audio_b, hf_token, device)
        print(f"✅ 说话人B: 向量形状 {emb_b.shape}")

    except Exception as e:
        print(f"❌ 声纹提取失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # 7. 计算相似度
    print("\n" + "=" * 70)
    print("📊 步骤5: 计算声纹相似度")
    print("=" * 70)

    # 同一人（A vs A）
    sim_a_a = cosine_similarity(emb_a1, emb_a2)
    print(f"\n👤 说话人A vs 说话人A（同一人）:")
    print(f"   相似度: {sim_a_a:.4f}")
    print(f"   判断: {'✅ 同一人' if sim_a_a > 0.7 else '❌ 不同人'}")

    # 不同人（A vs B）
    sim_a_b = cosine_similarity(emb_a1, emb_b)
    print(f"\n👤 说话人A vs 说话人B（不同人）:")
    print(f"   相似度: {sim_a_b:.4f}")
    print(f"   判断: {'❌ 不同人' if sim_a_b < 0.7 else '✅ 同一人'}")

    # 8. 结果总结
    print("\n" + "=" * 70)
    print("📈 测试结果总结")
    print("=" * 70)

    print(f"\n同一人相似度阈值: 0.7")
    print(f"  同一人(A vs A): {sim_a_a:.4f} - {'✅ 通过' if sim_a_a > 0.7 else '❌ 失败'}")
    print(f"  不同人(A vs B): {sim_a_b:.4f} - {'✅ 通过' if sim_a_b < 0.7 else '❌ 失败'}")

    if sim_a_a > 0.7 and sim_a_b < 0.7:
        print("\n🎉 声纹识别测试成功！")
    else:
        print("\n⚠️  声纹识别测试可能需要调整阈值")

    # 清理临时文件
    print("\n🧹 清理临时文件...")
    for f in [audio_a1, audio_a2, audio_b]:
        if os.path.exists(f):
            os.remove(f)
            print(f"   已删除: {f}")


if __name__ == "__main__":
    test_speaker_recognition()
