"""
音频录制模块 - 支持静音检测 + Porcupine 唤醒词的持续录音
"""

import pyaudio
import wave
import numpy as np
import threading
import time
from collections import deque
from voice_assistant.core.config import Config
from voice_assistant.utils.logger import get_logger

logger = get_logger("AudioRecorder")


class AudioRecorder:
    def __init__(self):
        audio_config = Config.AUDIO_CONFIG

        self.format = pyaudio.paInt16
        self.channels = audio_config["channels"]
        self.rate = audio_config["sample_rate"]
        self.chunk = audio_config["chunk"]

        # 静音检测参数
        self.silence_threshold = audio_config["silence_threshold"]
        self.silence_duration = audio_config["silence_duration"]
        self.min_duration = audio_config["min_recording_duration"]

        # 录音状态
        self.is_recording = False
        self.frames = []
        self.p = pyaudio.PyAudio()
        self.stream = None

        # 静音检测相关
        self.silence_buffer = deque(maxlen=int(self.silence_duration * self.rate / self.chunk))
        self.recording_start_time = None

        # Porcupine 唤醒词相关
        self.porcupine = None  # Porcupine 唤醒词引擎
        self.use_porcupine = False  # 是否使用 Porcupine
        self.porcupine_frame_buffer = None  # Porcupine 帧缓冲区

        # 回调函数
        self.on_voice_detected = None  # 检测到语音
        self.on_silence_detected = None  # 检测到静音
        self.on_recording_complete = None  # 录音完成
        self.on_wake_word_detected = None  # 检测到唤醒词

        # 日志
        logger.debug(f"音频录制器初始化完成 (采样率: {self.rate}Hz, 静音阈值: {self.silence_threshold})")

    def set_porcupine(self, porcupine):
        """设置 Porcupine 唤醒词引擎"""
        self.porcupine = porcupine
        if porcupine and porcupine.enabled:
            self.use_porcupine = True
            logger.info("✅ Porcupine 已集成到录音器")
        else:
            self.use_porcupine = False

    def start_continuous_recording(self):
        """开始持续监听录音（阻塞模式）"""
        self.frames = []
        self.is_recording = True
        self.silence_buffer.clear()
        self.recording_start_time = time.time()

        # 打开音频流
        self.stream = self.p.open(
            format=self.format,
            channels=self.channels,
            rate=self.rate,
            input=True,
            frames_per_buffer=self.chunk,
            stream_callback=None  # 不使用回调，使用阻塞模式
        )

        logger.recording_start()
        logger.status_listening()

    def stop_recording(self):
        """停止录音"""
        self.is_recording = False

        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None

        logger.recording_stop(time.time() - self.recording_start_time if self.recording_start_time else 0)

    def process_audio_stream(self):
        """处理音频流（持续监听）"""
        silence_count = 0
        voice_detected = False

        while self.is_recording:
            try:
                # 读取音频数据
                data = self.stream.read(self.chunk, exception_on_overflow=False)

                # 转换为 numpy 数组进行能量计算
                audio_data = np.frombuffer(data, dtype=np.int16)
                energy = np.abs(audio_data).mean()

                # Porcupine 唤醒词检测（实时检测每一帧）
                if self.use_porcupine and self.porcupine:
                    # Porcupine 需要固定帧长 512，需要将 1024 的 chunk 分割
                    porcupine_sample_rate, porcupine_frame_length = self.porcupine.get_audio_params()
                    
                    # 如果需要重采样或调整帧长
                    if self.rate == porcupine_sample_rate:
                        # 采样率相同，直接分帧
                        # audio_data 是 numpy 数组，长度是样本数
                        # porcupine_frame_length 是 512 个样本
                        
                        for i in range(0, len(audio_data), porcupine_frame_length):
                            frame = audio_data[i:i + porcupine_frame_length]
                            if len(frame) == porcupine_frame_length:
                                keyword_index = self.porcupine.process_frame(frame)
                                if keyword_index >= 0:
                                    keyword_name = self.porcupine.get_keyword_name(keyword_index)
                                    logger.info(f"✓✓✓ Porcupine 检测到唤醒词: {keyword_name}")
                                    if self.on_wake_word_detected:
                                        self.on_wake_word_detected(keyword_name, audio_data)
                                    # 唤醒词检测后立即停止录音并返回
                                    self.stop_recording()
                                    return {"type": "wake_word", "keyword": keyword_name, "audio": audio_data}
                    else:
                        # 采样率不同，需要重采样（简化处理，跳过此帧）
                        pass

                # 检测语音活动
                is_silent = energy < self.silence_threshold

                # 始终保存音频帧（确保不丢失语音开头）
                self.frames.append(data)

                if is_silent:
                    silence_count += 1
                    self.silence_buffer.append(True)

                    # 检查是否达到静音停止条件
                    if (voice_detected and
                        len(self.silence_buffer) >= self.silence_buffer.maxlen and
                        all(self.silence_buffer)):

                        # 检查最小录音时长
                        recording_duration = time.time() - self.recording_start_time
                        if recording_duration >= self.min_duration:
                            logger.silence_detected(len(self.silence_buffer) * self.chunk / self.rate)
                            self.stop_recording()
                            return self._save_audio_data()
                        else:
                            # 录音太短，重置
                            logger.debug(f"录音太短 ({recording_duration:.2f}秒)，继续监听...")
                            self.frames = []
                            self.silence_buffer.clear()
                            self.recording_start_time = time.time()
                            voice_detected = False
                            silence_count = 0
                else:
                    # 检测到语音
                    if not voice_detected:
                        logger.voice_detected()
                        voice_detected = True
                        if self.on_voice_detected:
                            self.on_voice_detected()

                    silence_count = 0
                    self.silence_buffer.clear()

            except Exception as e:
                print(f"❌ 音频处理错误: {e}")
                break

        # 如果录音被强制停止
        if self.frames:
            return self._save_audio_data()

        return None

    def _save_audio_data(self):
        """保存音频数据"""
        if Config.AUDIO_TRANSFER_MODE == "memory":
            # 返回内存中的音频数据
            audio_data = b''.join(self.frames)
            recording_duration = len(self.frames) * self.chunk / self.rate
            logger.info(f"✅ 录音完成 (时长: {recording_duration:.2f}秒，内存模式)")
            logger.debug(f"音频数据大小: {len(audio_data)} 字节")
            return {
                "data": audio_data,
                "sample_rate": self.rate,
                "channels": self.channels,
                "duration": recording_duration
            }
        else:
            # 保存到临时文件
            import os
            filename = Config.TEMP_FILES["recording"]

            wf = wave.open(filename, 'wb')
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.p.get_sample_size(self.format))
            wf.setframerate(self.rate)
            wf.writeframes(b''.join(self.frames))
            wf.close()

            recording_duration = len(self.frames) * self.chunk / self.rate
            logger.info(f"✅ 录音完成 (时长: {recording_duration:.2f}秒，文件模式: {filename})")
            logger.debug(f"音频文件: {filename}")

            return filename

    def reset_recording(self):
        """重置录音状态（用于继续监听）"""
        self.frames = []
        self.silence_buffer.clear()
        self.recording_start_time = time.time()

    def close(self):
        """关闭音频设备"""
        self.stop_recording()
        self.p.terminate()
        logger.debug("音频设备已关闭")


# 兼容性导出
AudioRecorder.__name__ = "AudioRecorder"
