## Simple Russian Voice Assistant

A minimal Russian-only voice assistant that works on **Windows** and **Raspberry Pi**.  
Very simple rule-based chat, offline operation, no complex setup.

### Features
- Press Enter to record, speak in Russian
- Speech recognition with Vosk (Russian model)
- Simple rule-based responses in Russian
- Text-to-speech with pyttsx3 (works on Windows and Linux)
- No internet connection required after setup

### Requirements
- Python 3.9 or newer
- Windows 10/11 or Raspberry Pi OS (32-bit or 64-bit)
- Microphone and speakers/headphones

### Installation

#### 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

#### 2. Download Vosk Russian Model

Download the small Russian model from [Vosk Models](https://alphacephei.com/vosk/models):

```bash
# Create models directory
mkdir -p models/vosk

# Download and extract (Linux/Mac)
cd models/vosk
wget https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip
unzip vosk-model-small-ru-0.22.zip
mv vosk-model-small-ru-0.22 ru
cd ../..
```

**Windows**: Download the ZIP file manually, extract it, and rename the folder to `ru`, then place it in `models/vosk/`

#### 3. Run

```bash
python assistant.py
```

### Usage

- The assistant continuously listens to your microphone
- Speak in Russian when you want to interact
- The assistant will transcribe your speech and respond
- Press **Ctrl+C** to quit

### How It Works

1. **Speech Recognition**: Uses Vosk with Russian model (`vosk-model-small-ru-0.22`)
2. **Chat Logic**: Simple keyword matching:
   - "привет" → greeting responses
   - "как дела" → status responses  
   - "анекдот" → joke responses
   - "время" → current time
   - Other → fallback responses
3. **Text-to-Speech**: Uses pyttsx3:
   - Windows: Uses SAPI voices (install Russian language pack for best results)
   - Linux/Raspberry Pi: Uses espeak or festival (may need `sudo apt install espeak espeak-data`)

### Customizing Responses

Edit the `RESPONSES` dictionary in `replies.py`:

```python
RESPONSES = {
    "ваше_слово": [
        "Ответ 1",
        "Ответ 2",
    ],
}

# Or add to FALLBACKS for random responses
FALLBACKS = [
    "Your fallback response here",
]
```

### Tuning voices

You can tune speech **rate**, **volume**, and **voice** via environment variables or by editing constants at the top of `assistant.py`.

| Variable | Default | Description |
|----------|---------|-------------|
| `ASSISTANT_TTS_RATE` | `150` | Speech rate (words per minute). Lower = slower (e.g. `100`), higher = faster (e.g. `200`). |
| `ASSISTANT_TTS_VOLUME` | `0.9` | Volume from `0.0` to `1.0`. |
| `ASSISTANT_TTS_VOICE` | *(auto)* | Force a specific voice ID. Auto normally picks a Russian voice. |
| `ASSISTANT_USE_PYTTSX3` | *(off)* | Set to `1` to use pyttsx3 instead of Windows SAPI on Windows (for testing or if SAPI has issues). |

**Examples**

- Slower speech: `ASSISTANT_TTS_RATE=100 python assistant.py`
- Quieter: `ASSISTANT_TTS_VOLUME=0.6 python assistant.py`
- Use a specific voice (set to the voice ID printed at startup):  
  `ASSISTANT_TTS_VOICE="HKEY_LOCAL_MACHINE\...\TTS_MS_RU-RU_IRINA_11.0" python assistant.py`  
  On Linux/Raspberry Pi you can try `ASSISTANT_TTS_VOICE=ru` or another voice ID from the list.
- Force pyttsx3 on Windows: `ASSISTANT_USE_PYTTSX3=1 python assistant.py`

**In code**  
Edit at the top of `assistant.py`: `TTS_RATE`, `TTS_VOLUME`, and optionally `TTS_VOICE_ID`.

### Logging

The assistant logs all interactions to `assistant.log` with timestamps.

**Default logging level:** INFO (shows user input, assistant responses, and important events)

**Enable debug logging** (verbose comtypes/SAPI messages):
- Windows (cmd): `set ASSISTANT_DEBUG=1 && python assistant.py`
- Windows (PowerShell): `$env:ASSISTANT_DEBUG=1; python assistant.py`
- Linux/macOS: `ASSISTANT_DEBUG=1 python assistant.py`

Debug logging includes detailed Windows SAPI/COM messages which can help troubleshoot TTS issues.

### Troubleshooting

**Windows:**
- If no Russian voice: Install Russian language pack in Windows Settings
- Microphone not working: Check Windows Sound Settings
- No sound output: Install `comtypes` for better TTS: `pip install comtypes`
- Enable debug logging to see detailed TTS voice setup messages

**Raspberry Pi:**
- Install audio libraries: `sudo apt install portaudio19-dev python3-pyaudio`
- For better TTS: `sudo apt install espeak espeak-data`
- Test microphone: `arecord -l` to list devices

**Both platforms:**
- Model not found: Make sure `models/vosk/ru` contains the Vosk model files
- Audio errors: Check microphone permissions and default audio device
- Check `assistant.log` for detailed error messages

### File Structure

```
assistant.py          # Main script
replies.py            # Response dictionary and logic
requirements.txt      # Python dependencies
README.md            # This file
assistant.log         # Log file (created automatically)
models/
  vosk/
    ru/              # Vosk Russian model (download separately)
```

### License

MIT License - feel free to modify and use as needed.
