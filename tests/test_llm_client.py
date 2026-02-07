"""
LLM 客户端模块测试
"""

import unittest
import requests
from unittest.mock import Mock, patch, MagicMock
from voice_assistant.core.llm_client import OllamaClient
import json


class TestOllamaClient(unittest.TestCase):
    """Ollama 客户端测试"""

    def setUp(self):
        """测试初始化"""
        # Mock requests
        self.requests_patcher = patch('voice_assistant.core.llm_client.requests')
        self.mock_requests = self.requests_patcher.start()

        # 创建 requests.exceptions 的 mock
        self.mock_requests.exceptions = Mock()
        self.mock_requests.exceptions.ConnectionError = requests.exceptions.ConnectionError
        self.mock_requests.exceptions.Timeout = requests.exceptions.Timeout

        self.mock_response = Mock()
        self.mock_response.status_code = 200  # 设置默认成功状态码
        self.mock_response.json.return_value = {"models": []}  # 默认空模型列表
        self.mock_requests.get.return_value = self.mock_response
        self.mock_requests.post.return_value = self.mock_response

        # 初始化客户端
        self.client = OllamaClient()

    def tearDown(self):
        """测试清理"""
        self.requests_patcher.stop()

    def test_client_initialization(self):
        """测试客户端初始化"""
        self.assertIsNotNone(self.client)
        self.assertIsNotNone(self.client.base_url)
        self.assertIsNotNone(self.client.model)
        self.assertIsNotNone(self.client.options)

    def test_client_config_values(self):
        """测试客户端配置值"""
        self.assertEqual(self.client.base_url, 'http://localhost:11434')
        self.assertIn('temperature', self.client.options)
        self.assertIn('top_p', self.client.options)
        self.assertIn('num_predict', self.client.options)

    def test_connection_check_with_success(self):
        """测试成功连接检查"""
        # Mock 成功响应
        self.mock_response.status_code = 200
        self.mock_response.json.return_value = {
            'models': [
                {'name': 'qwen2.5:7b'},
                {'name': 'llama3:8b'}
            ]
        }

        # 重新初始化客户端（会调用连接检查）
        client = OllamaClient()

        # get 被调用了两次 (setUp一次，这里一次)
        self.assertEqual(self.mock_requests.get.call_count, 2)
        # 检查最后一次调用参数
        self.mock_requests.get.assert_called_with(
            'http://localhost:11434/api/tags',
            timeout=5
        )

    def test_connection_check_with_failure(self):
        """测试失败连接检查"""
        # Mock 失败响应
        self.mock_response.status_code = 500

        # 重新初始化客户端
        client = OllamaClient()

        # 不应该抛出异常，只是记录错误
        self.assertIsNotNone(client)

    def test_connection_check_with_connection_error(self):
        """测试连接错误处理"""
        # Mock 连接错误
        self.mock_requests.get.side_effect = requests.exceptions.ConnectionError("连接失败")

        # 重新初始化客户端
        client = OllamaClient()

        # 不应该抛出异常
        self.assertIsNotNone(client)

    def test_chat_with_success(self):
        """测试成功对话"""
        # Mock 成功响应
        self.mock_response.status_code = 200
        self.mock_response.json.return_value = {
            'message': {
                'content': '你好！有什么我可以帮助你的吗？'
            }
        }

        # 测试对话
        result = self.client.chat('你好')

        self.assertIsInstance(result, str)
        self.assertEqual(result, '你好！有什么我可以帮助你的吗？')

        # 验证请求
        self.mock_requests.post.assert_called_once()
        call_args = self.mock_requests.post.call_args
        self.assertEqual(call_args[0][0], 'http://localhost:11434/api/chat')

        # 验证请求数据
        request_data = call_args[1]['json']
        self.assertEqual(request_data['model'], self.client.model)
        self.assertEqual(len(request_data['messages']), 2)  # system + user
        self.assertEqual(request_data['messages'][1]['content'], '你好')

    def test_chat_with_timeout(self):
        """测试超时处理"""
        # Mock 超时
        self.mock_response.status_code = 200
        self.mock_requests.post.side_effect = requests.exceptions.Timeout("超时")

        result = self.client.chat('你好')

        # 应该返回错误消息而不是异常
        self.assertIsInstance(result, str)
        self.assertIn("超时", result)

    def test_chat_with_exception(self):
        """测试异常处理"""
        # Mock 异常
        self.mock_response.status_code = 200
        self.mock_requests.post.side_effect = Exception("网络错误")

        result = self.client.chat('你好')

        # 应该返回错误消息
        self.assertIsInstance(result, str)
        self.assertIn("发生了错误", result)

    def test_chat_with_http_error(self):
        """测试 HTTP 错误处理"""
        # Mock HTTP 错误
        self.mock_response.status_code = 500

        result = self.client.chat('你好')

        # 应该返回错误消息
        self.assertIsInstance(result, str)
        self.assertIn("暂时无法回答", result)

    def test_chat_async(self):
        """测试异步对话"""
        # Mock 成功响应
        self.mock_response.status_code = 200
        self.mock_response.json.return_value = {
            'message': {
                'content': '异步回复'
            }
        }

        # 测试异步对话
        callback = Mock()
        thread = self.client.chat_async('测试', callback)

        # 验证线程已启动
        self.assertIsNotNone(thread)
        self.assertTrue(thread.is_alive())

        # 等待线程完成
        import time
        thread.join(timeout=5)

        # 验证回调被调用
        callback.assert_called_once()
        callback.assert_called_with('异步回复')

    def test_stream_chat(self):
        """测试流式对话"""
        # Mock 流式响应
        self.mock_response.status_code = 200
        self.mock_response.iter_lines.return_value = [
            '{"message": {"content": "你"}}'.encode('utf-8'),
            '{"message": {"content": "好"}}'.encode('utf-8'),
            '{"message": {"content": "！"}}'.encode('utf-8')
        ]

        # 测试流式对话
        chunks = list(self.client.stream_chat('你好'))

        self.assertEqual(len(chunks), 3)

    def test_chat_payload_structure(self):
        """测试对话负载结构"""
        # Mock 响应
        self.mock_response.status_code = 200
        self.mock_response.json.return_value = {
            'message': {
                'content': '回复'
            }
        }

        # 执行对话
        self.client.chat('测试')

        # 验证负载结构
        call_args = self.mock_requests.post.call_args
        payload = call_args[1]['json']

        self.assertIn('model', payload)
        self.assertIn('messages', payload)
        self.assertIn('options', payload)
        self.assertIn('stream', payload)

        # 验证消息格式
        messages = payload['messages']
        self.assertEqual(len(messages), 2)
        self.assertEqual(messages[0]['role'], 'system')
        self.assertEqual(messages[1]['role'], 'user')
        self.assertEqual(messages[1]['content'], '测试')

    def test_options_in_request(self):
        """测试请求中的选项"""
        # Mock 响应
        self.mock_response.status_code = 200
        self.mock_response.json.return_value = {
            'message': {
                'content': '回复'
            }
        }

        # 执行对话
        self.client.chat('测试')

        # 验证选项
        call_args = self.mock_requests.post.call_args
        payload = call_args[1]['json']
        options = payload['options']

        self.assertIn('temperature', options)
        self.assertIn('top_p', options)
        self.assertIn('num_predict', options)

    def test_timeout_value(self):
        """测试超时值"""
        # Mock 响应
        self.mock_response.status_code = 200
        self.mock_response.json.return_value = {
            'message': {
                'content': '回复'
            }
        }

        # 执行对话
        self.client.chat('测试')

        # 验证超时
        call_args = self.mock_requests.post.call_args
        timeout = call_args[1]['timeout']
        self.assertEqual(timeout, 120)


class TestOllamaClientIntegration(unittest.TestCase):
    """Ollama 客户端集成测试"""

    @unittest.skip("需要 Ollama 服务")
    def test_real_connection(self):
        """测试真实连接（需要 Ollama 服务）"""
        self.skipTest("需要 Ollama 服务，在 CI 环境中跳过")

    @unittest.skip("需要 Ollama 服务")
    def test_real_chat(self):
        """测试真实对话（需要 Ollama 服务）"""
        self.skipTest("需要 Ollama 服务，在 CI 环境中跳过")


if __name__ == '__main__':
    unittest.main()
