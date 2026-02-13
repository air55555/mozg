#!/usr/bin/env python3
"""
Simple Russian voice assistant - works on Windows and Raspberry Pi.
Russian language only. Very simple rule-based chat.
"""

import json
import logging
import os
import platform
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

# Set to 1 or "1" to enable debug logging (verbose comtypes/SAPI messages)
DEBUG_LOG = os.environ.get("ASSISTANT_DEBUG", "").strip().lower() in ("1", "true", "yes")

from replies import get_response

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

# Try to import Windows SAPI directly for better control
if platform.system() == "Windows":
    try:
        import comtypes.client
        SAPI_AVAILABLE = True
    except ImportError:
        SAPI_AVAILABLE = False
        print("WARNING: comtypes not available. Install with: pip install comtypes")
        print("Will use pyttsx3 instead (may have sound issues)")
else:
    SAPI_AVAILABLE = False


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


def has_sound(audio_bytes, threshold=1000):
    """Check if audio contains sound above threshold."""
    # Convert bytes to numpy array
    audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
    # Use RMS (root mean square) for better sound detection
    rms = np.sqrt(np.mean(audio_array**2))
    max_amplitude = np.max(np.abs(audio_array))
    # Sound detected if either RMS or max amplitude exceeds threshold
    return rms > threshold or max_amplitude > threshold * 2


def record_audio(seconds=5, show_message=True):
    """Record audio from microphone."""
    if show_message:
        print("Speak... (Recording)")
    sample_rate = 16000
    recording = sd.rec(int(seconds * sample_rate), samplerate=sample_rate, channels=1, dtype="int16")
    sd.wait()
    return recording.flatten().tobytes(), sample_rate


def transcribe_audio(audio_bytes, sample_rate, recognizer):
    """Convert speech to text."""
    recognizer.AcceptWaveform(audio_bytes)
    result = json.loads(recognizer.FinalResult())
    return result.get("text", "").strip()


def speak_text_windows_sapi(text, voice_id=None):
    """Speak using Windows SAPI directly via comtypes."""
    logger = logging.getLogger(__name__)
    try:
        # Create SAPI SpVoice object
        sapi = comtypes.client.CreateObject("SAPI.SpVoice")
        
        # Find and set Russian voice if voice_id provided
        if voice_id:
            # Get all available voices
            token_source = comtypes.client.CreateObject("SAPI.SpObjectTokenCategory")
            token_source.SetId(r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices", False)
            voices = token_source.EnumerateTokens()
            
            # Extract token ID from voice_id (last part after backslash)
            token_id = voice_id.split('\\')[-1] if '\\' in voice_id else voice_id
            
            # Find matching voice
            voice_found = False
            for i in range(voices.Count):
                voice_token = voices.Item(i)
                voice_id_str = voice_token.Id
                
                # Check if this is the voice we want
                if token_id in voice_id_str or "RU-RU" in voice_id_str or "IRINA" in voice_id_str.upper():
                    sapi.Voice = voice_token
                    logger.info(f"Voice set via SAPI: {voice_token.GetDescription()}")
                    voice_found = True
                    break
            
            if not voice_found:
                logger.warning(f"Russian voice not found via SAPI, using default voice")
        
        # Set rate and volume
        sapi.Rate = 0  # 0 is normal, range -10 to 10
        sapi.Volume = 90  # 0-100
        
        # Speak synchronously (0 = SVSFDefault)
        sapi.Speak(text, 0)
        
    except Exception as e:
        logger.error(f"Windows SAPI error: {e}", exc_info=True)
        raise


def speak_text(text, voice_id=None):
    """Speak text in Russian. Uses Windows SAPI directly if available, otherwise pyttsx3."""
    print(f"Assistant: {text}")
    logger = logging.getLogger(__name__)
    
    # Try Windows SAPI first (more reliable)
    if platform.system() == "Windows" and SAPI_AVAILABLE:
        try:
            speak_text_windows_sapi(text, voice_id=voice_id)
            return
        except Exception as e:
            logger.warning(f"Windows SAPI failed, using pyttsx3: {e}")
    
    # Fallback to pyttsx3
    tts_engine = None
    try:
        tts_engine = pyttsx3.init()
        
        if voice_id:
            tts_engine.setProperty("voice", voice_id)
            current_voice = tts_engine.getProperty("voice")
            logger.info(f"Voice set (pyttsx3): {current_voice}")
        
        tts_engine.setProperty("volume", 0.9)
        tts_engine.setProperty("rate", 150)
        
        # Speak
        tts_engine.say(text)
        tts_engine.runAndWait()
        
    except Exception as e:
        print(f"Error during speech synthesis: {e}")
        logger.error(f"TTS error: {e}", exc_info=True)
    finally:
        if tts_engine:
            try:
                tts_engine.stop()
            except:
                pass
            del tts_engine


def main():
    print("=" * 50)
    print("Simple Russian Voice Assistant")
    print("=" * 50)
    print(f"Platform: {platform.system()}")
    print()
    
    # Load Vosk model
    print("Loading speech recognition model...")
    model_path = get_vosk_model_path()
    model = Model(model_path)
    recognizer = KaldiRecognizer(model, 16000)
    recognizer.SetWords(True)
    print("Model loaded!")
    print()
    
    # Initialize TTS
    print("Initializing text-to-speech...")
    tts = pyttsx3.init()
    
    # Configure TTS for Russian - set voice once and keep it
    voices = tts.getProperty("voices")
    print(f"Available voices: {len(voices)}")
    
    russian_voice_found = False
    selected_voice_id = None
    
    if platform.system() == "Windows":
        # Windows SAPI voices - try to find Russian voice
        for i, voice in enumerate(voices):
            voice_name_lower = voice.name.lower()
            voice_id_lower = voice.id.lower()
            print(f"  Voice {i+1}: {voice.name} (ID: {voice.id})")
            if "russian" in voice_name_lower or "ru" in voice_id_lower or "рус" in voice_name_lower:
                selected_voice_id = voice.id
                tts.setProperty("voice", selected_voice_id)
                print(f"  ✓ Selected Russian voice: {voice.name}")
                russian_voice_found = True
                break
    else:
        # Linux - try to use espeak with Russian
        try:
            selected_voice_id = "ru"
            tts.setProperty("voice", selected_voice_id)
            russian_voice_found = True
            print("  ✓ Selected Russian voice for Linux")
        except:
            pass
    
    if not russian_voice_found:
        print("  ⚠ Russian voice not found, using default voice")
        if voices:
            selected_voice_id = voices[0].id
            print(f"  Using: {voices[0].name}")
    
    # Set TTS properties
    tts.setProperty("rate", 150)  # Speech rate
    tts.setProperty("volume", 0.9)  # Volume
    
    # Setup logging to file
    log_file = Path("assistant.log")
    log_level = logging.DEBUG if DEBUG_LOG else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()  # Also log to console
        ]
    )
    if DEBUG_LOG:
        print("Debug logging is ON (ASSISTANT_DEBUG=1)")
    else:
        # Suppress verbose comtypes debug messages
        logging.getLogger("comtypes").setLevel(logging.WARNING)
    logger = logging.getLogger(__name__)
    logger.info("=" * 50)
    logger.info("Assistant started")
    logger.info(f"Platform: {platform.system()}")
    logger.info(f"Selected voice ID: {selected_voice_id}")
    
    # Test voice output
    print("Testing voice...")
    test_message = "Test"
    logger.info(f"Voice test: {test_message}")
    
    # Use speak_text function to test (same as will be used in main loop)
    speak_text(test_message, voice_id=selected_voice_id)
    logger.info("Voice test completed")
    
    # CRITICAL: Re-initialize voice settings after test
    # pyttsx3 may lose voice settings after runAndWait()
    if selected_voice_id:
        tts.setProperty("voice", selected_voice_id)
        # Verify it's set
        current_voice = tts.getProperty("voice")
        logger.info(f"Voice after test: {current_voice}")
        if current_voice != selected_voice_id:
            logger.warning(f"Voice lost! Re-setting: {selected_voice_id}")
            tts.setProperty("voice", selected_voice_id)
    
    tts.setProperty("rate", 150)
    tts.setProperty("volume", 0.9)
    
    # Final verification before main loop
    if selected_voice_id:
        final_voice = tts.getProperty("voice")
        logger.info(f"Voice before main loop: {final_voice}")
    
    print("Ready!")
    print()

    print("Assistant is continuously listening to microphone.")
    print("Press Ctrl+C to exit.")
    print()

    try:
        while True:
            # Record audio silently (don't print message yet)
            audio_bytes, sample_rate = record_audio(seconds=3, show_message=False)
            
            # Check if there's actual sound
            if not has_sound(audio_bytes):
                # No sound detected, continue listening silently
                # Small delay to avoid CPU overload
                time.sleep(0.1)
                continue
            
            # Sound detected - process it
            # Transcribe
            text = transcribe_audio(audio_bytes, sample_rate, recognizer)

            if not text:
                # Nothing recognized - continue listening
                continue

            print(f"You said: {text}")
            logger.info(f"User: {text}")

            # Get response
            response = get_response(text)

            # Speak response (creates new TTS engine for each call)
            speak_text(response, voice_id=selected_voice_id)
            logger.info(f"Assistant: {response}")
            print()
    except KeyboardInterrupt:
        print("\nGoodbye!")
        logger.info("Assistant stopped by user")
    except Exception as e:
        print(f"Error: {e}")
        print("Please try again.")
        logger.error(f"Error: {e}", exc_info=True)


if __name__ == "__main__":
    main()
