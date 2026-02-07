"""
Voice Assistant - Local Speech Recognition AI
基于 fast-whisper + Ollama + Microsoft Edge TTS + Porcupine 的语音助手

Author: Your Name
Version: 4.0.0
License: MIT
"""

__version__ = "4.0.0"
__author__ = "Your Name"

from voice_assistant.core.config import Config, ASSISTANT_CONFIG
from voice_assistant.core.recorder import AudioRecorder
from voice_assistant.core.recognizer import SpeechRecognizer
from voice_assistant.core.llm_client import OllamaClient
from voice_assistant.core.tts_engine import TTSEngine
from voice_assistant.core.assistant import VoiceAssistant
from voice_assistant.core.speaker_recognizer import SpeakerRecognizer
from voice_assistant.core.porcupine_wake_word import PorcupineWakeWord
from voice_assistant.utils.logger import get_logger

__all__ = [
    "Config",
    "ASSISTANT_CONFIG",
    "AudioRecorder",
    "SpeechRecognizer",
    "OllamaClient",
    "TTSEngine",
    "VoiceAssistant",
    "SpeakerRecognizer",
    "PorcupineWakeWord",
    "get_logger",
]
