"""
日志系统测试
"""

import unittest
import os
import shutil
from voice_assistant.utils.logger import Logger, get_logger


class TestLogger(unittest.TestCase):
    """日志系统测试"""

    @classmethod
    def setUpClass(cls):
        """测试类初始化"""
        cls.log_dir = "test_logs"
        cls.original_log_dir = None

    def setUp(self):
        """每个测试前的初始化"""
        # 备份原始日志目录
        from voice_assistant.utils.logger import get_logger
        logger_instance = get_logger()
        TestLogger.original_log_dir = logger_instance.log_dir

        # 使用测试日志目录
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)

    def tearDown(self):
        """每个测试后的清理"""
        # 恢复原始日志目录
        if TestLogger.original_log_dir:
            from voice_assistant.utils.logger import get_logger
            logger_instance = get_logger()
            logger_instance.log_dir = TestLogger.original_log_dir

        # 清理测试日志
        if os.path.exists(self.log_dir):
            shutil.rmtree(self.log_dir)

    def test_logger_singleton(self):
        """测试日志单例模式"""
        logger1 = get_logger("TestSingleton")
        logger2 = get_logger("TestSingleton")
        self.assertIs(logger1, logger2)

    def test_logger_initialization(self):
        """测试日志初始化"""
        logger = Logger("TestLogger")
        self.assertIsNotNone(logger.logger)
        self.assertIsInstance(logger.name, str)

    def test_debug_log(self):
        """测试 DEBUG 日志"""
        logger = Logger("TestLogger")
        logger.debug("This is a debug message")
        # 不应抛出异常
        self.assertTrue(True)

    def test_info_log(self):
        """测试 INFO 日志"""
        logger = Logger("TestLogger")
        logger.info("This is an info message")
        self.assertTrue(True)

    def test_warning_log(self):
        """测试 WARNING 日志"""
        logger = Logger("TestLogger")
        logger.warning("This is a warning message")
        self.assertTrue(True)

    def test_error_log(self):
        """测试 ERROR 日志"""
        logger = Logger("TestLogger")
        logger.error("This is an error message")
        self.assertTrue(True)

    def test_critical_log(self):
        """测试 CRITICAL 日志"""
        logger = Logger("TestLogger")
        logger.critical("This is a critical message")
        self.assertTrue(True)

    def test_system_start_method(self):
        """测试 system_start 方法"""
        logger = Logger("TestLogger")
        logger.system_start("TestModule")
        self.assertTrue(True)

    def test_system_ready_method(self):
        """测试 system_ready 方法"""
        logger = Logger("TestLogger")
        logger.system_ready()
        self.assertTrue(True)

    def test_system_stop_method(self):
        """测试 system_stop 方法"""
        logger = Logger("TestLogger")
        logger.system_stop()
        self.assertTrue(True)

    def test_voice_detected_method(self):
        """测试 voice_detected 方法"""
        logger = Logger("TestLogger")
        logger.voice_detected()
        self.assertTrue(True)

    def test_silence_detected_method(self):
        """测试 silence_detected 方法"""
        logger = Logger("TestLogger")
        logger.silence_detected(2.5)
        self.assertTrue(True)

    def test_recording_start_method(self):
        """测试 recording_start 方法"""
        logger = Logger("TestLogger")
        logger.recording_start()
        self.assertTrue(True)

    def test_recording_stop_method(self):
        """测试 recording_stop 方法"""
        logger = Logger("TestLogger")
        logger.recording_stop(3.5)
        self.assertTrue(True)

    def test_transcribing_method(self):
        """测试 transcribing 方法"""
        logger = Logger("TestLogger")
        logger.transcribing()
        self.assertTrue(True)

    def test_transcribed_method(self):
        """测试 transcribed 方法"""
        logger = Logger("TestLogger")
        logger.transcribed("你好", "zh", 0.98)
        self.assertTrue(True)

    def test_llm_thinking_method(self):
        """测试 llm_thinking 方法"""
        logger = Logger("TestLogger")
        logger.llm_thinking()
        self.assertTrue(True)

    def test_llm_response_method(self):
        """测试 llm_response 方法"""
        logger = Logger("TestLogger")
        logger.llm_response("你好！有什么我可以帮助你的吗？")
        self.assertTrue(True)

    def test_tts_synthesizing_method(self):
        """测试 tts_synthesizing 方法"""
        logger = Logger("TestLogger")
        logger.tts_synthesizing()
        self.assertTrue(True)

    def test_tts_complete_method(self):
        """测试 tts_complete 方法"""
        logger = Logger("TestLogger")
        logger.tts_complete(2.5, "内存模式")
        self.assertTrue(True)

    def test_model_loaded_method(self):
        """测试 model_loaded 方法"""
        logger = Logger("TestLogger")
        logger.model_loaded("base", "cpu")
        self.assertTrue(True)

    def test_model_loading_method(self):
        """测试 model_loading 方法"""
        logger = Logger("TestLogger")
        logger.model_loading("base")
        self.assertTrue(True)

    def test_connection_success_method(self):
        """测试 connection_success 方法"""
        logger = Logger("TestLogger")
        logger.connection_success("Ollama")
        self.assertTrue(True)

    def test_connection_failed_method(self):
        """测试 connection_failed 方法"""
        logger = Logger("TestLogger")
        logger.connection_failed("Ollama", "服务未启动")
        self.assertTrue(True)

    def test_file_deleted_method(self):
        """测试 file_deleted 方法"""
        logger = Logger("TestLogger")
        logger.file_deleted("temp.wav")
        self.assertTrue(True)

    def test_error_occurred_method(self):
        """测试 error_occurred 方法"""
        logger = Logger("TestLogger")
        logger.error_occurred("TestError", "测试错误信息")
        self.assertTrue(True)


if __name__ == '__main__':
    unittest.main()
