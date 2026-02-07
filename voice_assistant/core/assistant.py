"""
语音助手主程序 - 多线程持续监听模式
"""

import os
import time
import threading
import msvcrt
import numpy as np
import torch
from datetime import datetime
from typing import Optional, Tuple, List
from colorama import Fore, Style, init
from voice_assistant.core.config import Config, UI_CONFIG, SPEAKER_CONFIG, ASSISTANT_CONFIG
from voice_assistant.core.recorder import AudioRecorder
from voice_assistant.core.recognizer import SpeechRecognizer
from voice_assistant.core.llm_client import OllamaClient
from voice_assistant.core.tts_engine import TTSEngine
from voice_assistant.core.speaker_recognizer import SpeakerRecognizer
from voice_assistant.core.porcupine_wake_word import PorcupineWakeWord
from voice_assistant.utils.logger import get_logger

# 初始化 colorama
init(autoreset=True)

# 获取日志实例
logger = get_logger("VoiceAssistant")


class VoiceAssistant:
    def __init__(self):
        logger.system_start("语音助手")

        # 初始化各个模块
        self.recorder = AudioRecorder()
        self.recognizer = SpeechRecognizer()
        self.llm = OllamaClient()
        self.tts = TTSEngine()

        # jarvis 相关状态（先读取配置）
        self.active_speaker_id = ASSISTANT_CONFIG.get("active_speaker_id")  # 当前激活的说话人ID
        self.speaker_embedding = ASSISTANT_CONFIG.get("speaker_embedding")  # 当前激活说话人的声纹
        self.paused_conversation = None  # 暂存的对话状态
        self.enable_trigger_word = ASSISTANT_CONFIG.get("enable_trigger_word", False)  # 是否启用触发词检测
        self.trigger_word = ASSISTANT_CONFIG.get("trigger_word", "奔赴同学")  # 触发词（text模式使用）
        self.trigger_variants = ASSISTANT_CONFIG.get("trigger_variants", ["奔赴同学"])  # 触发词变体（text模式使用）
        self.trigger_match_threshold = ASSISTANT_CONFIG.get("trigger_match_threshold", 0.6)  # 模糊匹配阈值（text模式使用）
        self.assistant_response = ASSISTANT_CONFIG.get("response", "我在")  # 响应语
        self.trigger_word_mode = ASSISTANT_CONFIG.get("trigger_word_mode", "text")  # "text" 或 "porcupine"
        self.wake_word_detected = False  # 标记是否检测到唤醒词

        # 初始化 Porcupine 唤醒词引擎
        self.porcupine = PorcupineWakeWord()

        if self.enable_trigger_word and self.trigger_word_mode == "porcupine":
            try:
                self.porcupine.initialize(
                    access_key=ASSISTANT_CONFIG.get("porcupine_access_key"),
                    keywords=ASSISTANT_CONFIG.get("porcupine_keywords", ["jarvis", "奔富"]),
                    sensitivities=ASSISTANT_CONFIG.get("porcupine_sensitivities", [0.5, 0.5])
                )
                logger.info(f"✅ Porcupine 唤醒词引擎已启用（模式: porcupine）")
                # 将 Porcupine 传递给 recorder
                self.recorder.set_porcupine(self.porcupine)
            except Exception as e:
                logger.warning(f"Porcupine 初始化失败: {e}，将使用文本匹配模式")
                self.trigger_word_mode = "text"
        elif self.enable_trigger_word and self.trigger_word_mode == "text":
            logger.info("✅ 文本匹配唤醒词模式（模式: text）")
        else:
            logger.info("⚠️ 唤醒词功能未启用，直接对话模式")

        # 初始化声纹识别器（根据触发词模式决定是否启用）
        self.speaker_enabled = self.enable_trigger_word and SPEAKER_CONFIG["enabled"]
        if self.speaker_enabled:
            try:
                self.speaker_recognizer = SpeakerRecognizer()
                self.speaker_recognizer.load_pipeline()
                self.speaker_recognizer.load_speaker_db()
                registered_speakers = self.speaker_recognizer.get_registered_speakers()
                if registered_speakers:
                    logger.info(f"✅ 声纹识别已启用，已注册说话人: {', '.join(registered_speakers)}")
                else:
                    logger.info("✅ 声纹识别已启用，但暂无注册说话人")
            except Exception as e:
                logger.warning(f"声纹识别初始化失败: {e}，将禁用声纹识别功能")
                self.speaker_enabled = False
                self.speaker_recognizer = None
        else:
            self.speaker_recognizer = None
            if self.enable_trigger_word:
                logger.info("声纹识别功能未启用")
            else:
                logger.info("⚠️ 触醒词已关闭，声纹识别不执行，LLM 与任何人对话")

        # 线程控制
        self.is_running = True
        self.recording_thread = None
        self.processing_thread = None

        # 状态标志
        self.is_recording = False
        self.is_processing = False

        # 对话历史（用于上下文感知）
        self.conversation_history = []
        self.max_history_items = Config.HISTORY_CONFIG["max_history_items"]
        self.history_enabled = Config.HISTORY_CONFIG["enabled"]

        # 设置回调
        self.recorder.on_voice_detected = self._on_voice_detected
        self.recorder.on_wake_word_detected = self._on_wake_word_detected  # Porcupine 唤醒词回调

        logger.system_ready()
        self.print_usage()
        self.print_status()

        # 播放欢迎语
        if Config.WELCOME_MESSAGE:
            print(Fore.GREEN + f"🎵 正在播放欢迎语..." + Style.RESET_ALL)
            self.tts.synthesize_and_play(Config.WELCOME_MESSAGE)

    def _check_trigger_word(self, text: str) -> bool:
        """
        检查文本中是否包含触发词（支持模糊匹配）

        Args:
            text: 识别到的文本

        Returns:
            是否包含触发词
        """
        # 如果未启用触发词检测，直接返回 True（直接对话模式）
        if not self.enable_trigger_word:
            return True

        if not text:
            return False

        text = text.lower().strip()

        # 1. 精确匹配触发词
        if self.trigger_word in text:
            logger.debug(f"精确匹配触发词: {self.trigger_word}")
            return True

        # 2. 模糊匹配触发词变体
        for variant in self.trigger_variants:
            if variant in text:
                logger.debug(f"变体匹配触发词: {variant}")
                return True

        # 3. 基于字符相似度的模糊匹配
        # 提取文本中的关键部分（2-4个字符）进行匹配
        text_len = len(text)
        for i in range(text_len):
            for j in range(i + 2, min(i + 5, text_len + 1)):
                substring = text[i:j]
                similarity = self._calculate_similarity(substring, self.trigger_word)
                if similarity >= self.trigger_match_threshold:
                    logger.debug(f"模糊匹配触发词: '{substring}' ~ '{self.trigger_word}' (相似度: {similarity:.2f})")
                    return True

        return False

    def _on_wake_word_detected(self, keyword_name, audio_data):
        """
        Porcupine 检测到唤醒词的回调

        Args:
            keyword_name: 唤醒词名称
            audio_data: 音频数据
        """
        logger.info(f"✅ Porcupine 唤醒词检测: {keyword_name}")
        self.wake_word_detected = True

        # 直接调用触发词处理逻辑
        self._handle_porcupine_wake_word(keyword_name, audio_data)

    def _handle_porcupine_wake_word(self, keyword_name, audio_data):
        """
        处理 Porcupine 唤醒词事件

        Args:
            keyword_name: 唤醒词名称
            audio_data: 音频数据
        """
        # 保存音频到临时文件用于声纹识别
        import tempfile
        import soundfile as sf

        temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        temp_file.close()

        # 转换为 numpy 数组并保存
        audio_array = np.array(audio_data, dtype=np.int16)
        sf.write(temp_file.name, audio_array, self.recorder.rate)

        logger.info(f"唤醒词音频已保存: {temp_file.name}")

        # 声纹验证（如果启用）
        if self.speaker_enabled and self.speaker_recognizer:
            try:
                # 提取当前声纹向量（不自动注册，先检查是否已存在）
                from pyannote.audio import Model, Inference

                model = Model.from_pretrained("pyannote/wespeaker-voxceleb-resnet34-lm",
                                               token=SPEAKER_CONFIG.get("huggingface_token", ""))
                inference = Inference(model, window="whole")
                device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
                inference.to(device)

                # 读取音频文件
                waveform, sample_rate = sf.read(temp_file.name)
                if len(waveform.shape) == 1:
                    waveform = waveform.reshape(1, -1)
                else:
                    waveform = waveform.T

                # 提取声纹向量
                with torch.no_grad():
                    embedding = inference({"waveform": torch.from_numpy(waveform).float().to(device),
                                         "sample_rate": sample_rate})
                    if isinstance(embedding, torch.Tensor):
                        embedding = embedding.cpu().numpy()
                    if embedding.ndim == 1:
                        embedding = embedding.reshape(1, -1)

                # 检查该声纹是否已在数据库中
                matched_speaker_id = None
                best_similarity = 0.0

                for speaker_id, registered_embedding in self.speaker_recognizer.speaker_db.items():
                    emb_flat = embedding.flatten()
                    reg_emb_flat = registered_embedding.flatten()

                    # 使用余弦相似度
                    similarity = np.dot(emb_flat, reg_emb_flat) / (
                        np.linalg.norm(emb_flat) * np.linalg.norm(reg_emb_flat)
                    )

                    if similarity > best_similarity:
                        best_similarity = similarity
                        matched_speaker_id = speaker_id

                # 使用验证阈值判断是否已存在
                verify_threshold = SPEAKER_CONFIG.get("verify_threshold", 0.6)

                if best_similarity >= verify_threshold:
                    # 已存在于数据库中
                    logger.info(f"✅ 唤醒词声纹已存在: {matched_speaker_id} (相似度: {best_similarity:.3f})")
                    speaker_id = matched_speaker_id
                    speaker_embedding = self.speaker_recognizer.speaker_db[speaker_id]
                else:
                    # 不存在于数据库中，自动注册
                    logger.info(f"⚠️ 唤醒词声纹不存在 (最高相似度: {best_similarity:.3f})，正在自动注册...")
                    logger.debug(f"唤醒词注册前，speaker_db 内容: {list(self.speaker_recognizer.speaker_db.keys())}")
                    speaker_id, _ = self.speaker_recognizer.verify_speaker(
                        temp_file.name,
                        auto_register=True  # 自动注册新用户
                    )
                    logger.debug(f"唤醒词注册后，speaker_db 内容: {list(self.speaker_recognizer.speaker_db.keys())}")
                    # 确保从数据库中获取声纹（而不是使用之前提取的临时 embedding）
                    speaker_embedding = self.speaker_recognizer.speaker_db.get(speaker_id)
                    # 如果数据库中找不到，使用之前提取的 embedding
                    if speaker_embedding is None:
                        logger.warning(f"警告: 无法从数据库获取 {speaker_id} 的声纹，使用临时 embedding")
                        speaker_embedding = embedding
                    logger.info(f"✅ 自动注册新说话人: {speaker_id}")

                # 处理触发词逻辑
                if speaker_embedding is not None:
                    # 设置激活用户
                    self._handle_trigger_word_logic(speaker_id, speaker_embedding)
                    # 触发 LLM 回复流程，发送 "jarvis, 你好"
                    self._trigger_llm_greeting()
                else:
                    logger.warning("无法提取声纹，跳过唤醒词处理")

            except Exception as e:
                logger.warning(f"唤醒词声纹验证失败: {e}")

        # 删除临时文件
        try:
            import os
            os.unlink(temp_file.name)
        except:
            pass

    def _calculate_similarity(self, s1: str, s2: str) -> float:
        """
        计算两个字符串的相似度（基于最长公共子序列）

        Args:
            s1: 字符串1
            s2: 字符串2

        Returns:
            相似度 (0-1)
        """
        if not s1 or not s2:
            return 0.0

        # 使用简单的字符匹配算法
        # 计算共同字符数 / 最大长度
        s1_chars = set(s1)
        s2_chars = set(s2)

        common_chars = s1_chars & s2_chars
        all_chars = s1_chars | s2_chars

        if not all_chars:
            return 0.0

        # 基础相似度
        base_similarity = len(common_chars) / len(all_chars)

        # 考虑顺序（简单的顺序匹配）
        order_score = 0.0
        min_len = min(len(s1), len(s2))
        for i in range(min_len):
            if i < len(s1) and i < len(s2) and s1[i] == s2[i]:
                order_score += 1.0

        order_similarity = order_score / max(len(s1), len(s2)) if max(len(s1), len(s2)) > 0 else 0.0

        # 综合相似度
        final_similarity = base_similarity * 0.6 + order_similarity * 0.4

        return final_similarity

    def print_usage(self):
        """打印使用说明"""
        print(Fore.YELLOW + "📖 使用说明:" + Style.RESET_ALL)
        print("-" * 70)
        print("系统会持续监听麦克风输入")
        print(f"静音检测: 连续静音 {self.recorder.silence_duration} 秒后自动停止录音")
        print(f"最小录音时长: {self.recorder.min_duration} 秒（避免误触发）")
        print(f"日志文件: {logger.log_dir}/")

        if self.speaker_enabled and self.speaker_recognizer:
            registered_speakers = self.speaker_recognizer.get_registered_speakers()
            if registered_speakers:
                print(f"声纹识别: 已启用 | 已注册说话人: {', '.join(registered_speakers)}")
            else:
                print(f"声纹识别: 已启用 | 暂无注册说话人")
        else:
            print("声纹识别: 未启用")

        print("-" * 70)
        print(f"按 {Fore.RED}q{Style.RESET_ALL} 或 {Fore.RED}Ctrl+C{Style.RESET_ALL} 退出程序\n")

    def print_status(self, status="监听中"):
        """打印当前状态"""
        if UI_CONFIG["show_timestamp"]:
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(Fore.CYAN + f"[{timestamp}] {status}" + Style.RESET_ALL)
        else:
            print(Fore.CYAN + status + Style.RESET_ALL)

    def _on_voice_detected(self):
        """检测到语音时的回调"""
        self.is_recording = True
        if UI_CONFIG["show_debug_info"]:
            logger.debug("语音检测回调被触发")

    def start_listening(self):
        """开始持续监听（主线程）"""
        logger.info("🎯 语音助手已就绪，开始持续监听...")
        logger.info("=" * 70)

        try:
            while self.is_running:
                # 检查是否按下了 'q' 键退出
                if msvcrt.kbhit():
                    key = msvcrt.getch().decode('utf-8', errors='ignore').lower()
                    if key == 'q':
                        logger.info("用户按 q 键退出程序")
                        self.is_running = False
                        break

                # 如果正在处理上一轮对话，等待
                if self.is_processing:
                    time.sleep(0.5)
                    continue

                # 开始新一轮录音
                self.process_round()

        except KeyboardInterrupt:
            logger.system_stop()
        finally:
            self.cleanup()

    def process_round(self):
        """处理一轮完整的对话流程"""
        try:
            # 1. 开始录音监听
            self.recorder.start_continuous_recording()

            # 2. 处理音频流（阻塞，直到检测到静音停止或唤醒词）
            self.print_status("👂 监听中...")
            audio_data = self.recorder.process_audio_stream()

            # 3. 如果没有音频数据，返回继续监听
            if not audio_data:
                self.recorder.reset_recording()
                return

            # 4. 检查是否是 Porcupine 唤醒词检测
            if isinstance(audio_data, dict) and audio_data.get("type") == "wake_word":
                # 唤醒词已经在回调中处理，直接返回
                self.recorder.reset_recording()
                return

            # 5. 停止录音
            self.is_recording = False
            self.print_status("🛑 监听完毕")

            # 5. 在新线程中处理后续流程（语音识别 → LLM → TTS）
            self.processing_thread = threading.Thread(
                target=self._process_conversation,
                args=(audio_data,),
                daemon=True
            )
            self.is_processing = True
            self.processing_thread.start()

            # 清理录音器准备下一轮
            self.recorder.reset_recording()

        except Exception as e:
            logger.error_occurred("ProcessRoundError", str(e))
            self.is_recording = False

    def _process_conversation(self, audio_data):
        """处理完整的对话流程（在单独线程中运行）"""
        temp_file = None

        try:
            # 标记为处理中
            self.is_processing = True

            # 保存音频到临时文件
            import tempfile
            import os
            temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            temp_file.close()

            # 保存音频数据
            import soundfile as sf
            import numpy as np

            if isinstance(audio_data, dict):
                # 内存模式
                audio = np.frombuffer(audio_data["data"], dtype=np.int16)
                sf.write(temp_file.name, audio, audio_data["sample_rate"])
            else:
                # 文件模式
                import shutil
                shutil.copy(audio_data, temp_file.name)

            # 1️⃣ 语音识别（先用 Whisper 识别整个音频，保证最高识别率）
            self.print_status("🔄 正在识别语音...")
            user_text = self.recognizer.transcribe(temp_file.name)

            # 2️⃣ 声纹验证（如果启用触发词检测，才验证声纹）
            speaker_id = "UNKNOWN"
            speaker_similarity = 0.0
            speaker_embedding = None
            if self.enable_trigger_word and self.speaker_enabled and self.speaker_recognizer:
                self.print_status("👤 正在验证声纹...")
                try:
                    logger.debug(f"对话验证前，speaker_db 内容: {list(self.speaker_recognizer.speaker_db.keys())}")
                    # 提取当前音频的声纹（普通验证，不自动注册）
                    speaker_id, speaker_similarity = self.speaker_recognizer.verify_speaker(
                        temp_file.name,
                        auto_register=False  # 普通对话不自动注册
                    )
                    logger.debug(f"对话验证后，speaker_db 内容: {list(self.speaker_recognizer.speaker_db.keys())}")
                    logger.info(f"声纹验证: {speaker_id} (相似度: {speaker_similarity:.3f})")

                    # 如果匹配成功，获取声纹向量
                    if speaker_id != "UNKNOWN":
                        speaker_embedding = self.speaker_recognizer.speaker_db.get(speaker_id)
                    else:
                        # 声纹不匹配，检查是否是激活用户（可能是唤醒词声纹不够准确）
                        logger.info("声纹不匹配，检查是否是激活用户...")
                        # 如果是激活用户说话，使用当前音频更新声纹
                        if self.active_speaker_id and self.speaker_recognizer:
                            try:
                                # 重新提取声纹并更新到数据库
                                from pyannote.audio import Model, Inference
                                import torch
                                import soundfile as sf

                                model = Model.from_pretrained("pyannote/wespeaker-voxceleb-resnet34-lm",
                                                               token=SPEAKER_CONFIG.get("huggingface_token", ""))
                                inference = Inference(model, window="whole")
                                device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
                                inference.to(device)

                                waveform, sample_rate = sf.read(temp_file.name)
                                if len(waveform.shape) == 1:
                                    waveform = waveform.reshape(1, -1)
                                else:
                                    waveform = waveform.T

                                with torch.no_grad():
                                    new_embedding = inference({"waveform": torch.from_numpy(waveform).float().to(device),
                                                             "sample_rate": sample_rate})
                                    if isinstance(new_embedding, torch.Tensor):
                                        new_embedding = new_embedding.cpu().numpy()
                                    if new_embedding.ndim == 1:
                                        new_embedding = new_embedding.reshape(1, -1)

                                # 更新激活用户的声纹
                                self.speaker_recognizer.speaker_db[self.active_speaker_id] = new_embedding
                                self.speaker_embedding = new_embedding
                                speaker_id = self.active_speaker_id
                                speaker_embedding = new_embedding
                                logger.info(f"✅ 已更新激活用户 {self.active_speaker_id} 的声纹")
                            except Exception as e:
                                logger.warning(f"更新声纹失败: {e}")
                except Exception as e:
                    logger.warning(f"声纹验证失败: {e}")

            # 构建识别结果（用于后续处理）
            recognized_segments = [{
                "speaker": speaker_id,
                "text": user_text,
                "start": 0.0,
                "end": 0.0
            }]

            if not user_text or user_text.strip() == "":
                logger.warning("未识别到语音内容，继续监听...")
                self.is_processing = False
                return

            # 3️⃣ 检查是否为触发词"奔赴同学"（仅在启用触发词时检查）
            is_trigger_word = False
            if self.enable_trigger_word:
                is_trigger_word = self._check_trigger_word(user_text)

                if is_trigger_word:
                    # 检测到触发词，需要提取声纹并注册/验证
                    logger.info(f"检测到触发词: {self.trigger_word}")

                    # 提取当前音频的声纹（启用自动注册）
                    trigger_speaker_id = "UNKNOWN"
                    trigger_speaker_embedding = None
                    if self.speaker_enabled and self.speaker_recognizer:
                        try:
                            # 触发词场景下启用自动注册
                            trigger_speaker_id, trigger_similarity = self.speaker_recognizer.verify_speaker(
                                temp_file.name,
                                auto_register=True  # 触发词时自动注册新用户
                            )
                            logger.info(f"触发词声纹验证: {trigger_speaker_id} (相似度: {trigger_similarity:.3f})")

                            # 获取声纹向量
                            if trigger_speaker_id != "UNKNOWN":
                                trigger_speaker_embedding = self.speaker_recognizer.speaker_db.get(trigger_speaker_id)
                        except Exception as e:
                            logger.warning(f"触发词声纹验证失败: {e}")

                    # 处理触发词逻辑
                    if trigger_speaker_embedding is not None:
                        response_text = self._handle_trigger_word_logic(trigger_speaker_id, trigger_speaker_embedding)

                        # 打印响应
                        print(Fore.GREEN + f"🤖 {ASSISTANT_CONFIG.get('name', 'jarvis')}: " + Style.RESET_ALL + response_text)
                        logger.info(f"🤖 助手: {response_text}")
                    else:
                        logger.warning("无法提取声纹，跳过触发词处理")

                    self.is_processing = False
                    return

            # 4️⃣ 检查说话人权限（仅在启用触发词时检查）
            if self.enable_trigger_word:
                # 使用步骤2中已验证的 speaker_id 和 speaker_embedding
                if speaker_id == "UNKNOWN":
                    logger.info("说话人未知，跳过本次对话")
                    self.is_processing = False
                    return

                # 检查是否为激活用户
                if self.active_speaker_id is None:
                    # 没有激活用户，需要说触发词激活
                    if is_trigger_word:
                        logger.info(f"新用户 {speaker_id} 说触发词，设置为激活用户")
                        self.active_speaker_id = speaker_id
                        self.speaker_embedding = speaker_embedding
                        # 回复"我在"
                        response_text = ASSISTANT_CONFIG.get("response", "我在")
                        print(Fore.GREEN + f"🤖 {ASSISTANT_CONFIG.get('name', 'jarvis')}: " + Style.RESET_ALL + response_text)
                        self._speak(response_text)
                    else:
                        logger.info("未激活用户，需要说触发词")
                        self.is_processing = False
                        return
                else:
                    # 有激活用户，检查是否为同一人（使用声纹比对）
                    if speaker_id == self.active_speaker_id:
                        logger.info(f"激活用户 {speaker_id} 说话，继续处理")
                    elif speaker_embedding is not None and self.speaker_embedding is not None:
                        # 声纹比对，检查是否为同一人
                        similarity = self._compare_speaker_embeddings(speaker_embedding, self.speaker_embedding)
                        if similarity >= SPEAKER_CONFIG["verify_threshold"]:
                            logger.info(f"声纹匹配成功（相似度: {similarity:.3f}），确认为激活用户")
                        else:
                            logger.info(f"说话人 {speaker_id} 不是激活用户 {self.active_speaker_id}（声纹相似度: {similarity:.3f}），跳过")
                            self.is_processing = False
                            return
                    else:
                        logger.info(f"说话人 {speaker_id} 不是激活用户 {self.active_speaker_id}，跳过")
                        self.is_processing = False
                        return

            # 6️⃣ 文本整理（修正语音识别错误，使用上下文）
            self.print_status("📝 正在整理文本...")

            # 准备历史上下文（只包含之前的对话）
            context_history = self.conversation_history if self.history_enabled else None
            if context_history:
                logger.debug(f"文本整理使用历史记录: {len(context_history)} 轮")
            else:
                logger.debug("文本整理不使用历史记录")

            cleaned_text = self.llm.cleanup_text(user_text, context_history)
            if cleaned_text != user_text:
                logger.info(f"文本已整理: '{user_text}' -> '{cleaned_text}'")
            else:
                logger.info("文本无需整理")

            # 7️⃣ 调用大语言模型（使用历史记录）
            self.print_status("🤖 AI 正在思考...")
            history_for_llm = self.conversation_history if self.history_enabled else None
            if history_for_llm:
                logger.debug(f"LLM 对话使用历史记录: {len(history_for_llm)} 轮")
            else:
                logger.debug("LLM 对话不使用历史记录")

            response_text = self.llm.chat(cleaned_text, history_for_llm)

            # 8️⃣ 清理 TTS 不适合的符号
            response_text = self._cleanup_tts_text(response_text)

            # 9️⃣ 语音合成和播放
            self.print_status("🔊 正在合成语音...")
            self.tts.synthesize_and_play(response_text)

            # 10️ 显示识别结果（包含说话人信息）
            self._print_conversation_result(speaker_id, speaker_similarity, cleaned_text, response_text)

            # 11️ 更新对话历史
            self._update_conversation_history(cleaned_text, response_text)

            # 清理临时文件
            self._cleanup_temp_files()

            # 清屏（如果配置了）
            if UI_CONFIG["clear_screen"]:
                print("\n" + "=" * 70 + "\n")

            logger.status_continue()

        except Exception as e:
            logger.exception("处理对话失败")
        finally:
            # 标记处理完成
            self.is_processing = False

            # 清理临时文件
            if temp_file and os.path.exists(temp_file.name):
                try:
                    os.remove(temp_file.name)
                    logger.debug(f"已清理临时文件: {temp_file.name}")
                except Exception as e:
                    logger.warning(f"清理临时文件失败: {e}")

    def _update_conversation_history(self, user_text, assistant_text):
        """更新对话历史记录"""
        if not self.history_enabled:
            logger.debug("历史记录功能已禁用，跳过更新")
            return

        # 添加新的对话对
        self.conversation_history.append((user_text, assistant_text))

        # 保持历史不超过最大限制
        if len(self.conversation_history) > self.max_history_items:
            self.conversation_history = self.conversation_history[-self.max_history_items:]

        # 调试：打印详细的历史记录
        logger.debug(f"对话历史已更新，当前有 {len(self.conversation_history)} 条记录")
        if logger.log_dir:  # 检查是否有日志目录
            for i, (user_msg, assistant_msg) in enumerate(self.conversation_history):
                logger.debug(f"  历史记录 {i+1}: 用户: '{user_msg}' | 助手: '{assistant_msg}'")

    def _cleanup_tts_text(self, text):
        """清理 TTS 不适合的符号
        移除会让 Edge TTS 读出来的符号，如 *, &, # 等
        """
        import re

        # 移除不需要的符号
        text = re.sub(r'[*&#$#@%]', '', text)

        # 替换某些符号为中文标点
        text = text.replace('&', '和')
        text = text.replace('#', '号')
        text = text.replace('*', '')

        # 移除多余的空格
        text = re.sub(r'\s+', ' ', text).strip()

        logger.debug(f"TTS 文本清理前: {repr(text)}")
        logger.debug(f"TTS 文本清理后: {repr(text)}")

        return text

    def _print_conversation_result(self, speaker_id, speaker_similarity, user_text, response_text):
        """打印对话结果，包含说话人信息"""
        # 打印用户输入
        speaker_display = speaker_id if speaker_id != "UNKNOWN" else "未知用户"

        # 判断是否是新自动注册的用户
        is_new_user = speaker_id.startswith("用户") and speaker_similarity >= 1.0

        if speaker_id != "UNKNOWN":
            if is_new_user:
                # 新自动注册的用户
                print(Fore.YELLOW + f"👤 {speaker_display} (新注册): " + Style.RESET_ALL + user_text)
            else:
                # 已注册的用户
                print(Fore.CYAN + f"👤 {speaker_display} (相似度: {speaker_similarity:.2f}): " + Style.RESET_ALL + user_text)
        else:
            print(Fore.CYAN + f"👤 {speaker_display}: " + Style.RESET_ALL + user_text)

        # 打印 AI 回复
        print(Fore.GREEN + f"🤖 助手: " + Style.RESET_ALL + response_text)

        # 记录到日志
        if self.speaker_enabled:
            if is_new_user:
                logger.info(f"👤 自动注册新说话人: {speaker_display}")
            else:
                logger.info(f"👤 识别说话人: {speaker_display} (相似度: {speaker_similarity:.3f})")
        logger.info(f"👤 用户: {user_text}")
        logger.info(f"🤖 助手: {response_text}")

    def _check_speaker_permission(self, speaker_id: str, audio_data) -> bool:
        """
        检查说话人是否有权限对话（已弃用，使用 _check_speaker_permission_multi）

        Returns:
            True 表示有权限（是"jarvis"声纹的人）
            False 表示无权限（不是"jarvis"声纹的人）
        """
        # 直接调用新的多版本方法
        return self._check_speaker_permission_multi(speaker_id, [], audio_data)

    def _check_speaker_permission(self, speaker_id: str, audio_data) -> bool:
        """
        检查说话人是否有权限对话

        Returns:
            True 表示有权限（是"jarvis"声纹的人）
            False 表示无权限（不是"jarvis"声纹的人）
        """
        # 如果没有激活说话人，无权限
        if self.active_speaker_id is None:
            logger.info("未激活说话人，无权限")
            return False

        # 如果是说话人识别失败，无权限
        if speaker_id == "UNKNOWN":
            logger.info("说话人识别失败，无权限")
            return False

        # 获取当前说话人的声纹并对比
        current_speaker_embedding = None
        temp_file = None
        if self.speaker_enabled and self.speaker_recognizer:
            try:
                import tempfile
                import os
                import soundfile as sf
                import numpy as np

                # 创建临时文件
                temp_file = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                temp_file.close()

                # 保存音频数据
                if isinstance(audio_data, dict):
                    audio = np.frombuffer(audio_data["data"], dtype=np.int16)
                    sf.write(temp_file.name, audio, audio_data["sample_rate"])
                else:
                    import shutil
                    shutil.copy(audio_data, temp_file.name)

                # 读取音频文件
                waveform, sample_rate = sf.read(temp_file.name)

                # 转换为 torch tensor
                if len(waveform.shape) == 1:
                    waveform = waveform.reshape(1, -1)
                else:
                    waveform = waveform.T

                import torch
                from pyannote.audio import Model, Inference

                model = Model.from_pretrained("pyannote/wespeaker-voxceleb-resnet34-lm", token=SPEAKER_CONFIG.get("huggingface_token", ""))
                inference = Inference(model, window="whole")
                device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
                inference.to(device)

                with torch.no_grad():
                    current_speaker_embedding = inference({"waveform": torch.from_numpy(waveform).float().to(device), "sample_rate": sample_rate})
                    if isinstance(current_speaker_embedding, torch.Tensor):
                        current_speaker_embedding = current_speaker_embedding.cpu().numpy()
                    if current_speaker_embedding.ndim == 1:
                        current_speaker_embedding = current_speaker_embedding.reshape(1, -1)
            except Exception as e:
                logger.warning(f"获取当前说话人声纹失败: {e}")
                return False
            finally:
                # 清理临时文件
                if temp_file and os.path.exists(temp_file.name):
                    try:
                        os.remove(temp_file.name)
                        logger.debug(f"已清理临时文件: {temp_file.name}")
                    except Exception as e:
                        logger.warning(f"清理临时文件失败: {e}")

        # 对比声纹
        is_same_person = self._compare_speaker_embeddings(current_speaker_embedding, self.speaker_embedding)

        if is_same_person:
            logger.info(f"说话人 {speaker_id} 与激活说话人 {self.active_speaker_id} 相同，有权限")
            return True
        else:
            logger.info(f"说话人 {speaker_id} 与激活说话人 {self.active_speaker_id} 不同，无权限")
            return False

    def _set_active_speaker(self, speaker_id: str, embedding: np.ndarray):
        """设置激活的说话人和声纹"""
        self.active_speaker_id = speaker_id
        self.speaker_embedding = embedding
        # 更新配置（可选，用于下次启动时恢复）
        ASSISTANT_CONFIG["active_speaker_id"] = speaker_id
        ASSISTANT_CONFIG["speaker_embedding"] = embedding
        logger.info(f"激活说话人: {speaker_id}")

    def _pause_conversation(self):
        """暂存当前对话状态"""
        self.paused_conversation = {
            "history": self.conversation_history.copy(),
            "active_speaker_id": self.active_speaker_id,
            "speaker_embedding": self.speaker_embedding
        }
        logger.info(f"暂存对话: 说话人={self.active_speaker_id}, 历史记录数={len(self.conversation_history)}")

    def _resume_conversation(self):
        """恢复对话状态"""
        if self.paused_conversation:
            self.conversation_history = self.paused_conversation["history"].copy()
            self.active_speaker_id = self.paused_conversation["active_speaker_id"]
            self.speaker_embedding = self.paused_conversation["speaker_embedding"]
            logger.info(f"恢复对话: 说话人={self.active_speaker_id}, 历史记录数={len(self.conversation_history)}")
            self.paused_conversation = None

    def _compare_speaker_embeddings(self, emb1: np.ndarray, emb2: np.ndarray) -> bool:
        """
        比较两个声纹是否为同一人

        Returns:
            True 表示相似度高（同一人），False 表示不同人
        """
        if emb1 is None or emb2 is None:
            return False

        # 展平为一维向量
        emb1_flat = emb1.flatten()
        emb2_flat = emb2.flatten()

        # 计算余弦相似度
        similarity = np.dot(emb1_flat, emb2_flat) / (
            np.linalg.norm(emb1_flat) * np.linalg.norm(emb2_flat)
        )

        # 使用阈值判断
        threshold = SPEAKER_CONFIG.get("verify_threshold", 0.7)
        is_same = similarity >= threshold

        logger.debug(f"声纹相似度: {similarity:.3f}, 阈值: {threshold}, 结果: {'同一人' if is_same else '不同人'}")

        return is_same

    def _cleanup_temp_files(self):
        """清理临时文件"""
        if Config.AUDIO_TRANSFER_MODE == "file":
            for file in Config.TEMP_FILES.values():
                if os.path.exists(file):
                    os.remove(file)
                    logger.file_deleted(file)

    def stop(self):
        """停止助手"""
        self.is_running = False
        if self.recorder:
            self.recorder.stop_recording()

    def cleanup(self):
        """清理资源"""
        self.stop()
        if self.recorder:
            self.recorder.close()
        logger.info("✅ 资源清理完成")

    def _extract_speaker_embedding(self, audio_file: str, start: float, end: float) -> Optional[np.ndarray]:
        """
        提取音频片段的说话人声纹

        Args:
            audio_file: 音频文件路径
            start: 开始时间（秒）
            end: 结束时间（秒）

        Returns:
            声纹嵌入向量，失败返回 None
        """
        try:
            import soundfile as sf
            import numpy as np
            import torch
            from pyannote.audio import Model, Inference

            # 读取音频文件
            waveform, sample_rate = sf.read(audio_file)

            # 计算采样点索引
            start_sample = int(start * sample_rate)
            end_sample = int(end * sample_rate)

            # 边界检查
            start_sample = max(0, start_sample)
            end_sample = min(len(waveform), end_sample)

            if end_sample <= start_sample:
                logger.warning(f"无效的时间段: {start}-{end} 秒")
                return None

            # 提取音频段
            segment = waveform[start_sample:end_sample]

            # 转换为 torch tensor
            if len(segment.shape) == 1:
                segment = segment.reshape(1, -1)
            else:
                segment = segment.T

            # 加载模型
            model = Model.from_pretrained("pyannote/wespeaker-voxceleb-resnet34-lm", token=SPEAKER_CONFIG.get("huggingface_token", ""))
            inference = Inference(model, window="whole")
            device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            inference.to(device)

            # 提取声纹
            with torch.no_grad():
                embedding = inference({"waveform": torch.from_numpy(segment).float().to(device), "sample_rate": sample_rate})
                if isinstance(embedding, torch.Tensor):
                    embedding = embedding.cpu().numpy()
                if embedding.ndim == 1:
                    embedding = embedding.reshape(1, -1)

            return embedding

        except Exception as e:
            logger.warning(f"提取说话人声纹失败: {e}")
            return None

    def _handle_trigger_word_logic(self, speaker_id: str, embedding: np.ndarray):
        """
        处理触发词"jarvis"的逻辑（分离后的版本）
        只设置激活用户，不返回固定回复，由调用方触发 LLM 问候流程

        Args:
            speaker_id: 说话人ID
            embedding: 说话人声纹
        """
        # 判断场景
        if self.speaker_embedding is None:
            # 场景1：首次触发
            logger.info("场景1：首次触发jarvis")
            self._set_active_speaker(speaker_id, embedding)
            self.conversation_history.clear()  # 清空历史

        else:
            # 场景2或3：再次触发
            is_same_person = self._compare_speaker_embeddings(embedding, self.speaker_embedding)

            if is_same_person:
                # 场景2：同一人重新触发
                logger.info("场景2：同一人重新喊jarvis")
                # 暂存当前对话
                self._pause_conversation()
                # 恢复对话
                self._resume_conversation()
            else:
                # 场景3：不同人首次触发
                logger.info("场景3：不同人首次喊jarvis")
                # 暂存当前对话
                self._pause_conversation()
                # 覆盖声纹
                self._set_active_speaker(speaker_id, embedding)
                # 清空历史（重新开始）
                self.conversation_history.clear()

    def _trigger_llm_greeting(self):
        """
        触发 LLM 问候流程
        发送 "jarvis, 你好" 给 LLM 并播放回复
        """
        try:
            greeting_text = "jarvis, 你好"
            logger.info(f"🤖 发送问候语: {greeting_text}")

            # 调用 LLM 生成回复
            self.print_status("🤖 AI 正在思考...")
            history_for_llm = self.conversation_history if self.history_enabled else None
            response_text = self.llm.chat(greeting_text, history_for_llm)

            # 清理 TTS 不适合的符号
            response_text = self._cleanup_tts_text(response_text)

            # 语音合成和播放
            self.print_status("🔊 正在合成语音...")
            self.tts.synthesize_and_play(response_text)

            # 打印回复
            print(Fore.GREEN + f"🤖 {ASSISTANT_CONFIG.get('name', 'jarvis')}: " + Style.RESET_ALL + response_text)
            logger.info(f"🤖 助手: {response_text}")

            # 更新对话历史
            self._update_conversation_history(greeting_text, response_text)

        except Exception as e:
            logger.error(f"触发问候流程失败: {e}")
            # 如果失败，使用默认回复
            default_response = "我在"
            print(Fore.GREEN + f"🤖 {ASSISTANT_CONFIG.get('name', 'jarvis')}: " + Style.RESET_ALL + default_response)
            self._speak(default_response)

    def _check_speaker_permission_multi(self, speaker_id: str, recognized_segments: List, audio_file: str) -> bool:
        """
        检查说话人是否有权限对话（多人分离后的版本）

        Args:
            speaker_id: 验证出的说话人ID
            recognized_segments: 识别的说话人片段列表
            audio_file: 原始音频文件路径

        Returns:
            True 表示有权限（是"jarvis"声纹的人）
            False 表示无权限（不是"jarvis"声纹的人）
        """
        # 如果没有激活说话人，无权限
        if self.active_speaker_id is None:
            logger.info("未激活说话人，无权限")
            return False

        # 如果说话人识别失败，无权限
        if speaker_id == "UNKNOWN":
            logger.info("说话人识别失败，无权限")
            return False

        # 验证说话人是否与激活说话人匹配
        if speaker_id == self.active_speaker_id:
            logger.info(f"说话人 {speaker_id} 与激活说话人相同，有权限")
            return True
        else:
            # 如果验证出的说话人不匹配，尝试用声纹直接对比
            for seg in recognized_segments:
                # 跳过无效的时间段
                if seg["start"] == 0.0 and seg["end"] == 0.0:
                    continue
                segment_embedding = self._extract_speaker_embedding(audio_file, seg["start"], seg["end"])
                if segment_embedding:
                    is_same = self._compare_speaker_embeddings(segment_embedding, self.speaker_embedding)
                    if is_same:
                        logger.info(f"说话人 {seg['speaker']} 的声纹与激活说话人相同，有权限")
                        return True

            logger.info(f"说话人 {speaker_id} 与激活说话人 {self.active_speaker_id} 不同，无权限")
            return False


def main():
    """主函数"""
    try:
        assistant = VoiceAssistant()
        assistant.start_listening()
    except KeyboardInterrupt:
        logger.info("程序已退出")
    except Exception as e:
        logger.exception("程序运行出错")


if __name__ == "__main__":
    main()
