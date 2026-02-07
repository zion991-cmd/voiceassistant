"""
语音合成模块 - 使用 Microsoft Edge TTS
支持异步合成和播放
"""

import edge_tts
import asyncio
import os
import io
import time
from voice_assistant.core.config import Config
from voice_assistant.utils.logger import get_logger

logger = get_logger("TTSEngine")


class TTSEngine:
    def __init__(self):
        tts_config = Config.TTS_CONFIG

        self.voice = tts_config["voice"]
        self.rate = tts_config["rate"]
        self.pitch = tts_config["pitch"]
        self.volume = tts_config["volume"]
        self._is_playing = False
        self._max_retries = 3  # 最大重试次数
        self._retry_delay = 2  # 重试延迟（秒）

    async def synthesize(self, text, output_mode=None, retry_count=0):
        """
        将文字合成为语音
        output_mode: "file" 返回文件路径, "memory" 返回音频数据
        retry_count: 当前重试次数（内部使用）
        """
        if output_mode is None:
            output_mode = Config.AUDIO_TRANSFER_MODE

        try:
            logger.tts_synthesizing()
            logger.debug(f"合成文本: {text}")

            # 创建 TTS 对象
            communicate = edge_tts.Communicate(
                text,
                self.voice,
                rate=self.rate,
                pitch=self.pitch,
                volume=self.volume
            )

            if output_mode == "memory":
                # 内存模式 - 直接返回音频数据
                audio_data = bytearray()
                async for chunk in communicate.stream():
                    if chunk["type"] == "audio":
                        audio_data.extend(chunk["data"])

                duration = len(audio_data) / (192 * 1000)  # 估算时长
                logger.tts_complete(duration, "内存模式")
                logger.debug(f"音频数据大小: {len(audio_data)} 字节")

                return {
                    "data": bytes(audio_data),
                    "format": "mp3"
                }
            else:
                # 文件模式
                output_file = Config.TEMP_FILES["response"]
                await communicate.save(output_file)

                duration = await self._get_audio_duration(output_file)
                logger.tts_complete(duration, f"文件模式: {output_file}")
                logger.debug(f"音频文件: {output_file}")

                return output_file

        except Exception as e:
            error_msg = str(e)
            # 检查是否为可重试的错误（403、连接错误等）
            if self._should_retry(error_msg) and retry_count < self._max_retries:
                retry_count += 1
                logger.warning(f"TTS 请求失败（第 {retry_count} 次重试）: {error_msg}")
                time.sleep(self._retry_delay)
                return await self.synthesize(text, output_mode, retry_count)
            else:
                logger.error_occurred("TTSError", error_msg)
                return None

    def _should_retry(self, error_msg):
        """判断是否应该重试"""
        retryable_errors = [
            '403',  # Forbidden - 微软服务限流
            '408',  # Request Timeout
            '429',  # Too Many Requests
            '500',  # Internal Server Error
            '502',  # Bad Gateway
            '503',  # Service Unavailable
            '504',  # Gateway Timeout
            'ConnectionError',  # 连接错误
            'Timeout',  # 超时
            'Invalid response status',  # edge-tts 通用错误
        ]
        return any(err in error_msg for err in retryable_errors)

    async def _get_audio_duration(self, audio_file):
        """获取音频文件时长"""
        try:
            from pydub import AudioSegment
            audio = AudioSegment.from_file(audio_file)
            return len(audio) / 1000.0  # 转换为秒
        except:
            return 0

    def play_audio(self, audio_input):
        """
        播放音频
        audio_input: 文件路径 或 包含音频数据的字典
        """
        try:
            if self._is_playing:
                print("⚠️  正在播放中，跳过")
                return

            self._is_playing = True

            import pygame
            pygame.mixer.init()

            if isinstance(audio_input, dict):
                # 内存模式 - 需要先保存到临时文件
                temp_file = "temp_play.mp3"
                with open(temp_file, 'wb') as f:
                    f.write(audio_input["data"])
                pygame.mixer.music.load(temp_file)
            else:
                # 文件模式
                pygame.mixer.music.load(audio_input)

            pygame.mixer.music.play()

            # 等待播放完成
            while pygame.mixer.music.get_busy():
                import time
                time.sleep(0.1)

            pygame.mixer.quit()

            # 清理临时文件
            if isinstance(audio_input, dict) and os.path.exists(temp_file):
                os.remove(temp_file)
                logger.file_deleted(temp_file)

            self._is_playing = False

        except ImportError:
            logger.error_occurred("ImportError", "请安装 pygame 以播放音频: pip install pygame")
            self._is_playing = False
        except Exception as e:
            logger.error_occurred("PlayError", str(e))
            self._is_playing = False

    def synthesize_and_play(self, text):
        """合成并播放语音（同步包装）"""
        audio_data = asyncio.run(self.synthesize(text))
        if audio_data:
            self.play_audio(audio_data)
            return audio_data
        return None

    async def list_voices(self):
        """列出所有可用的声音"""
        voices = await edge_tts.list_voices()
        # 筛选中文声音
        zh_voices = [v for v in voices if "zh" in v["Locale"]]

        print("\n🎙️  可用中文声音:")
        print("-" * 80)
        for voice in zh_voices[:10]:  # 只显示前10个
            print(f"名称: {voice['Name']}")
            print(f"描述: {voice['FriendlyName']}")
            print(f"性别: {voice['Gender']}")
            print("-" * 40)

        return zh_voices

    async def test_voice(self, voice_name=None):
        """测试指定的语音是否可用"""
        test_voice = voice_name or self.voice
        try:
            communicate = edge_tts.Communicate("测试", test_voice)
            # 尝试获取第一个chunk来验证
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    print(f"✅ 语音 '{test_voice}' 可用")
                    return True
                break
            return True
        except Exception as e:
            print(f"❌ 语音 '{test_voice}' 不可用: {str(e)}")
            return False


# 兼容性导出
TTSEngine.__name__ = "TTSEngine"
