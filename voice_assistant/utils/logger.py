"""
日志系统模块 - 统一的日志管理
"""

import logging
import os
from datetime import datetime
from typing import Optional
from colorama import Fore, Style, init

# 初始化 colorama
init(autoreset=True)


class ColoredFormatter(logging.Formatter):
    """带颜色的日志格式化器"""

    # 颜色映射
    COLORS = {
        'DEBUG': Fore.CYAN,
        'INFO': Fore.GREEN,
        'WARNING': Fore.YELLOW,
        'ERROR': Fore.RED,
        'CRITICAL': Fore.RED + Style.BRIGHT,
    }

    # Emoji 映射
    EMOJIS = {
        'DEBUG': '🔍',
        'INFO': '✅',
        'WARNING': '⚠️ ',
        'ERROR': '❌',
        'CRITICAL': '💀',
    }

    def format(self, record):
        # 添加颜色
        color = self.COLORS.get(record.levelname, '')
        emoji = self.EMOJIS.get(record.levelname, '')
        record.levelname = f"{color}{emoji} {record.levelname}{Style.RESET_ALL}"
        return super().format(record)


class Logger:
    """统一的日志管理器"""

    _instances: dict = {}
    _initialized: set = set()

    def __new__(cls, name: str = "VoiceAssistant"):
        """单例模式"""
        if name not in cls._instances:
            cls._instances[name] = super().__new__(cls)
        return cls._instances[name]

    def __init__(self, name: str = "VoiceAssistant"):
        """初始化日志系统"""
        if name in self._initialized:
            return

        self.name = name
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)

        # 避免重复添加处理器
        if self.logger.handlers:
            return

        # 创建日志目录
        self.log_dir = "logs"
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)

        # 控制台处理器
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        # 文件处理器
        today = datetime.now().strftime("%Y-%m-%d")
        file_handler = logging.FileHandler(
            os.path.join(self.log_dir, f"{name}_{today}.log"),
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)

        # 格式化器
        console_format = ColoredFormatter(
            '%(levelname)s - %(message)s'
        )
        file_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        console_handler.setFormatter(console_format)
        file_handler.setFormatter(file_format)

        # 添加处理器
        self.logger.addHandler(console_handler)
        self.logger.addHandler(file_handler)

        self._initialized.add(name)

        # 获取日志文件名
        today = datetime.now().strftime("%Y-%m-%d")
        log_filename = f"{name}_{today}.log"

        self.info(f"✅ {name} 日志系统初始化完成，日志文件: {os.path.join(self.log_dir, log_filename)}")

    # 基础日志方法
    def debug(self, message: str) -> None:
        """调试信息"""
        self.logger.debug(message)

    def info(self, message: str) -> None:
        """一般信息"""
        self.logger.info(message)

    def warning(self, message: str) -> None:
        """警告信息"""
        self.logger.warning(message)

    def error(self, message: str) -> None:
        """错误信息"""
        self.logger.error(message)

    def critical(self, message: str) -> None:
        """严重错误"""
        self.logger.critical(message)

    def exception(self, message: str) -> None:
        """异常信息（包含堆栈）"""
        self.logger.exception(message)

    # 便捷方法 - 系统相关
    def system_start(self, module_name: str) -> None:
        """系统启动"""
        self.info(f"{'=' * 60}")
        self.info(f"🎙️  {module_name} 启动中...")
        self.info(f"{'=' * 60}")

    def system_ready(self) -> None:
        """系统就绪"""
        self.info(f"✅ 系统初始化完成")

    def system_stop(self) -> None:
        """系统停止"""
        self.info(f"{'=' * 60}")
        self.info(f"👋 系统停止中...")
        self.info(f"{'=' * 60}")

    # 便捷方法 - 音频相关
    def voice_detected(self) -> None:
        """检测到语音"""
        self.info("🎯 检测到语音")

    def silence_detected(self, duration: float) -> None:
        """检测到静音"""
        self.info(f"🔇 检测到静音，持续 {duration:.2f} 秒")

    def recording_start(self) -> None:
        """开始录音"""
        self.info("🎤 开始录音")

    def recording_stop(self, duration: float) -> None:
        """停止录音"""
        self.info(f"🛑 录音停止 (时长: {duration:.2f} 秒)")

    # 便捷方法 - 识别相关
    def transcribing(self) -> None:
        """开始转录"""
        self.info("🔄 正在转录语音...")

    def transcribed(self, text: str, language: str, probability: float) -> None:
        """转录完成"""
        self.info(f"📝 识别语言: {language} ({probability:.2%})")
        self.debug(f"识别结果: {text}")
        self.info(f"📝 用户: {text}")

    # 便捷方法 - LLM 相关
    def llm_thinking(self) -> None:
        """LLM 思考中"""
        self.info("🤖 AI 正在思考...")

    def llm_response(self, response: str) -> None:
        """LLM 回复"""
        self.debug(f"AI 回复原文: {response}")
        self.info(f"🤖 助手: {response}")

    # 便捷方法 - TTS 相关
    def tts_synthesizing(self) -> None:
        """TTS 合成中"""
        self.info("🔊 正在合成语音...")

    def tts_complete(self, duration: float, mode: str) -> None:
        """TTS 完成"""
        self.info(f"✅ 语音合成完成 (时长: {duration:.2f} 秒, 模式: {mode})")

    # 便捷方法 - 状态相关
    def status_listening(self) -> None:
        """监听中"""
        self.info("👂 监听中...")

    def status_processing(self) -> None:
        """处理中"""
        self.info("⚙️  处理中...")

    def status_continue(self) -> None:
        """继续监听"""
        self.info("👂 继续监听...")

    # 便捷方法 - 模型相关
    def model_loaded(self, model_name: str, device: str) -> None:
        """模型加载完成"""
        self.info(f"✅ 模型 '{model_name}' 加载成功 (设备: {device})")

    def model_loading(self, model_name: str) -> None:
        """模型加载中"""
        self.info(f"📥 正在加载模型 '{model_name}'...")

    # 便捷方法 - 连接相关
    def connection_success(self, service: str) -> None:
        """连接成功"""
        self.info(f"✅ {service} 服务连接成功")

    def connection_failed(self, service: str, error: str) -> None:
        """连接失败"""
        self.error(f"❌ {service} 连接失败: {error}")

    # 便捷方法 - 文件相关
    def file_deleted(self, filename: str) -> None:
        """文件删除"""
        self.warning(f"🗑️  已删除临时文件: {filename}")

    # 便捷方法 - 错误相关
    def error_occurred(self, error_type: str, error_msg: str) -> None:
        """发生错误"""
        self.error(f"{error_type}: {error_msg}")


# 全局日志实例
logger = Logger()


def get_logger(name: str = "VoiceAssistant") -> Logger:
    """获取日志实例"""
    return Logger(name)
