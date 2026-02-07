"""
Voice Assistant Core Package
核心功能模块
"""

from voice_assistant.core.config import Config
from voice_assistant.core.recorder import AudioRecorder
from voice_assistant.core.recognizer import SpeechRecognizer
from voice_assistant.core.llm_client import OllamaClient
from voice_assistant.core.tts_engine import TTSEngine
from voice_assistant.core.assistant import VoiceAssistant
from voice_assistant.core.speaker_recognizer import SpeakerRecognizer

__all__ = [
    "Config",
    "AudioRecorder",
    "SpeechRecognizer",
    "OllamaClient",
    "TTSEngine",
    "VoiceAssistant",
    "SpeakerRecognizer",
]
