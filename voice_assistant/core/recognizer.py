"""
语音识别模块 - 使用 Fast-Whisper 进行语音转文字
支持内存和文件两种输入模式
"""

import numpy as np
import io
import soundfile as sf
from voice_assistant.core.config import Config
from voice_assistant.utils.logger import get_logger

logger = get_logger("SpeechRecognizer")


class SpeechRecognizer:
    def __init__(self):
        whisper_config = Config.WHISPER_CONFIG

        self.model = None
        self.device = whisper_config["device"]
        self.model_size = whisper_config["model_size"]
        self.compute_type = whisper_config["compute_type"]
        self.language = whisper_config["language"]
        self.vad_filter = whisper_config["vad_filter"]
        self.chunk_length = whisper_config.get("chunk_length", 60)
        self.load_model()

    def load_model(self):
        """加载 Whisper 模型"""
        logger.model_loading(self.model_size)

        try:
            from faster_whisper import WhisperModel

            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type
            )
            logger.model_loaded(self.model_size, self.device)
        except ImportError:
            error_msg = "请先安装 faster-whisper: pip install fast-whisper"
            logger.error_occurred("ImportError", error_msg)
            raise ImportError(error_msg)
        except Exception as e:
            logger.error_occurred("ModelLoadError", str(e))
            raise Exception(f"模型加载失败: {e}")

    def transcribe(self, audio_input):
        """
        将音频转换为文字
        audio_input: 文件路径 或 包含音频数据的字典
        """
        try:
            logger.transcribing()

            # 读取音频数据
            if isinstance(audio_input, dict):
                # 内存模式
                audio_data = audio_input["data"]
                sr = audio_input["sample_rate"]

                # 转换为 numpy 数组
                audio = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

                if sr != 16000:
                    import librosa
                    audio = librosa.resample(audio, orig_sr=sr, target_sr=16000)
            else:
                # 文件模式
                audio, sr = sf.read(audio_input)

                # 转换数据类型为 float32
                if audio.dtype == np.int16:
                    audio = audio.astype(np.float32) / 32768.0
                elif audio.dtype == np.float64:
                    audio = audio.astype(np.float32)

                if sr != 16000:
                    import librosa
                    audio = librosa.resample(audio, orig_sr=sr, target_sr=16000)

            # 进行转录
            segments, info = self.model.transcribe(
                audio,
                language=self.language if self.language != "auto" else None,
                vad_filter=self.vad_filter,
                word_timestamps=True,
                chunk_length=self.chunk_length
            )

            # 获取识别结果
            result_text = ""
            for segment in segments:
                result_text += segment.text

            # 打印识别信息
            logger.transcribed(result_text, info.language, info.language_probability)

            return result_text.strip()

        except Exception as e:
            logger.error_occurred("TranscribeError", str(e))
            return ""

    def transcribe_with_timestamps(self, audio_input):
        """转录并返回带时间戳的结果"""
        try:
            # 读取音频数据
            if isinstance(audio_input, dict):
                audio_data = audio_input["data"]
                sr = audio_input["sample_rate"]
                audio = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0

                if sr != 16000:
                    import librosa
                    audio = librosa.resample(audio, orig_sr=sr, target_sr=16000)
            else:
                audio, sr = sf.read(audio_input)

                if audio.dtype == np.int16:
                    audio = audio.astype(np.float32) / 32768.0

                if sr != 16000:
                    import librosa
                    audio = librosa.resample(audio, orig_sr=sr, target_sr=16000)

            segments, info = self.model.transcribe(
                audio,
                language=self.language if self.language != "auto" else None,
                vad_filter=self.vad_filter,
                word_timestamps=True,
                chunk_length=self.chunk_length
            )

            results = []
            for segment in segments:
                results.append({
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text
                })

            return results

        except Exception as e:
            print(f"❌ 语音识别失败: {e}")
            return []


# 兼容性导出
SpeechRecognizer.__name__ = "SpeechRecognizer"
