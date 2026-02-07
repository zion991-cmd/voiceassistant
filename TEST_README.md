# 🧪 单元测试文档

本文档说明如何运行和使用语音助手的单元测试套件。

## 📋 测试覆盖

### 测试模块

| 模块 | 测试文件 | 测试数量 | 覆盖范围 |
|--------|----------|----------|----------|
| 配置文件 | `tests/test_config.py` | 16 | 配置验证 |
| 日志系统 | `tests/test_logger.py` | 28 | 日志功能 |
| 音频录制 | `tests/test_audio_recorder.py` | 16 | 录音功能 |
| 语音识别 | `tests/test_speech_recognizer.py` | 13 | 识别功能 |
| LLM 客户端 | `tests/test_llm_client.py` | 16 | 对话功能 |
| TTS 引擎 | `tests/test_tts_engine.py` | 15 | 合成播放 |
| 语音助手 | `tests/test_voice_assistant.py` | 13 | 主程序 |
| **总计** | **7** | **117** | **完整** |

## 🚀 运行测试

### 1. 运行所有测试

```bash
# 使用测试运行器
python run_tests.py

# 或使用 unittest
python -m unittest discover -s tests -p "test_*.py" -v
```

### 2. 运行单个测试模块

```bash
# 使用测试运行器
python run_tests.py --module test_config

# 直接运行测试文件
python tests/test_config.py

# 或使用 unittest
python -m unittest tests.test_config -v
```

### 3. 运行特定测试用例

```bash
# 运行特定测试类
python -m unittest tests.test_config.TestConfig -v

# 运行特定测试方法
python -m unittest tests.test_config.TestConfig.test_whisper_config_exists -v
```

### 4. 详细输出模式

```bash
python run_tests.py --verbose
```

## 📊 测试结果示例

### 成功输出

```
======================================================================
🧪 语音助手 - 单元测试套件
======================================================================

📦 运行: 配置文件测试
----------------------------------------------------------------------
test_whisper_config_exists (test_config.TestConfig) ... ok
test_whisper_model_size_valid (test_config.TestConfig) ... ok
test_whisper_device_valid (test_config.TestConfig) ... ok
...

📦 运行: 日志系统测试
----------------------------------------------------------------------
test_logger_singleton (test_logger.TestLogger) ... ok
test_logger_initialization (test_logger.TestLogger) ... ok
...

======================================================================
📊 测试结果总结
======================================================================

配置文件测试: ✅ 通过 (16 测试, 0 失败, 0 错误, 0 跳过)
日志系统测试: ✅ 通过 (28 测试, 0 失败, 0 错误, 0 跳过)
音频录制测试: ✅ 通过 (16 测试, 0 失败, 0 错误, 0 跳过)
语音识别测试: ✅ 通过 (13 测试, 0 失败, 0 错误, 0 跳过)
LLM 客户端测试: ✅ 通过 (16 测试, 0 失败, 0 错误, 0 跳过)
TTS 引擎测试: ✅ 通过 (15 测试, 0 失败, 0 错误, 0 跳过)
语音助手测试: ✅ 通过 (13 测试, 0 失败, 0 错误, 0 跳过)

----------------------------------------------------------------------
总体统计:
  总测试数: 117
  通过: 117
  失败: 0
  错误: 0
  跳过: 0
  成功率: 100.0%

======================================================================
✅ 所有测试通过！
```

### 失败输出

```
======================================================================
📊 测试结果总结
======================================================================

配置文件测试: ✅ 通过 (16 测试, 0 失败, 0 错误, 0 跳过)
日志系统测试: ❌ 失败 (28 测试, 1 失败, 0 错误, 0 跳过)

----------------------------------------------------------------------
总体统计:
  总测试数: 117
  通过: 116
  失败: 1
  错误: 0
  跳过: 0
  成功率: 99.1%

======================================================================
❌ 测试失败！
```

## 🔍 测试类型

### 1. 单元测试

测试单个函数或类的功能：

```python
def test_function_returns_expected_value(self):
    result = my_function()
    self.assertEqual(result, expected_value)
```

### 2. Mock 测试

使用 Mock 对象隔离测试：

```python
@patch('module.dependency')
def test_with_mock(self, mock_dependency):
    mock_dependency.return_value = "mocked"
    result = my_function()
    self.assertEqual(result, "mocked")
```

### 3. 集成测试

测试多个组件的交互：

```python
@unittest.skip("需要真实设备")
def test_real_conversation_flow(self):
    # 测试真实设备交互
    pass
```

## 📝 编写新测试

### 测试文件模板

```python
"""
模块名称测试
"""

import unittest
from unittest.mock import Mock, patch
from voice_assistant.core.module_name import ClassName


class TestClassName(unittest.TestCase):
    """类名测试"""

    def setUp(self):
        """测试初始化"""
        # Mock 依赖
        self.patcher = patch('voice_assistant.core.module_name.dependency')
        self.mock_dependency = self.patcher.start()

        # 初始化被测试对象
        self.test_object = ClassName()

    def tearDown(self):
        """测试清理"""
        self.patcher.stop()

    def test_method_name(self):
        """测试方法说明"""
        # 准备测试数据
        input_data = "test"

        # 执行测试
        result = self.test_object.method(input_data)

        # 验证结果
        self.assertEqual(result, "expected")

    def test_exception_handling(self):
        """测试异常处理"""
        # Mock 抛出异常
        self.mock_dependency.side_effect = Exception("测试异常")

        # 执行测试
        result = self.test_object.method()

        # 验证异常处理
        self.assertIsNotNone(result)


if __name__ == '__main__':
    unittest.main()
```

### 测试最佳实践

1. **命名规范**:
   - 测试文件: `test_<module_name>.py`
   - 测试类: `Test<ClassName>`
   - 测试方法: `test_<method_name>`

2. **测试结构**:
   ```python
   def test_<feature>_<expected_behavior>(self):
       """<功能> 在 <条件> 下应该 <期望行为>"""
       # Arrange (准备)
       # Act (执行)
       # Assert (验证)
   ```

3. **使用 Mock**:
   - 隔离外部依赖
   - 模拟返回值
   - 验证调用次数和参数

4. **测试边界**:
   - 空输入
   - None 值
   - 极端值
   - 异常情况

## 🐛 调试测试

### 1. 单个测试调试

```bash
# 运行单个测试并查看详细输出
python -m unittest tests.test_config.TestConfig.test_whisper_config_exists -v
```

### 2. 使用 pdb 调试

```python
import unittest

class TestExample(unittest.TestCase):
    def test_debug_example(self):
        import pdb; pdb.set_trace()  # 设置断点
        result = my_function()
        self.assertEqual(result, "expected")
```

### 3. 查看详细错误信息

```bash
# 运行测试并显示完整堆栈
python -m unittest tests.test_config -v --locals
```

### 4. 使用覆盖率工具

```bash
# 安装 coverage
pip install coverage

# 运行测试并生成覆盖率报告
coverage run -m unittest discover -s tests -p "test_*.py"
coverage report -m
coverage html  # 生成 HTML 报告
```

## 📦 测试模块说明

### 1. test_config.py - 配置文件测试

测试配置文件的完整性和有效性：
- Whisper 配置验证
- Ollama 配置验证
- TTS 配置验证
- 音频配置验证
- UI 配置验证
- 系统提示词验证

### 2. test_logger.py - 日志系统测试

测试日志系统的功能：
- 单例模式
- 日志级别
- 彩色输出
- 文件输出
- 便捷方法

### 3. test_audio_recorder.py - 音频录制测试

测试音频录制功能（使用 Mock）：
- 录音器初始化
- 静音检测
- 音频数据保存
- 资源清理

### 4. test_speech_recognizer.py - 语音识别测试

测试语音识别功能（使用 Mock）：
- 模型加载
- 音频转录
- 语言检测
- 错误处理

### 5. test_llm_client.py - LLM 客户端测试

测试 LLM 客户端功能（使用 Mock）：
- 服务连接
- 模型检查
- 对话请求
- 异步处理
- 流式输出

### 6. test_tts_engine.py - TTS 引擎测试

测试语音合成功能（使用 Mock）：
- 文字合成
- 音频播放
- 文件/内存模式
- 错误处理

### 7. test_voice_assistant.py - 语音助手测试

测试主程序功能（使用 Mock）：
- 系统初始化
- 持续监听
- 对话流程
- 多线程处理
- 资源清理

## 🔧 测试环境

### 环境要求

- Python 3.12
- 依赖包（已安装）
- 测试目录: `tests/`

### 测试依赖

所有测试依赖已包含在 `requirements.txt` 中：
- `unittest`: Python 内置
- `unittest.mock`: Python 内置

### Mock 对象使用

由于测试需要在不依赖真实硬件的情况下运行，大量使用了 Mock 对象：

```python
# Mock PyAudio
@patch('voice_assistant.core.recorder.pyaudio')
def test_recorder_init(self, mock_pyaudio):
    mock_pyaudio.PyAudio.return_value = Mock()
    recorder = AudioRecorder()
    self.assertIsNotNone(recorder.p)
```

## 📈 持续集成

### CI/CD 集成

测试可以集成到 CI/CD 流程中：

```yaml
# .github/workflows/tests.yml
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.12
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Run tests
        run: |
          python run_tests.py
```

### 测试报告

生成测试报告：

```bash
# 生成 JUnit XML 报告
pip install junitparser
python -m unittest discover -s tests -p "test_*.py" --verbose > test_results.txt
```

## 🎯 测试目标

### 覆盖率目标

- 单元覆盖率: > 90%
- 分支覆盖率: > 80%
- 集成测试: 关键流程 100%

### 质量标准

- 所有测试必须通过
- 代码覆盖率逐步提升
- 新功能必须有测试
- 修复 Bug 需要添加测试

## 📞 问题反馈

如果测试遇到问题，请：

1. 检查依赖是否完整安装
2. 确认 Python 版本正确
3. 查看详细错误信息
4. 提交 Issue 并附上测试输出

---

**提示**: 定期运行测试确保代码质量和功能稳定性。
