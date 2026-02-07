"""
配置文件测试
"""

import unittest
import os
from voice_assistant.core.config import Config


class TestConfig(unittest.TestCase):
    """配置文件测试"""

    def test_whisper_config_exists(self):
        """测试 Whisper 配置是否存在"""
        self.assertIn('model_size', Config.WHISPER_CONFIG)
        self.assertIn('device', Config.WHISPER_CONFIG)
        self.assertIn('compute_type', Config.WHISPER_CONFIG)
        self.assertIn('language', Config.WHISPER_CONFIG)
        self.assertIn('vad_filter', Config.WHISPER_CONFIG)

    def test_whisper_model_size_valid(self):
        """测试 Whisper 模型大小是否有效"""
        valid_sizes = ['tiny', 'base', 'small', 'medium', 'large', 'large-v2', 'large-v3']
        self.assertIn(Config.WHISPER_CONFIG['model_size'], valid_sizes)

    def test_whisper_device_valid(self):
        """测试 Whisper 设备是否有效"""
        valid_devices = ['cpu', 'cuda']
        self.assertIn(Config.WHISPER_CONFIG['device'], valid_devices)

    def test_whisper_compute_type_valid(self):
        """测试 Whisper 计算类型是否有效"""
        valid_types = ['int8', 'int16', 'float32', 'float16']
        self.assertIn(Config.WHISPER_CONFIG['compute_type'], valid_types)

    def test_ollama_config_exists(self):
        """测试 Ollama 配置是否存在"""
        self.assertIn('model', Config.OLLAMA_CONFIG)
        self.assertIn('host', Config.OLLAMA_CONFIG)
        self.assertIn('options', Config.OLLAMA_CONFIG)

    def test_ollama_host_format(self):
        """测试 Ollama 主机格式"""
        self.assertTrue(Config.OLLAMA_CONFIG['host'].startswith('http://'))
        self.assertIn(':', Config.OLLAMA_CONFIG['host'])

    def test_tts_config_exists(self):
        """测试 TTS 配置是否存在"""
        self.assertIn('voice', Config.TTS_CONFIG)
        self.assertIn('rate', Config.TTS_CONFIG)
        self.assertIn('pitch', Config.TTS_CONFIG)
        self.assertIn('volume', Config.TTS_CONFIG)

    def test_audio_config_exists(self):
        """测试音频配置是否存在"""
        self.assertIn('sample_rate', Config.AUDIO_CONFIG)
        self.assertIn('channels', Config.AUDIO_CONFIG)
        self.assertIn('chunk', Config.AUDIO_CONFIG)
        self.assertIn('silence_threshold', Config.AUDIO_CONFIG)
        self.assertIn('silence_duration', Config.AUDIO_CONFIG)
        self.assertIn('min_recording_duration', Config.AUDIO_CONFIG)

    def test_audio_transfer_mode_valid(self):
        """测试音频中转模式是否有效"""
        valid_modes = ['memory', 'file']
        self.assertIn(Config.AUDIO_TRANSFER_MODE, valid_modes)

    def test_temp_files_config_exists(self):
        """测试临时文件配置是否存在"""
        self.assertIn('recording', Config.TEMP_FILES)
        self.assertIn('response', Config.TEMP_FILES)

    def test_system_prompt_exists(self):
        """测试系统提示词是否存在"""
        self.assertIsInstance(Config.SYSTEM_PROMPT, str)
        self.assertGreater(len(Config.SYSTEM_PROMPT), 0)

    def test_ui_config_exists(self):
        """测试 UI 配置是否存在"""
        self.assertIn('show_timestamp', Config.UI_CONFIG)
        self.assertIn('clear_screen', Config.UI_CONFIG)
        self.assertIn('show_debug_info', Config.UI_CONFIG)

    def test_audio_sample_rate_valid(self):
        """测试音频采样率"""
        self.assertEqual(Config.AUDIO_CONFIG['sample_rate'], 16000)

    def test_audio_channels_valid(self):
        """测试音频声道数"""
        self.assertEqual(Config.AUDIO_CONFIG['channels'], 1)


if __name__ == '__main__':
    unittest.main()
