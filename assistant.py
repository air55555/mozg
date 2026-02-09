#!/usr/bin/env python3
"""
Simple Russian voice assistant - works on Windows and Raspberry Pi.
Russian language only. Very simple rule-based chat.
"""

import json
import platform
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

try:
    import sounddevice as sd
    import numpy as np
except ImportError:
    print("ERROR: Install sounddevice and numpy: pip install sounddevice numpy")
    sys.exit(1)

try:
    from vosk import KaldiRecognizer, Model
except ImportError:
    print("ERROR: Install vosk: pip install vosk")
    sys.exit(1)

try:
    import pyttsx3
except ImportError:
    print("ERROR: Install pyttsx3: pip install pyttsx3")
    sys.exit(1)


# Simple Russian chat responses
RESPONSES = {
    "привет": [
        "Привет! Как дела?",
        "Здравствуй! Чем могу помочь?",
    ],
    "как дела": [
        "У меня всё отлично!",
        "Всё хорошо, спасибо!",
    ],
    "анекдот": [
        "Почему программисты не любят природу? Там слишком много багов.",
        "Что говорит один процесс другому? Давай синхронизируемся!",
    ],
    "время": [
        f"Сейчас {time.strftime('%H:%M')}.",
    ],
}

FALLBACKS = [
    "Интересно! Расскажи ещё.",
    "Понятно. Что ещё?",
    "Хорошо, продолжай.",
]


def get_vosk_model_path():
    """Find Vosk Russian model."""
    possible_paths = [
        Path("models/vosk/ru"),
        Path("models/vosk-model-small-ru-0.22"),
        Path.home() / "vosk-model-small-ru-0.22",
    ]
    for path in possible_paths:
        if path.exists() and (path / "am").exists():
            return str(path)
    print("ERROR: Vosk Russian model not found!")
    print("Download from: https://alphacephei.com/vosk/models")
    print("Extract to: models/vosk/ru")
    sys.exit(1)


def record_audio(seconds=5):
    """Record audio from microphone."""
    print("Говорите... (Recording)")
    sample_rate = 16000
    recording = sd.rec(int(seconds * sample_rate), samplerate=sample_rate, channels=1, dtype="int16")
    sd.wait()
    return recording.flatten().tobytes(), sample_rate


def transcribe_audio(audio_bytes, sample_rate, recognizer):
    """Convert speech to text."""
    recognizer.AcceptWaveform(audio_bytes)
    result = json.loads(recognizer.FinalResult())
    return result.get("text", "").strip()


def get_response(text):
    """Get Russian response based on input."""
    text_lower = text.lower()
    
    # Check keywords
    for keyword, responses in RESPONSES.items():
        if keyword in text_lower:
            return random.choice(responses)
    
    # Fallback
    return random.choice(FALLBACKS)


def speak_text(text, tts_engine):
    """Speak text in Russian."""
    print(f"Ассистент: {text}")
    
    # Try to set Russian voice if available
    voices = tts_engine.getProperty("voices")
    for voice in voices:
        if "russian" in voice.name.lower() or "ru" in voice.id.lower():
            tts_engine.setProperty("voice", voice.id)
            break
    
    tts_engine.say(text)
    tts_engine.runAndWait()


def main():
    print("=" * 50)
    print("Простой русский голосовой ассистент")
    print("Simple Russian Voice Assistant")
    print("=" * 50)
    print(f"Platform: {platform.system()}")
    print()
    
    # Load Vosk model
    print("Загрузка модели распознавания речи...")
    model_path = get_vosk_model_path()
    model = Model(model_path)
    recognizer = KaldiRecognizer(model, 16000)
    recognizer.SetWords(True)
    print("Модель загружена!")
    print()
    
    # Initialize TTS
    print("Инициализация синтеза речи...")
    tts = pyttsx3.init()
    
    # Configure TTS for Russian
    if platform.system() == "Windows":
        # Windows SAPI voices
        voices = tts.getProperty("voices")
        for voice in voices:
            if "russian" in voice.name.lower() or "ru" in voice.id.lower():
                tts.setProperty("voice", voice.id)
                break
    else:
        # Linux - try to use espeak with Russian
        try:
            tts.setProperty("voice", "ru")
        except:
            pass
    
    tts.setProperty("rate", 150)  # Speech rate
    tts.setProperty("volume", 0.9)  # Volume
    print("Готово!")
    print()
    
    print("Команды:")
    print("  Enter - записать и ответить")
    print("  q - выход")
    print()
    
    while True:
        try:
            user_input = input("[Enter=запись / q=выход] > ").strip().lower()
            
            if user_input == "q":
                print("До свидания!")
                break
            
            # Record audio
            audio_bytes, sample_rate = record_audio(seconds=5)
            
            # Transcribe
            text = transcribe_audio(audio_bytes, sample_rate, recognizer)
            
            if not text:
                print("Не удалось распознать речь. Попробуйте ещё раз.")
                continue
            
            print(f"Вы сказали: {text}")
            
            # Get response
            response = get_response(text)
            
            # Speak response
            speak_text(response, tts)
            print()
            
        except KeyboardInterrupt:
            print("\nДо свидания!")
            break
        except Exception as e:
            print(f"Ошибка: {e}")
            print("Попробуйте ещё раз.")


if __name__ == "__main__":
    main()
