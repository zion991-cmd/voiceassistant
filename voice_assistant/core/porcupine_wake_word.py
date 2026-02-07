"""
Porcupine 唤醒词引擎封装
"""

import pvporcupine
import numpy as np
from voice_assistant.core.config import Config
from voice_assistant.utils.logger import get_logger

logger = get_logger("PorcupineWakeWord")


class PorcupineWakeWord:
    """Porcupine 唤醒词检测引擎"""

    def __init__(self):
        """初始化 Porcupine 唤醒词引擎"""
        self.enabled = False
        self.porcupine = None
        self.keywords = []
        self.access_key = None

    def initialize(self, access_key, keywords=["jarvis", "奔富"], sensitivities=None):
        """
        初始化 Porcupine 引擎

        Args:
            access_key: Porcupine Access Key
            keywords: 唤醒词列表
            sensitivities: 灵敏度列表 (0-1)，默认 0.5
        """
        try:
            self.access_key = access_key

            if sensitivities is None:
                sensitivities = [0.5] * len(keywords)

            # 初始化 Porcupine
            self.porcupine = pvporcupine.create(
                access_key=access_key,
                keywords=keywords,
                sensitivities=sensitivities
            )
            self.keywords = keywords
            self.enabled = True

            logger.info(f"✓ Porcupine 初始化成功")
            logger.info(f"  唤醒词: {', '.join(keywords)}")
            logger.info(f"  灵敏度: {sensitivities}")
            logger.info(f"  采样率: {self.porcupine.sample_rate}")
            logger.info(f"  帧长: {self.porcupine.frame_length}")

        except Exception as e:
            logger.error(f"Porcupine 初始化失败: {e}")
            self.enabled = False

    def process_frame(self, pcm_data):
        """
        处理音频帧，检测唤醒词

        Args:
            pcm_data: 音频 PCM 数据 (int16 列表或numpy数组)

        Returns:
            keyword_index: 唤醒词索引，-1 表示未检测到
        """
        if not self.enabled or self.porcupine is None:
            return -1

        try:
            # 转换为 numpy 数组
            if not isinstance(pcm_data, np.ndarray):
                pcm_data = np.array(pcm_data, dtype=np.int16)

            # 检测唤醒词
            keyword_index = self.porcupine.process(pcm_data)
            return keyword_index

        except Exception as e:
            logger.error(f"唤醒词检测失败: {e}")
            return -1

    def get_keyword_name(self, index):
        """
        获取唤醒词名称

        Args:
            index: 唤醒词索引

        Returns:
            唤醒词字符串，index 无效返回 None
        """
        if 0 <= index < len(self.keywords):
            return self.keywords[index]
        return None

    def get_audio_params(self):
        """
        获取音频参数

        Returns:
            (sample_rate, frame_length)
        """
        if self.porcupine:
            return self.porcupine.sample_rate, self.porcupine.frame_length
        return 16000, 512  # 默认值

    def cleanup(self):
        """释放资源"""
        if self.porcupine:
            self.porcupine.delete()
            logger.info("Porcupine 资源已释放")
            self.porcupine = None
            self.enabled = False
