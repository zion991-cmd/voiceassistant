"""
音频录制模块测试
"""

import unittest
import numpy as np
import tempfile
import os
from unittest.mock import Mock, patch, MagicMock
from voice_assistant.core.recorder import AudioRecorder


class TestAudioRecorder(unittest.TestCase):
    """音频录制器测试"""

    def setUp(self):
        """测试初始化"""
        # 使用 Mock 避免 PyAudio 实例化
        self.patcher = patch('voice_assistant.core.recorder.pyaudio')
        self.mock_pyaudio = self.patcher.start()

        # 创建 PyAudio mock
        self.mock_pyaudio_instance = Mock()
        self.mock_pyaudio.PyAudio.return_value = self.mock_pyaudio_instance
        self.mock_pyaudio.paInt16 = 16  # 设置 paInt16 的值

        self.recorder = AudioRecorder()

    def tearDown(self):
        """测试清理"""
        self.patcher.stop()

    def test_recorder_initialization(self):
        """测试录音器初始化"""
        self.assertIsNotNone(self.recorder)
        self.assertIsNotNone(self.recorder.p)
        self.assertEqual(self.recorder.format, 16)  # pyaudio.paInt16
        self.assertEqual(self.recorder.channels, 1)
        self.assertEqual(self.recorder.rate, 16000)
        self.assertEqual(self.recorder.chunk, 1024)

    def test_recorder_config_values(self):
        """测试录音器配置值"""
        self.assertGreater(self.recorder.silence_threshold, 0)
        self.assertGreater(self.recorder.silence_duration, 0)
        self.assertGreater(self.recorder.min_duration, 0)
        # silence_buffer 初始为空，检查 maxlen
        expected_maxlen = int(self.recorder.silence_duration * self.recorder.rate / self.recorder.chunk)
        self.assertEqual(self.recorder.silence_buffer.maxlen, expected_maxlen)

    def test_frames_initialization(self):
        """测试帧列表初始化"""
        self.assertIsNotNone(self.recorder.frames)
        self.assertEqual(len(self.recorder.frames), 0)

    def test_silence_buffer_initialization(self):
        """测试静音缓冲区初始化"""
        self.assertIsNotNone(self.recorder.silence_buffer)
        expected_maxlen = int(self.recorder.silence_duration * self.recorder.rate / self.recorder.chunk)
        self.assertEqual(self.recorder.silence_buffer.maxlen, expected_maxlen)
        self.assertEqual(len(self.recorder.silence_buffer), 0)  # 初始为空

    def test_is_recording_initially_false(self):
        """测试初始录音状态为 False"""
        self.assertFalse(self.recorder.is_recording)

    def test_callback_initialization(self):
        """测试回调函数初始化"""
        self.assertIsNone(self.recorder.on_voice_detected)
        self.assertIsNone(self.recorder.on_silence_detected)
        self.assertIsNone(self.recorder.on_recording_complete)

    def test_start_recording_sets_is_recording_true(self):
        """测试开始录音设置 is_recording 为 True"""
        # Mock stream
        mock_stream = Mock()
        self.mock_pyaudio_instance.open.return_value = mock_stream

        self.recorder.start_continuous_recording()
        self.assertTrue(self.recorder.is_recording)

    def test_reset_recording(self):
        """测试重置录音"""
        self.recorder.frames = [b'data1', b'data2']
        self.recorder.reset_recording()

        self.assertEqual(len(self.recorder.frames), 0)
        self.assertEqual(len(self.recorder.silence_buffer), 0)

    def test_calculate_audio_energy(self):
        """测试音频能量计算"""
        # 创建测试音频数据
        audio_data = np.array([100, 200, 150, 300, 250], dtype=np.int16)
        energy = np.abs(audio_data).mean()
        self.assertAlmostEqual(energy, 200, delta=1)

    def test_silence_detection_low_energy(self):
        """测试低能量静音检测"""
        audio_data = np.array([10, 20, 15, 25, 20], dtype=np.int16)
        energy = np.abs(audio_data).mean()
        is_silent = energy < self.recorder.silence_threshold
        self.assertTrue(is_silent)

    def test_silence_detection_high_energy(self):
        """测试高能量非静音检测"""
        audio_data = np.array([1000, 2000, 1500, 3000, 2500], dtype=np.int16)
        energy = np.abs(audio_data).mean()
        is_silent = energy < self.recorder.silence_threshold
        self.assertFalse(is_silent)

    def test_save_audio_data_in_memory_mode(self):
        """测试内存模式保存音频数据"""
        from voice_assistant.core.config import Config
        with patch('voice_assistant.core.config.Config.AUDIO_TRANSFER_MODE', 'memory'):
            self.recorder.frames = [b'audio', b'data', b'test']

            audio_data_dict = self.recorder._save_audio_data()

            self.assertIsInstance(audio_data_dict, dict)
            self.assertIn('data', audio_data_dict)
            self.assertIn('sample_rate', audio_data_dict)
            self.assertIn('channels', audio_data_dict)
            self.assertIn('duration', audio_data_dict)

    def test_save_audio_data_in_file_mode(self):
        """测试文件模式保存音频数据"""
        from voice_assistant.core.config import Config
        with patch('voice_assistant.core.config.Config.AUDIO_TRANSFER_MODE', 'file'):
            with patch('voice_assistant.core.config.Config.TEMP_FILES', {'recording': 'test_temp.wav'}):
                self.recorder.frames = [b'audio', b'data']

                with patch.object(self.recorder, 'p') as mock_p:
                    mock_p.get_sample_size.return_value = 2

                    filename = self.recorder._save_audio_data()

                    self.assertIsInstance(filename, str)
                    self.assertTrue(filename.endswith('.wav'))

    def test_close_recorder(self):
        """测试关闭录音器"""
        mock_stream = Mock()
        self.recorder.stream = mock_stream

        self.recorder.close()

        mock_stream.stop_stream.assert_called_once()
        mock_stream.close.assert_called_once()
        self.mock_pyaudio_instance.terminate.assert_called_once()


class TestAudioRecorderIntegration(unittest.TestCase):
    """音频录制器集成测试"""

    @unittest.skip("需要真实音频设备")
    def test_real_audio_recording(self):
        """测试真实音频录制（需要音频设备）"""
        self.skipTest("需要真实音频设备，在 CI 环境中跳过")

    @unittest.skip("需要真实音频设备")
    def test_silence_detection_with_real_audio(self):
        """测试真实音频静音检测"""
        self.skipTest("需要真实音频设备，在 CI 环境中跳过")


if __name__ == '__main__':
    unittest.main()
