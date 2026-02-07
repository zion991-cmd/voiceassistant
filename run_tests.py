"""
测试运行器 - 运行所有单元测试
"""

import unittest
import sys
import os
from colorama import Fore, Style, init

# 初始化 colorama
init(autoreset=True)

# 添加 tests 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'tests'))


def run_tests():
    """运行所有测试"""
    print("\n" + "=" * 70)
    print(Fore.CYAN + "🧪 语音助手 - 单元测试套件" + Style.RESET_ALL)
    print("=" * 70 + "\n")

    # 测试套件
    test_suites = [
        ("配置文件测试", "test_config"),
        ("日志系统测试", "test_logger"),
        ("音频录制测试", "test_audio_recorder"),
        ("语音识别测试", "test_speech_recognizer"),
        ("LLM 客户端测试", "test_llm_client"),
        ("TTS 引擎测试", "test_tts_engine"),
        ("语音助手测试", "test_voice_assistant"),
    ]

    total_tests = 0
    total_failures = 0
    total_errors = 0
    total_skipped = 0

    suite_results = []

    # 运行每个测试套件
    for suite_name, test_module in test_suites:
        print(Fore.YELLOW + f"\n📦 运行: {suite_name}" + Style.RESET_ALL)
        print("-" * 70)

        try:
            # 导入测试模块
            module = __import__(test_module)

            # 运行测试
            loader = unittest.TestLoader()
            suite = loader.loadTestsFromModule(module)
            runner = unittest.TextTestRunner(verbosity=2)
            result = runner.run(suite)

            # 记录结果
            total_tests += result.testsRun
            total_failures += len(result.failures)
            total_errors += len(result.errors)
            total_skipped += len(result.skipped)

            suite_results.append({
                'name': suite_name,
                'tests': result.testsRun,
                'failures': len(result.failures),
                'errors': len(result.errors),
                'skipped': len(result.skipped)
            })

        except ImportError as e:
            print(Fore.RED + f"❌ 无法导入模块 {test_module}: {e}" + Style.RESET_ALL)
        except Exception as e:
            print(Fore.RED + f"❌ 运行测试 {test_module} 时出错: {e}" + Style.RESET_ALL)

    # 打印总结
    print("\n" + "=" * 70)
    print(Fore.CYAN + "📊 测试结果总结" + Style.RESET_ALL)
    print("=" * 70 + "\n")

    # 详细结果
    for result in suite_results:
        status = Fore.GREEN + "✅ 通过" + Style.RESET_ALL
        if result['failures'] > 0 or result['errors'] > 0:
            status = Fore.RED + "❌ 失败" + Style.RESET_ALL
        elif result['skipped'] > 0:
            status = Fore.YELLOW + "⚠️  跳过" + Style.RESET_ALL

        print(f"{result['name']}: {status} "
              f"({result['tests']} 测试, "
              f"{result['failures']} 失败, "
              f"{result['errors']} 错误, "
              f"{result['skipped']} 跳过)")

    # 总体统计
    print("\n" + "-" * 70)
    print(Fore.CYAN + "总体统计:" + Style.RESET_ALL)
    print(f"  总测试数: {total_tests}")
    print(f"  通过: {Fore.GREEN}{total_tests - total_failures - total_errors}{Style.RESET_ALL}")
    print(f"  失败: {Fore.RED}{total_failures}{Style.RESET_ALL}")
    print(f"  错误: {Fore.RED}{total_errors}{Style.RESET_ALL}")
    print(f"  跳过: {Fore.YELLOW}{total_skipped}{Style.RESET_ALL}")

    # 成功率
    success_rate = (total_tests - total_failures - total_errors) / total_tests * 100 if total_tests > 0 else 0
    print(f"  成功率: {Fore.CYAN}{success_rate:.1f}%{Style.RESET_ALL}")

    # 返回退出码
    print("\n" + "=" * 70)
    if total_failures + total_errors > 0:
        print(Fore.RED + "❌ 测试失败！" + Style.RESET_ALL)
        return 1
    else:
        print(Fore.GREEN + "✅ 所有测试通过！" + Style.RESET_ALL)
        return 0


def run_single_test(test_module):
    """运行单个测试模块"""
    print(f"\n📦 运行: {test_module}")
    print("-" * 70)

    try:
        module = __import__(test_module)
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromModule(module)
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)

        # 返回退出码
        return 1 if (result.failures or result.errors) else 0

    except Exception as e:
        print(Fore.RED + f"❌ 错误: {e}" + Style.RESET_ALL)
        return 1


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='运行语音助手单元测试')
    parser.add_argument(
        '--module', '-m',
        type=str,
        help='运行特定测试模块 (例如: test_config)'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='详细输出'
    )

    args = parser.parse_args()

    # 运行测试
    if args.module:
        exit_code = run_single_test(args.module)
    else:
        exit_code = run_tests()

    sys.exit(exit_code)


if __name__ == '__main__':
    main()
