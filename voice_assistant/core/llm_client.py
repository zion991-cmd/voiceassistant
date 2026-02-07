"""
大语言模型客户端 - 使用 Ollama 本地模型
"""

import requests
import json
from voice_assistant.core.config import Config
from voice_assistant.utils.logger import get_logger

logger = get_logger("OllamaClient")


class OllamaClient:
    def __init__(self):
        ollama_config = Config.OLLAMA_CONFIG
        cleanup_config = Config.CLEANUP_CONFIG

        self.base_url = ollama_config["host"]
        self.model = ollama_config["model"]
        self.options = ollama_config["options"]
        
        # 整理配置
        self.cleanup_model = cleanup_config["model"]
        self.cleanup_options = cleanup_config["options"]
        self.cleanup_use_history = cleanup_config.get("use_history", True)
        self.cleanup_system_prompt = Config.CLEANUP_PROMPT
        
        self._check_connection()

    def _check_connection(self):
        """检查 Ollama 服务是否可用"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                logger.connection_success("Ollama")
                # 检查模型是否存在
                models = response.json().get("models", [])
                model_names = [m["name"].split(":")[0] for m in models]

                if self.model.split(":")[0] not in model_names:
                    logger.warning(f"模型 '{self.model}' 未在本地找到")
                    logger.info(f"请运行: ollama pull {self.model.split(':')[0]}")
                else:
                    logger.model_loaded(self.model, "本地")
            else:
                logger.connection_failed("Ollama", f"HTTP {response.status_code}")
        except requests.exceptions.ConnectionError:
            logger.connection_failed("Ollama", "服务未启动")
            logger.info("运行命令启动: ollama serve")

    def chat(self, message, context_history=None):
        """与模型对话（同步）
        Args:
            message: 当前用户消息
            context_history: 对话历史列表，格式为 [(用户文本, 助手回复), ...]
        """
        try:
            logger.llm_thinking()

            # 构建消息数组
            messages = [{"role": "system", "content": Config.SYSTEM_PROMPT}]

            # 添加历史对话
            if context_history:
                logger.debug(f"使用历史记录: {len(context_history)} 轮对话")
                for user_msg, assistant_msg in context_history:
                    messages.append({"role": "user", "content": user_msg})
                    messages.append({"role": "assistant", "content": assistant_msg})
            else:
                logger.debug("未使用历史记录（context_history 为空或 None）")

            # 添加当前用户消息
            messages.append({"role": "user", "content": message})

            # 调试：打印完整的消息数组
            logger.debug(f"发送给 LLM 的消息数量: {len(messages)}")

            # 构建请求数据
            payload = {
                "model": self.model,
                "messages": messages,
                "options": self.options,
                "stream": False
            }

            # 发送请求
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=120
            )

            if response.status_code == 200:
                result = response.json()
                reply = result.get("message", {}).get("content", "")
                logger.llm_response(reply)
                return reply
            else:
                logger.error_occurred("LLMRequest", f"HTTP {response.status_code}")
                return "抱歉，我暂时无法回答这个问题。"

        except requests.exceptions.Timeout:
            logger.error_occurred("LLMTimeout", "请求超时")
            return "抱歉，请求超时了，请重试。"
        except Exception as e:
            logger.error_occurred("LLMError", str(e))
            return "抱歉，发生了错误。"

    def cleanup_text(self, text, context_history=None):
        """整理语音识别文本，修正可能的错误
        Args:
            text: 当前语音识别文本
            context_history: 对话历史列表，格式为 [(用户文本, 助手回复), ...]
        """
        try:
            logger.info(f"整理语音识别文本: {text[:50]}...")

            # 如果配置禁用历史记录，则不使用上下文
            if not self.cleanup_use_history:
                logger.debug("文本整理已禁用历史记录")
                context_history = None

            # 构建上下文字符串
            context_str = ""
            if context_history:
                logger.debug(f"文本整理使用历史记录: {len(context_history)} 轮")
                for user_msg, assistant_msg in context_history:
                    context_str += f"用户: \"{user_msg}\"\n"
                    context_str += f"助手: \"{assistant_msg}\"\n"

            # 准备完整的用户消息
            if context_str:
                user_message = f"{context_str}输入: \"{text}\""
            else:
                user_message = f"输入: \"{text}\""

            # 构建请求数据
            payload = {
                "model": self.cleanup_model,
                "messages": [
                    {"role": "system", "content": self.cleanup_system_prompt},
                    {"role": "user", "content": user_message}
                ],
                "options": self.cleanup_options,
                "stream": False
            }

            # 发送请求
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                cleaned = result.get("message", {}).get("content", "").strip()
                if cleaned:
                    logger.info(f"整理结果: {cleaned}")
                    return cleaned
                else:
                    logger.warning("整理返回空结果，使用原文本")
                    return text
            else:
                logger.error_occurred("CleanupRequest", f"HTTP {response.status_code}")
                return text

        except requests.exceptions.Timeout:
            logger.error_occurred("CleanupTimeout", "请求超时")
            return text
        except Exception as e:
            logger.error_occurred("CleanupError", str(e))
            return text

    def chat_async(self, message, context_history=None, callback=None):
        """
        异步对话（在单独线程中执行）
        Args:
            message: 当前用户消息
            context_history: 对话历史列表，格式为 [(用户文本, 助手回复), ...]
            callback: 回调函数，接收生成的回复
        """
        import threading

        def worker():
            reply = self.chat(message, context_history)
            if callback:
                callback(reply)
            return reply

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        return thread

    def stream_chat(self, message, context_history=None):
        """流式对话（生成器）
        Args:
            message: 当前用户消息
            context_history: 对话历史列表，格式为 [(用户文本, 助手回复), ...]
        """
        try:
            # 构建消息数组
            messages = [{"role": "system", "content": Config.SYSTEM_PROMPT}]
            
            # 添加历史对话
            if context_history:
                for user_msg, assistant_msg in context_history:
                    messages.append({"role": "user", "content": user_msg})
                    messages.append({"role": "assistant", "content": assistant_msg})
            
            # 添加当前用户消息
            messages.append({"role": "user", "content": message})

            payload = {
                "model": self.model,
                "messages": messages,
                "options": self.options,
                "stream": True
            }

            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                stream=True,
                timeout=120
            )

            if response.status_code == 200:
                for line in response.iter_lines():
                    if line:
                        data = json.loads(line)
                        content = data.get("message", {}).get("content", "")
                        if content:
                            yield content
                            print(content, end="", flush=True)
                print()  # 换行
            else:
                print(f"❌ 请求失败: {response.status_code}")

        except Exception as e:
            print(f"❌ 发生错误: {e}")


# 兼容性导出
OllamaClient.__name__ = "OllamaClient"
