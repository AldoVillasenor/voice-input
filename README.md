# Voice Input

A Windows background tool that lets you dictate text into any application using a push-to-talk hotkey. Speech is transcribed locally using OpenAI Whisper — no internet connection or API key required.

## Features

- Works in any window (terminal, VS Code, browser, etc.)
- Supports English and Spanish with automatic language detection
- Runs silently as a system tray icon
- GPU-accelerated transcription (NVIDIA CUDA)
- Injects text via clipboard, so all characters work correctly

## Requirements

- Windows 10/11
- [Anaconda](https://www.anaconda.com/download) or [Miniconda](https://docs.conda.io/en/latest/miniconda.html)
- NVIDIA GPU with CUDA support (optional but recommended)

## Installation

**1. Clone the repository**
```
git clone <repo-url>
cd voice-input
```

**2. Create the conda environment**
```
conda create -n voice-input python=3.11
conda activate voice-input
```

**3. Install dependencies**
```
pip install -r requirements.txt
```

**4. Install CUDA libraries (skip if no NVIDIA GPU)**
```
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
```

> The Whisper model (~480MB) downloads automatically on first run.

## Usage

**Run for testing** — errors print to the terminal:
```
conda activate voice-input
python voice_input.py
```

**Run in the background** — no terminal window:
```
start.bat
```

Once running, a circle appears in the system tray (bottom-right of taskbar):

| Color | Status |
|-------|--------|
| Gray | Loading model |
| Green | Ready |
| Red | Recording |
| Yellow | Paused |

**Hold Right Alt** to record, **release** to transcribe. The text is typed at your cursor.

Right-click the tray icon to **Pause/Resume** or **Quit**.

## Auto-start with Windows

1. Press `Win+R`, type `shell:startup`, press Enter
2. Copy `start.bat` into the folder that opens

The tool will start silently every time Windows boots.

## Configuration

All configuration is at the top of `voice_input.py`:

### Change the hotkey
```python
HOTKEY = keyboard.Key.alt_gr
```
Run `detect_key.py` to find the name of any key on your keyboard:
```
python detect_key.py
```

### Change the Whisper model
```python
model = WhisperModel("small", device="cuda", compute_type="float16")
```

| Model | VRAM | Speed | Accuracy |
|-------|------|-------|----------|
| `small` | ~1GB | <1s | Good |
| `medium` | ~2GB | ~1-2s | Better |
| `large-v3` | ~4GB | ~2-3s | Best |

Use `device="cpu"` and `compute_type="int8"` if you don't have an NVIDIA GPU.

### Change the language
```python
segments, _ = model.transcribe(audio, beam_size=5, language=None)
```
Set `language=None` for auto-detection, `"en"` for English only, `"es"` for Spanish only.

## Troubleshooting

**Hotkey not working** — run `detect_key.py` to find your key's name and update `HOTKEY`.

**Bad transcription accuracy** — upgrade to the `medium` or `large-v3` model.

**CUDA errors** — make sure `nvidia-cublas-cu12` and `nvidia-cudnn-cu12` are installed via pip (not conda), then restart the script.

**Text not appearing** — click into a text field first so the clipboard paste has somewhere to land.
