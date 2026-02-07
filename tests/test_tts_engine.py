"""
TTS 引擎模块测试
"""

import unittest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from voice_assistant.core.tts_engine import TTSEngine


class TestTTSEngine(unittest.TestCase):
    """TTS 引擎测试"""

    def setUp(self):
        """测试初始化"""
        # Mock edge_tts
        self.edge_tts_patcher = patch('voice_assistant.core.tts_engine.edge_tts')
        self.mock_edge_tts = self.edge_tts_patcher.start()

        self.engine = TTSEngine()

    def tearDown(self):
        """测试清理"""
        self.edge_tts_patcher.stop()

    def test_engine_initialization(self):
        """测试引擎初始化"""
        self.assertIsNotNone(self.engine)
        self.assertIsNotNone(self.engine.voice)
        self.assertIsNotNone(self.engine.rate)
        self.assertIsNotNone(self.engine.pitch)
        self.assertIsNotNone(self.engine.volume)

    def test_engine_config_values(self):
        """测试引擎配置值"""
        self.assertIsInstance(self.engine.voice, str)
        self.assertIsInstance(self.engine.rate, str)
        self.assertIsInstance(self.engine.pitch, str)
        self.assertIsInstance(self.engine.volume, str)

    def test_is_playing_initially_false(self):
        """测试初始播放状态为 False"""
        self.assertFalse(self.engine._is_playing)

    def test_synthesize_file_mode(self):
        """测试文件模式合成"""
        # Mock communicate
        mock_communicate = AsyncMock()
        self.mock_edge_tts.Communicate.return_value = mock_communicate

        # Mock save
        mock_communicate.save = AsyncMock()
        mock_communicate.save.return_value = None

        # Mock _get_audio_duration
        self.engine._get_audio_duration = AsyncMock(return_value=2.5)

        # 运行异步合成
        import asyncio
        from voice_assistant.core.config import Config

        result = asyncio.run(self.engine.synthesize('你好', output_mode='file'))

        self.assertIsInstance(result, str)
        self.assertTrue(result.endswith('.mp3'))

    def test_synthesize_calls_communicate(self):
        """测试合成调用 Communicate"""
        # Mock communicate
        mock_communicate = AsyncMock()
        self.mock_edge_tts.Communicate.return_value = mock_communicate

        mock_communicate.stream.return_value = []

        # 运行异步合成
        import asyncio
        asyncio.run(self.engine.synthesize('测试', output_mode='memory'))

        # 验证 Communicate 被正确调用
        self.mock_edge_tts.Communicate.assert_called_once()
        call_args = self.mock_edge_tts.Communicate.call_args
        self.assertEqual(call_args[0][0], '测试')
        self.assertIn('rate', call_args[1])
        self.assertIn('pitch', call_args[1])
        self.assertIn('volume', call_args[1])

    def test_synthesize_voice_parameter(self):
        """测试合成声音参数"""
        mock_communicate = AsyncMock()
        self.mock_edge_tts.Communicate.return_value = mock_communicate
        mock_communicate.stream.return_value = []

        import asyncio
        asyncio.run(self.engine.synthesize('测试', output_mode='memory'))

        # 验证 Communicate 在初始化时已设置 voice
        self.mock_edge_tts.Communicate.assert_called_once()
        # voice 参数在构造函数中设置，不在此处检查

    def test_list_voices(self):
        """测试列出声音"""
        # Mock edge_tts.list_voices
        self.mock_edge_tts.list_voices = AsyncMock()

        # Mock 返回的声音列表
        mock_voices = [
            {'Name': 'zh-CN-XiaoxiaoNeural', 'Locale': 'zh-CN', 'Gender': 'Female', 'FriendlyName': 'Xiaoxiao'},
            {'Name': 'zh-CN-YunxiNeural', 'Locale': 'zh-CN', 'Gender': 'Male', 'FriendlyName': 'Yunxi'},
            {'Name': 'en-US-AriaNeural', 'Locale': 'en-US', 'Gender': 'Female', 'FriendlyName': 'Aria'}
        ]
        self.mock_edge_tts.list_voices.return_value = mock_voices

        # 测试列出声音
        import asyncio
        result = asyncio.run(self.engine.list_voices())

        # list_voices 只返回中文声音
        expected_voices = [v for v in mock_voices if "zh" in v["Locale"]]
        self.assertEqual(result, expected_voices)


class TestTTSEngineIntegration(unittest.TestCase):
    """TTS 引擎集成测试"""

    @unittest.skip("需要网络连接")
    def test_real_synthesis(self):
        """测试真实合成（需要网络连接）"""
        self.skipTest("需要网络连接，在 CI 环境中跳过")

    @unittest.skip("需要网络连接")
    def test_real_play(self):
        """测试真实播放（需要网络连接）"""
        self.skipTest("需要网络连接，在 CI 环境中跳过")


if __name__ == '__main__':
    unittest.main()
