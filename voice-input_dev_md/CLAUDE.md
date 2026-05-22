# Voice Input — Claude Code Maintenance Guide

## What this project is

A Windows background tool that lets the user dictate text into any application using a push-to-talk hotkey. It runs as a system tray icon, transcribes speech locally using OpenAI Whisper, and types the result at the cursor via clipboard paste.

The user is a Spanish/English bilingual developer who uses this tool while working in Claude Code and other dev tools.

## File structure

```
C:\Users\Aldo\Projects\voice-input\
    voice_input.py      # Main script — the entire application
    requirements.txt    # pip dependencies
    start.bat           # Launcher — calls pythonw with the conda env directly
```

## How to run

**For development/testing** (shows errors in terminal):
```
conda activate voice-input
python voice_input.py
```

**For normal use** (silent background process):
```
start.bat
```
or double-click `start.bat`. It calls `pythonw` directly using the conda env path so no manual activation is needed.

**Auto-start on Windows boot**: a shortcut to `start.bat` lives in the Windows Startup folder (`shell:startup`).

## Conda environment

- Name: `voice-input`
- Python: 3.11
- Location: `C:\Users\Aldo\anaconda3\envs\voice-input\`

Recreate from scratch:
```
conda create -n voice-input python=3.11
conda activate voice-input
pip install -r requirements.txt
pip install nvidia-cublas-cu12 nvidia-cudnn-cu12
```

**Important**: the NVIDIA CUDA packages (`nvidia-cublas-cu12`, `nvidia-cudnn-cu12`) must be installed via **pip**, not conda. Conda installs CUDA 10 for this env which is incompatible with faster-whisper.

## Hardware

- GPU: NVIDIA GeForce RTX 3060 (laptop), 6GB VRAM
- The model runs on CUDA (`device="cuda"`, `compute_type="float16"`)
- VRAM usage: ~1GB for the `small` model

## Key design decisions

### CUDA DLL loading (critical — do not remove)
The block at the top of `voice_input.py` adds pip-installed NVIDIA package directories to `PATH` before any imports:

```python
if sys.platform == "win32":
    import site
    for pkg_dir in site.getsitepackages():
        nvidia_dir = os.path.join(pkg_dir, "nvidia")
        if os.path.exists(nvidia_dir):
            for subdir in os.listdir(nvidia_dir):
                bin_dir = os.path.join(nvidia_dir, subdir, "bin")
                if os.path.exists(bin_dir):
                    os.environ["PATH"] = bin_dir + os.pathsep + os.environ["PATH"]
```

This is necessary because Windows cannot find `cublas64_12.dll` at runtime without it. `os.add_dll_directory()` was tried and does not work for CTranslate2's DLL loading mechanism. `PATH` modification is the only approach that works.

### Clipboard paste instead of typewrite
Text is injected via clipboard (`pyperclip` + `Ctrl+V`) instead of `pyautogui.typewrite()`. This correctly handles all characters including Spanish accented letters (á, é, í, ó, ú, ñ), symbols, and brackets. The original clipboard content is restored 0.5s after paste.

### Lazy model loading
`faster_whisper.WhisperModel` is imported and instantiated inside `load_model()`, which runs in a background thread. This lets the tray icon appear immediately while the model loads (~3-5 seconds on first run after download, ~1-2s on subsequent runs).

### Hotkey
`keyboard.Key.alt_gr` — the user's keyboard (Latin American layout) reports the right Alt key as `alt_gr`, not `alt_r`. Do not change to `alt_r`.

### Whisper model
- Model: `small` (multilingual, ~480MB, downloaded once to `~/.cache/huggingface/`)
- Language: `None` (auto-detect) — supports Spanish and English in the same session
- `base.en` was tried but accuracy for Spanish was unacceptable

## Tray icon states

| Color  | Meaning                        |
|--------|--------------------------------|
| Gray   | Loading Whisper model          |
| Green  | Ready — hold Alt Gr to speak   |
| Red    | Recording                      |
| Yellow | Paused via tray menu           |

## Tray menu

- **Pause / Resume**: toggles hotkey on/off without quitting
- **Quit**: stops the tray icon and exits

## Threading model

- Main thread: runs `pystray` (required — pystray must own the main thread on Windows)
- Thread 1: loads the Whisper model on startup
- Thread 2: runs the `pynput` keyboard listener (start + join, not just join)
- Thread per recording: `start_recording()` blocks while the hotkey is held
- Thread per transcription: `stop_and_transcribe()` runs after hotkey release

## Common issues and fixes

### `ModuleNotFoundError: No module named 'faster_whisper'`
The conda env is not active or the wrong Python is running.
```
conda activate voice-input
where python   # should show anaconda3\envs\voice-input\python.exe
```

### `RuntimeError: Library cublas64_12.dll is not found`
The CUDA PATH block at the top of the script is missing or broken. Verify:
1. `nvidia-cublas-cu12` is installed via pip (not conda)
2. The PATH block is at the very top of the file, before all other imports
3. `dir C:\Users\Aldo\anaconda3\envs\voice-input\Lib\site-packages\nvidia\cublas\bin\` shows `cublas64_12.dll`

### `RuntimeError: cannot join thread before it is started`
The keyboard listener must call `.start()` before `.join()`. The correct pattern:
```python
listener = keyboard.Listener(on_press=on_press, on_release=on_release)
listener.start()
listener.join()
```

### `TypeError: missing 1 required positional argument: 'item'`
The pystray dynamic menu label lambda takes one argument (`item`), not two. Use `lambda item: ...`.

### Hotkey not working
Run `detect_key.py` to see what key code pynput reports for the desired key, then update `HOTKEY` in `voice_input.py`.

## Upgrading the model

To improve accuracy at the cost of speed/VRAM, change the model name in `load_model()`:

| Model    | VRAM  | Speed (GPU) | Accuracy |
|----------|-------|-------------|----------|
| `small`  | ~1GB  | <1s         | Good     |
| `medium` | ~2GB  | ~1-2s       | Better   |
| `large-v3` | ~4GB | ~2-3s     | Best     |

The RTX 3060 (6GB) can comfortably run up to `large-v3`.
