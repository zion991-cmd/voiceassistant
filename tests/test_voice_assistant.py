"""
语音助手主程序测试
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
from voice_assistant.core.assistant import VoiceAssistant


class TestVoiceAssistant(unittest.TestCase):
    """语音助手测试"""

    def setUp(self):
        """测试初始化"""
        # Mock 所有依赖模块 - 使用 assistant 模块的导入路径
        self.recorder_patcher = patch('voice_assistant.core.assistant.AudioRecorder')
        self.recognizer_patcher = patch('voice_assistant.core.assistant.SpeechRecognizer')
        self.llm_patcher = patch('voice_assistant.core.assistant.OllamaClient')
        self.tts_patcher = patch('voice_assistant.core.assistant.TTSEngine')

        self.mock_recorder = self.recorder_patcher.start()
        self.mock_recognizer = self.recognizer_patcher.start()
        self.mock_llm = self.llm_patcher.start()
        self.mock_tts = self.tts_patcher.start()

        # 创建 Mock 实例
        self.recorder_instance = Mock()
        self.recognizer_instance = Mock()
        self.llm_instance = Mock()
        self.tts_instance = Mock()

        self.mock_recorder.return_value = self.recorder_instance
        self.mock_recognizer.return_value = self.recognizer_instance
        self.mock_llm.return_value = self.llm_instance
        self.mock_tts.return_value = self.tts_instance

        # 初始化助手
        self.assistant = VoiceAssistant()

    def tearDown(self):
        """测试清理"""
        self.recorder_patcher.stop()
        self.recognizer_patcher.stop()
        self.llm_patcher.stop()
        self.tts_patcher.stop()

    def test_assistant_initialization(self):
        """测试助手初始化"""
        self.assertIsNotNone(self.assistant)
        self.assertIsNotNone(self.assistant.recorder)
        self.assertIsNotNone(self.assistant.recognizer)
        self.assertIsNotNone(self.assistant.llm)
        self.assertIsNotNone(self.assistant.tts)

    def test_assistant_initial_states(self):
        """测试助手初始状态"""
        self.assertTrue(self.assistant.is_running)
        self.assertFalse(self.assistant.is_recording)
        self.assertFalse(self.assistant.is_processing)
        self.assertIsNone(self.assistant.recording_thread)
        self.assertIsNone(self.assistant.processing_thread)

    def test_stop_sets_is_running_false(self):
        """测试 stop 设置 is_running 为 False"""
        self.assistant.stop()
        self.assertFalse(self.assistant.is_running)

    def test_stop_calls_recorder_stop(self):
        """测试 stop 调用录音器停止"""
        self.assistant.stop()
        self.recorder_instance.stop_recording.assert_called_once()

    def test_cleanup_calls_stop(self):
        """测试 cleanup 调用 stop"""
        with patch.object(self.assistant, 'stop') as mock_stop:
            self.assistant.cleanup()
            mock_stop.assert_called_once()

    def test_cleanup_calls_recorder_close(self):
        """测试 cleanup 调用录音器关闭"""
        self.assistant.cleanup()
        self.recorder_instance.close.assert_called_once()

    def test_process_round_starts_recording(self):
        """测试 process_round 启动录音"""
        self.recorder_instance.start_continuous_recording = Mock()
        self.recorder_instance.process_audio_stream = Mock(return_value={'data': b'audio'})

        self.assistant.process_round()

        self.recorder_instance.start_continuous_recording.assert_called_once()

    def test_process_round_with_no_audio(self):
        """测试 process_round 处理无音频"""
        self.recorder_instance.process_audio_stream = Mock(return_value=None)
        self.recorder_instance.reset_recording = Mock()

        self.assistant.process_round()

        self.recorder_instance.reset_recording.assert_called_once()

    def test_process_round_starts_processing_thread(self):
        """测试 process_round 启动处理线程"""
        self.recorder_instance.process_audio_stream = Mock(return_value={'data': b'audio'})
        self.recorder_instance.reset_recording = Mock()

        self.assistant.process_round()

        self.assertIsNotNone(self.assistant.processing_thread)
        self.assertTrue(self.assistant.is_processing)

    def test_process_round_calls_reset_recording(self):
        """测试 process_round 调用重置录音"""
        self.recorder_instance.process_audio_stream = Mock(return_value={'data': b'audio'})
        self.recorder_instance.reset_recording = Mock()

        self.assistant.process_round()

        self.recorder_instance.reset_recording.assert_called_once()

    def test_on_voice_detected_sets_is_recording(self):
        """测试 on_voice_detected 设置 is_recording"""
        self.assistant._on_voice_detected()
        self.assertTrue(self.assistant.is_recording)

    def test_cleanup_temp_files_memory_mode(self):
        """测试内存模式清理临时文件"""
        from voice_assistant.core.config import Config
        with patch('voice_assistant.core.config.Config.AUDIO_TRANSFER_MODE', 'memory'):
            self.assistant._cleanup_temp_files()
            # 内存模式不应该删除文件

    def test_cleanup_temp_files_file_mode(self):
        """测试文件模式清理临时文件"""
        from voice_assistant.core.config import Config
        import os
        with patch('voice_assistant.core.config.Config.AUDIO_TRANSFER_MODE', 'file'):
            with patch('voice_assistant.core.config.Config.TEMP_FILES', {
                'recording': 'test_rec.wav',
                'response': 'test_resp.mp3'
            }):
                # 创建测试文件
                with open('test_rec.wav', 'wb') as f:
                    f.write(b'audio')
                with open('test_resp.mp3', 'wb') as f:
                    f.write(b'audio')

                # 清理临时文件
                self.assistant._cleanup_temp_files()

                # 文件应该被删除
                self.assertFalse(os.path.exists('test_rec.wav'))
                self.assertFalse(os.path.exists('test_resp.mp3'))

                # 清理测试
                if os.path.exists('test_rec.wav'):
                    os.remove('test_rec.wav')
                if os.path.exists('test_resp.mp3'):
                    os.remove('test_resp.mp3')


class TestVoiceAssistantIntegration(unittest.TestCase):
    """语音助手集成测试"""

    @unittest.skip("需要真实设备")
    def test_real_conversation_flow(self):
        """测试真实对话流程（需要真实设备）"""
        self.skipTest("需要真实设备，在 CI 环境中跳过")

    @unittest.skip("需要真实设备")
    def test_full_workflow(self):
        """测试完整工作流（需要真实设备）"""
        self.skipTest("需要真实设备，在 CI 环境中跳过")


if __name__ == '__main__':
    unittest.main()
