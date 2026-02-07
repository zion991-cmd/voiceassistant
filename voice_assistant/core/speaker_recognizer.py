"""
声纹识别模块 - 基于 pyannote-audio
支持说话人分离、声纹注册、声纹验证
"""

import os
import torch
import numpy as np
import soundfile as sf
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from voice_assistant.core.config import Config
from voice_assistant.utils.logger import get_logger

logger = get_logger("SpeakerRecognizer")


class SpeakerRecognizer:
    """声纹识别器"""

    def __init__(self):
        """初始化声纹识别器"""
        self.pipeline = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        # 优先从配置获取 token，其次从环境变量
        from voice_assistant.core.config import SPEAKER_CONFIG
        self.hf_token = SPEAKER_CONFIG.get("huggingface_token", "") or os.environ.get("HUGGINGFACE_TOKEN", "")
        self.auto_register = SPEAKER_CONFIG.get("auto_register", False)
        self.save_to_disk = SPEAKER_CONFIG.get("save_to_disk", True)  # 是否保存到磁盘

        # 声纹数据库存储路径
        self.speaker_db_dir = os.path.join(os.getcwd(), "speaker_profiles")
        self.speaker_db = {}  # 格式: {speaker_id: embedding}

        # 只有在需要保存到磁盘时才创建目录
        if self.save_to_disk:
            self._ensure_directories()
            self.load_speaker_db()  # 启动时加载已保存的声纹
        else:
            logger.info("声纹仅保存在内存中（重启后将清空）")

    def _ensure_directories(self):
        """确保存储目录存在"""
        os.makedirs(self.speaker_db_dir, exist_ok=True)
        logger.info(f"声纹数据库目录: {self.speaker_db_dir}")

    def load_pipeline(self, model_name: str = "pyannote/speaker-diarization-community-1"):
        """
        加载说话人分离管道

        Args:
            model_name: 模型名称，默认使用社区版模型
        """
        if self.pipeline is not None:
            logger.info("说话人分离管道已加载")
            return

        try:
            logger.info(f"正在加载说话人分离模型: {model_name}")

            from pyannote.audio import Pipeline

            # 检查 token
            if not self.hf_token:
                logger.warning("未设置 HUGGINGFACE_TOKEN，可能无法加载模型")
                logger.warning("请访问 https://hf.co/settings/tokens 创建 token")
                logger.warning("并访问 https://hf.co/pyannote/speaker-diarization-community-1 接受用户协议")
                logger.warning("或在 config.py 中设置 SPEAKER_CONFIG['huggingface_token']")

            # 尝试加载模型
            try:
                self.pipeline = Pipeline.from_pretrained(
                    model_name,
                    token=self.hf_token
                )
            except Exception as pipeline_error:
                # 如果 token 加载失败，尝试不使用 token（可能模型是公开的）
                logger.warning(f"使用 token 加载失败: {pipeline_error}")
                logger.warning("尝试不使用 token 加载...")
                self.pipeline = Pipeline.from_pretrained(model_name)

            # 将模型移到 GPU（如果可用）
            self.pipeline.to(self.device)

            logger.info(f"✅ 说话人分离模型加载成功 (设备: {self.device})")

        except Exception as e:
            logger.error_occurred("PipelineLoadError", str(e))
            logger.error("模型加载失败，可能的原因:")
            logger.error("1. Hugging Face Token 无效或过期")
            logger.error("2. 未访问 https://hf.co/pyannote/speaker-diarization-community-1 接受用户协议")
            logger.error("3. 网络连接问题")
            raise Exception(f"说话人分离模型加载失败: {e}")

    def diarize(self, audio_input: str) -> List[Dict]:
        """
        对音频进行说话人分离

        Args:
            audio_input: 音频文件路径

        Returns:
            说话人分离结果列表，每个元素包含:
            {
                "start": 开始时间（秒）,
                "end": 结束时间（秒）,
                "speaker": 说话人标识 (如 "SPEAKER_00", "SPEAKER_01")
            }
        """
        if self.pipeline is None:
            self.load_pipeline()

        try:
            logger.info("正在进行说话人分离...")

            # 检查音频文件是否存在和有效
            if not os.path.exists(audio_input):
                logger.error(f"音频文件不存在: {audio_input}")
                return []

            # 读取音频信息
            try:
                waveform, sample_rate = sf.read(audio_input)
                logger.debug(f"音频信息: 时长={len(waveform)/sample_rate:.2f}秒, 采样率={sample_rate}Hz, 形状={waveform.shape}")
            except Exception as e:
                logger.error(f"无法读取音频文件: {e}")
                return []

            # 检查音频时长是否过短（pyannote 需要至少几秒的音频）
            duration = len(waveform) / sample_rate
            if duration < 1.0:
                logger.warning(f"音频时长过短 ({duration:.2f}秒)，跳过说话人分离")
                return []

            # 转换为 torch tensor 并调整维度
            if len(waveform.shape) == 1:
                waveform_tensor = waveform.reshape(1, -1)
            else:
                waveform_tensor = waveform.T  # (time, channels) -> (channels, time)

            # 转换为 torch tensor
            audio_dict = {
                "waveform": torch.from_numpy(waveform_tensor).float().to(self.device),
                "sample_rate": sample_rate
            }

            # 应用说话人分离管道（直接传递音频数据，避免 AudioDecoder 问题）
            diarization = self.pipeline(audio_dict)

            # 解析结果（使用官方推荐的 API）
            # 参考: https://github.com/pyannote/pyannote-audio
            results = []
            try:
                # 新版 pyannote 使用 output.speaker_diarization
                if hasattr(diarization, 'speaker_diarization'):
                    for turn, speaker in diarization.speaker_diarization:
                        results.append({
                            "start": float(turn.start),
                            "end": float(turn.end),
                            "speaker": str(speaker)
                        })
                # 旧版 API（itertracks）
                elif hasattr(diarization, 'itertracks'):
                    for turn, _, speaker in diarization.itertracks(yield_label=True):
                        results.append({
                            "start": float(turn.start),
                            "end": float(turn.end),
                            "speaker": str(speaker)
                        })
                else:
                    logger.warning(f"未知的 diarization 格式: {type(diarization)}")
                    return []
            except Exception as parse_error:
                logger.error(f"解析 diarization 结果失败: {parse_error}")
                return []

            logger.info(f"✅ 说话人分离完成，识别到 {len(set(r['speaker'] for r in results))} 个说话人")

            return results

        except Exception as e:
            logger.error_occurred("DiarizationError", str(e))
            logger.error("说话人分离失败，可能是：")
            logger.error("1. 音频时长过短")
            logger.error("2. 音频质量问题")
            logger.error("3. 模型加载问题")
            return []

    def diarize_with_text(self, audio_input: str, text_segments: List[Dict]) -> List[Dict]:
        """
        将说话人分离结果与语音识别文本结合

        Args:
            audio_input: 音频文件路径
            text_segments: Whisper 识别结果，格式: [{"start": 0.1, "end": 2.3, "text": "..."}]

        Returns:
            带说话人标签的文本段列表
        """
        diarization_results = self.diarize(audio_input)

        if not diarization_results:
            return []

        # 为每个文本段分配说话人
        results = []
        for text_seg in text_segments:
            # 找到该文本段时间范围内出现最多的说话人
            speaker_counts = {}
            text_start = text_seg["start"]
            text_end = text_seg["end"]

            for dia_seg in diarization_results:
                # 计算时间重叠
                overlap_start = max(text_start, dia_seg["start"])
                overlap_end = min(text_end, dia_seg["end"])
                overlap_duration = overlap_end - overlap_start

                if overlap_duration > 0:
                    speaker = dia_seg["speaker"]
                    speaker_counts[speaker] = speaker_counts.get(speaker, 0) + overlap_duration

            # 选择重叠时间最长的说话人
            if speaker_counts:
                dominant_speaker = max(speaker_counts, key=speaker_counts.get)
                results.append({
                    "start": text_seg["start"],
                    "end": text_seg["end"],
                    "text": text_seg["text"],
                    "speaker": dominant_speaker
                })
            else:
                results.append({
                    "start": text_seg["start"],
                    "end": text_seg["end"],
                    "text": text_seg["text"],
                    "speaker": "UNKNOWN"
                })

        return results

    def register_speaker(self, audio_input: str, speaker_id: str) -> bool:
        """
        注册新说话人声纹

        Args:
            audio_input: 音频文件路径（建议 10-30 秒纯净语音）
            speaker_id: 说话人唯一标识（如 "伟哥"）

        Returns:
            是否注册成功
        """
        try:
            logger.info(f"正在注册说话人声纹: {speaker_id}")

            from pyannote.audio import Model, Inference

            model = Model.from_pretrained("pyannote/wespeaker-voxceleb-resnet34-lm", token=self.hf_token)
            inference = Inference(model, window="whole")
            inference.to(self.device)

            # 使用 soundfile 读取音频，避免 AudioDecoder 问题
            waveform, sample_rate = sf.read(audio_input)

            # 转换为 torch tensor 并调整维度 (channels, time)
            if len(waveform.shape) == 1:
                waveform = waveform.reshape(1, -1)
            else:
                waveform = waveform.T  # (time, channels) -> (channels, time)

            waveform_tensor = torch.from_numpy(waveform).float().to(self.device)

            # 提取说话人嵌入向量（Inference 直接返回 numpy 数组）
            with torch.no_grad():
                embedding = inference({"waveform": waveform_tensor, "sample_rate": sample_rate})
                # Inference 已经返回 numpy 数组，格式为 (256,)
                if isinstance(embedding, torch.Tensor):
                    embedding = embedding.cpu().numpy()
                # 确保 embedding 是二维数组 (1, 256)
                if embedding.ndim == 1:
                    embedding = embedding.reshape(1, -1)

            # 保存到数据库（内存）
            self.speaker_db[speaker_id] = embedding

            # 根据配置决定是否保存到文件
            if self.save_to_disk:
                np.save(os.path.join(self.speaker_db_dir, f"{speaker_id}.npy"), embedding)
                logger.info(f"✅ 说话人声纹注册成功: {speaker_id}（已保存到磁盘）")
            else:
                logger.info(f"✅ 说话人声纹注册成功: {speaker_id}（仅内存）")

            return True

        except Exception as e:
            logger.error_occurred("RegistrationError", str(e))
            return False

    def load_speaker_db(self):
        """加载所有已注册的说话人声纹"""
        # 只在启用磁盘保存时才清空并加载文件
        # 如果 save_to_disk=False，保留内存中的数据
        if self.save_to_disk:
            self.speaker_db.clear()
            for file_path in Path(self.speaker_db_dir).glob("*.npy"):
                speaker_id = file_path.stem
                embedding = np.load(file_path)
                self.speaker_db[speaker_id] = embedding
            logger.info(f"已加载 {len(self.speaker_db)} 个说话人声纹")
        else:
            # 仅内存模式，不清空已有数据
            logger.debug(f"仅内存模式，保留 {len(self.speaker_db)} 个内存声纹")

    def verify_speaker(self, audio_input: str, threshold: float = None, auto_register: bool = None) -> Tuple[str, float]:
        """
        验证音频中的说话人身份

        Args:
            audio_input: 音频文件路径
            threshold: 相似度阈值（0-1），高于此值才认为是匹配
            auto_register: 是否自动注册新用户（None=使用配置默认值）

        Returns:
            (说话人ID, 相似度)，如果未匹配则返回 ("UNKNOWN", 0)
        """
        # 确定阈值（使用传入值或配置值）
        if threshold is None:
            from voice_assistant.core.config import SPEAKER_CONFIG
            threshold = SPEAKER_CONFIG.get("verify_threshold", 0.6)

        # 确定是否自动注册
        if auto_register is None:
            auto_register = self.auto_register

        # 调试：打印当前数据库状态
        logger.debug(f"验证说话人前，数据库中有 {len(self.speaker_db)} 个说话人: {list(self.speaker_db.keys())}")

        if not self.speaker_db:
            logger.warning("声纹数据库为空，无法验证说话人")

            # 如果启用了自动注册，自动注册为用户N
            if auto_register:
                return self._auto_register_new_speaker(audio_input)
            else:
                return "UNKNOWN", 0.0

        try:
            from pyannote.audio import Model, Inference

            model = Model.from_pretrained("pyannote/wespeaker-voxceleb-resnet34-lm", token=self.hf_token)
            inference = Inference(model, window="whole")
            inference.to(self.device)

            # 使用 soundfile 读取音频，避免 AudioDecoder 问题
            waveform, sample_rate = sf.read(audio_input)

            # 转换为 torch tensor 并调整维度 (channels, time)
            if len(waveform.shape) == 1:
                waveform = waveform.reshape(1, -1)
            else:
                waveform = waveform.T  # (time, channels) -> (channels, time)

            waveform_tensor = torch.from_numpy(waveform).float().to(self.device)

            # 提取嵌入向量（Inference 直接返回 numpy 数组）
            with torch.no_grad():
                embedding = inference({"waveform": waveform_tensor, "sample_rate": sample_rate})
                # Inference 已经返回 numpy 数组，格式为 (256,)
                if isinstance(embedding, torch.Tensor):
                    embedding = embedding.cpu().numpy()
                # 确保 embedding 是二维数组 (1, 256)
                if embedding.ndim == 1:
                    embedding = embedding.reshape(1, -1)

            # 计算与数据库中每个声纹的相似度
            best_match = "UNKNOWN"
            best_score = 0.0

            for speaker_id, registered_embedding in self.speaker_db.items():
                # 确保都是一维向量
                emb_flat = embedding.flatten()
                reg_emb_flat = registered_embedding.flatten()

                # 使用余弦相似度
                score = np.dot(emb_flat, reg_emb_flat) / (
                    np.linalg.norm(emb_flat) * np.linalg.norm(reg_emb_flat)
                )

                if score > best_score:
                    best_score = score
                    best_match = speaker_id

            if best_score >= threshold:
                logger.info(f"✅ 说话人验证成功: {best_match} (相似度: {best_score:.3f})")
                return best_match, best_score
            else:
                logger.info(f"⚠️ 说话人未知 (最高相似度: {best_score:.3f}, 阈值: {threshold})")

                # 如果启用了自动注册，自动注册为新用户
                # 注意：使用传入的 auto_register 参数，而不是 self.auto_register
                if auto_register:
                    return self._auto_register_new_speaker(audio_input, embedding)
                else:
                    return "UNKNOWN", best_score

        except Exception as e:
            logger.error_occurred("VerificationError", str(e))
            return "UNKNOWN", 0.0

    def get_registered_speakers(self) -> List[str]:
        """获取所有已注册的说话人列表"""
        # 仅在保存到磁盘且内存为空时加载
        if self.save_to_disk and not self.speaker_db:
            self.load_speaker_db()
        return list(self.speaker_db.keys())

    def extract_audio_segment(self, audio_input: str, start: float, end: float, output_file: str) -> bool:
        """
        提取音频的指定时间段并保存到新文件

        Args:
            audio_input: 输入音频文件路径
            start: 开始时间（秒）
            end: 结束时间（秒）
            output_file: 输出文件路径

        Returns:
            是否提取成功
        """
        try:
            # 读取音频文件
            waveform, sample_rate = sf.read(audio_input)

            # 计算采样点索引
            start_sample = int(start * sample_rate)
            end_sample = int(end * sample_rate)

            # 边界检查
            start_sample = max(0, start_sample)
            end_sample = min(len(waveform), end_sample)

            if end_sample <= start_sample:
                logger.warning(f"无效的时间段: {start}-{end} 秒")
                return False

            # 提取音频段
            segment = waveform[start_sample:end_sample]

            # 保存到文件
            sf.write(output_file, segment, sample_rate)

            logger.debug(f"音频段提取成功: {start}-{end} 秒 -> {output_file}")
            return True

        except Exception as e:
            logger.error_occurred("ExtractSegmentError", str(e))
            return False

    def delete_speaker(self, speaker_id: str) -> bool:
        """删除已注册的说话人"""
        try:
            if speaker_id in self.speaker_db:
                del self.speaker_db[speaker_id]

            # 删除文件
            file_path = os.path.join(self.speaker_db_dir, f"{speaker_id}.npy")
            if os.path.exists(file_path):
                os.remove(file_path)

            logger.info(f"已删除说话人声纹: {speaker_id}")
            return True

        except Exception as e:
            logger.error_occurred("DeleteError", str(e))
            return False

    def _auto_register_new_speaker(self, audio_input: str, embedding: np.ndarray = None) -> Tuple[str, float]:
        """
        自动注册新说话人

        Args:
            audio_input: 音频文件路径
            embedding: 预提取的嵌入向量（可选）

        Returns:
            (新说话人ID, 相似度)
        """
        # 获取当前最大的用户编号
        max_user_num = 0
        for speaker_id in self.speaker_db.keys():
            if speaker_id.startswith("用户"):
                try:
                    num = int(speaker_id.replace("用户", ""))
                    if num > max_user_num:
                        max_user_num = num
                except ValueError:
                    pass

        # 生成新的用户ID
        new_speaker_id = f"用户{max_user_num + 1}"

        try:
            # 如果没有提供嵌入向量，需要提取
            if embedding is None:
                from pyannote.audio import Model, Inference

                model = Model.from_pretrained("pyannote/wespeaker-voxceleb-resnet34-lm", token=self.hf_token)
                inference = Inference(model, window="whole")
                inference.to(self.device)

                # 使用 soundfile 读取音频，避免 AudioDecoder 问题
                waveform, sample_rate = sf.read(audio_input)

                # 转换为 torch tensor 并调整维度 (channels, time)
                if len(waveform.shape) == 1:
                    waveform = waveform.reshape(1, -1)
                else:
                    waveform = waveform.T  # (time, channels) -> (channels, time)

                waveform_tensor = torch.from_numpy(waveform).float().to(self.device)

                # 提取嵌入向量（Inference 直接返回 numpy 数组）
                with torch.no_grad():
                    embedding = inference({"waveform": waveform_tensor, "sample_rate": sample_rate})
                    # Inference 已经返回 numpy 数组，格式为 (256,)
                    if isinstance(embedding, torch.Tensor):
                        embedding = embedding.cpu().numpy()
                    # 确保 embedding 是二维数组 (1, 256)
                    if embedding.ndim == 1:
                        embedding = embedding.reshape(1, -1)
            else:
                # embedding 已经是 numpy 数组，确保是二维格式
                if embedding.ndim == 1:
                    embedding = embedding.reshape(1, -1)

            # 保存到数据库（内存）
            self.speaker_db[new_speaker_id] = embedding
            logger.debug(f"已添加 {new_speaker_id} 到数据库，当前有 {len(self.speaker_db)} 个说话人")

            # 根据配置决定是否保存到文件
            if self.save_to_disk:
                np.save(os.path.join(self.speaker_db_dir, f"{new_speaker_id}.npy"), embedding)
                logger.info(f"✅ 自动注册新说话人: {new_speaker_id}（已保存到磁盘）")
            else:
                logger.info(f"✅ 自动注册新说话人: {new_speaker_id}（仅内存）")

            return new_speaker_id, 1.0  # 相似度返回 1.0（因为是自己注册的）

        except Exception as e:
            logger.error_occurred("AutoRegisterError", str(e))
            return "UNKNOWN", 0.0


# 兼容性导出
SpeakerRecognizer.__name__ = "SpeakerRecognizer"
