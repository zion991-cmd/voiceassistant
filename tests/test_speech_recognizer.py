"""
语音识别模块测试
"""

import unittest
import numpy as np
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock
from voice_assistant.core.recognizer import SpeechRecognizer


class TestSpeechRecognizer(unittest.TestCase):
    """语音识别器测试"""

    def setUp(self):
        """测试初始化"""
        # Mock faster_whisper (由于是在 load_model 内动态导入)
        self.whisper_patcher = patch('faster_whisper.WhisperModel')
        self.mock_whisper_model_class = self.whisper_patcher.start()

        # 创建 model 实例的 mock
        self.mock_whisper_model = Mock()

        # 让 WhisperModel 返回 model 实例
        self.mock_whisper_model_class.return_value = self.mock_whisper_model

        # 初始化识别器
        self.recognizer = SpeechRecognizer()

    def tearDown(self):
        """测试清理"""
        self.whisper_patcher.stop()

    def test_recognizer_initialization(self):
        """测试识别器初始化"""
        self.assertIsNotNone(self.recognizer)
        self.assertIsNotNone(self.recognizer.model)
        self.assertEqual(self.recognizer.device, 'cpu')
        self.assertIsInstance(self.recognizer.model_size, str)

    def test_recognizer_config_values(self):
        """测试识别器配置值"""
        self.assertEqual(self.recognizer.language, 'zh')
        self.assertTrue(self.recognizer.vad_filter)
        self.assertIsInstance(self.recognizer.compute_type, str)

    def test_model_loading_calls_whisper(self):
        """测试模型加载调用 Whisper"""
        self.mock_whisper_model_class.assert_called_once()
        call_args = self.mock_whisper_model_class.call_args
        self.assertEqual(call_args[0][0], self.recognizer.model_size)
        self.assertEqual(call_args[1]['device'], self.recognizer.device)
        self.assertEqual(call_args[1]['compute_type'], self.recognizer.compute_type)

    def test_transcribe_with_file_input(self):
        """测试文件输入转录"""
        # 创建模拟音频文件
        audio_data = np.random.randint(-1000, 1000, size=16000, dtype=np.int16)
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
            tmp_filename = tmp_file.name

        import soundfile as sf
        sf.write(tmp_filename, audio_data.astype(np.float32)/32768.0, 16000)

        try:
            # Mock transcribe 返回值
            mock_segment = Mock()
            mock_segment.text = "测试文本"

            mock_info = Mock()
            mock_info.language = "zh"
            mock_info.language_probability = 0.98

            self.mock_whisper_model.transcribe.return_value = (
                iter([mock_segment]),
                mock_info
            )

            # 测试转录
            result = self.recognizer.transcribe(tmp_filename)

            self.assertIsInstance(result, str)
            self.assertEqual(result, "测试文本")
            self.mock_whisper_model.transcribe.assert_called_once()

        finally:
            os.unlink(tmp_filename)

    def test_transcribe_with_dict_input(self):
        """测试字典输入转录"""
        # 创建模拟音频数据
        audio_data = np.random.randint(-1000, 1000, size=16000, dtype=np.int16)
        audio_dict = {
            'data': audio_data.tobytes(),
            'sample_rate': 16000,
            'channels': 1,
            'duration': 1.0
        }

        # Mock transcribe 返回值
        mock_segment = Mock()
        mock_segment.text = "你好世界"

        mock_info = Mock()
        mock_info.language = "zh"
        mock_info.language_probability = 0.95

        self.mock_whisper_model.transcribe.return_value = (
            iter([mock_segment]),
            mock_info
        )

        # 测试转录
        result = self.recognizer.transcribe(audio_dict)

        self.assertIsInstance(result, str)
        self.assertEqual(result, "你好世界")

    def test_transcribe_handles_empty_result(self):
        """测试转录处理空结果"""
        audio_dict = {
            'data': b'',
            'sample_rate': 16000,
            'channels': 1,
            'duration': 0.1
        }

        # Mock transcribe 返回空结果
        self.mock_whisper_model.transcribe.return_value = (iter([]), Mock())

        result = self.recognizer.transcribe(audio_dict)

        self.assertEqual(result, "")

    def test_transcribe_handles_exception(self):
        """测试转录处理异常"""
        audio_dict = {
            'data': b'invalid',
            'sample_rate': 16000,
            'channels': 1,
            'duration': 0.1
        }

        # Mock transcribe 抛出异常
        self.mock_whisper_model.transcribe.side_effect = Exception("测试异常")

        result = self.recognizer.transcribe(audio_dict)

        self.assertEqual(result, "")

    def test_transcribe_with_timestamps(self):
        """测试带时间戳的转录"""
        # Mock transcribe 返回值
        mock_segment = Mock()
        mock_segment.start = 0.0
        mock_segment.end = 2.5
        mock_segment.text = "测试"

        mock_info = Mock()
        mock_info.language = "zh"
        mock_info.language_probability = 1.0

        self.mock_whisper_model.transcribe.return_value = (
            iter([mock_segment]),
            mock_info
        )

        # 创建有效的 int16 音频数据
        audio_data = np.random.randint(-1000, 1000, size=16000, dtype=np.int16)
        audio_dict = {
            'data': audio_data.tobytes(),
            'sample_rate': 16000,
            'channels': 1,
            'duration': 1.0
        }

        result = self.recognizer.transcribe_with_timestamps(audio_dict)

        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['text'], "测试")
        self.assertIn('start', result[0])
        self.assertIn('end', result[0])

    def test_audio_conversion_int16_to_float32(self):
        """测试音频转换 int16 到 float32"""
        # 创建 int16 音频数据
        audio_int16 = np.array([32767, 0, -32768, 1000], dtype=np.int16)

        # 转换后的 float32 数据应该接近 [-1.0, 0.0, -1.0, 0.0305]
        audio_float32 = audio_int16.astype(np.float32) / 32768.0

        self.assertAlmostEqual(audio_float32[0], 1.0, places=2)
        self.assertAlmostEqual(audio_float32[1], 0.0, places=2)
        self.assertAlmostEqual(audio_float32[2], -1.0, places=2)
        self.assertAlmostEqual(audio_float32[3], 0.0305, places=2)


class TestSpeechRecognizerIntegration(unittest.TestCase):
    """语音识别器集成测试"""

    @unittest.skip("需要 Whisper 模型")
    def test_real_transcription(self):
        """测试真实转录（需要 Whisper 模型）"""
        self.skipTest("需要 Whisper 模型，在 CI 环境中跳过")

    @unittest.skip("需要 Whisper 模型")
    def test_model_loading_performance(self):
        """测试模型加载性能"""
        self.skipTest("需要 Whisper 模型，在 CI 环境中跳过")


if __name__ == '__main__':
    unittest.main()
