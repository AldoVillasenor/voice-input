import sys
import os
import threading

# Make pip-installed NVIDIA CUDA DLLs discoverable on Windows via PATH.
if sys.platform == "win32":
    import site
    for pkg_dir in site.getsitepackages():
        nvidia_dir = os.path.join(pkg_dir, "nvidia")
        if os.path.exists(nvidia_dir):
            for subdir in os.listdir(nvidia_dir):
                bin_dir = os.path.join(nvidia_dir, subdir, "bin")
                if os.path.exists(bin_dir):
                    os.environ["PATH"] = bin_dir + os.pathsep + os.environ["PATH"]
import numpy as np
import sounddevice as sd
import pyautogui
import pyperclip
from pynput import keyboard
from PIL import Image, ImageDraw
import pystray

SAMPLE_RATE = 16000
HOTKEY = keyboard.Key.alt_gr

recording = False
paused = False
audio_chunks = []
tray_icon = None
model = None


# --- Icons ---

def make_icon(color):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, 60, 60], fill=color)
    return img

ICON_LOADING   = make_icon("#888888")   # gray   - loading model
ICON_IDLE      = make_icon("#22cc44")   # green  - ready
ICON_RECORDING = make_icon("#ee2222")   # red    - recording
ICON_PAUSED    = make_icon("#ccaa00")   # yellow - paused


# --- Tray helpers ---

def set_tray(icon_img, title):
    if tray_icon:
        tray_icon.icon = icon_img
        tray_icon.title = title


# --- Model loading (runs in background so tray appears instantly) ---

def load_model():
    global model
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cuda", compute_type="float16")
    set_tray(ICON_IDLE, "Voice Input — Ready (Hold F9)")


# --- Recording & transcription ---

def start_recording():
    global recording, audio_chunks
    audio_chunks = []
    recording = True
    set_tray(ICON_RECORDING, "Voice Input — Recording...")

    def callback(indata, frames, time, status):
        if recording:
            audio_chunks.append(indata.copy())

    with sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                        dtype="float32", callback=callback):
        while recording:
            sd.sleep(50)


def stop_and_transcribe():
    global recording
    recording = False
    set_tray(ICON_IDLE, "Voice Input — Transcribing...")

    if not audio_chunks or model is None:
        set_tray(ICON_IDLE, "Voice Input — Ready (Hold F9)")
        return

    audio = np.concatenate(audio_chunks, axis=0).flatten()
    segments, _ = model.transcribe(audio, beam_size=5, language=None)
    text = " ".join(seg.text.strip() for seg in segments).strip()

    if text:
        # Clipboard paste handles all characters (symbols, accents, etc.)
        prev = pyperclip.paste()
        pyperclip.copy(text)
        pyautogui.hotkey("ctrl", "v")
        # Restore clipboard after paste completes
        threading.Timer(0.5, lambda: pyperclip.copy(prev)).start()

    set_tray(ICON_IDLE, "Voice Input — Ready (Hold F9)")


# --- Hotkey listener ---

record_thread = None

def on_press(key):
    global record_thread
    if paused or model is None:
        return
    if key == HOTKEY and not recording:
        record_thread = threading.Thread(target=start_recording, daemon=True)
        record_thread.start()

def on_release(key):
    if paused or model is None:
        return
    if key == HOTKEY and recording:
        threading.Thread(target=stop_and_transcribe, daemon=True).start()


# --- Tray menu actions ---

def toggle_pause(icon, item):
    global paused
    paused = not paused
    if paused:
        set_tray(ICON_PAUSED, "Voice Input — Paused")
    else:
        set_tray(ICON_IDLE, "Voice Input — Ready (Hold F9)")

def quit_app(icon, item):
    icon.stop()
    sys.exit(0)


# --- Entry point ---

def main():
    global tray_icon

    menu = pystray.Menu(
        pystray.MenuItem(
            lambda item: "Resume" if paused else "Pause",
            toggle_pause
        ),
        pystray.MenuItem("Quit", quit_app),
    )

    tray_icon = pystray.Icon(
        "VoiceInput",
        ICON_LOADING,
        "Voice Input — Loading model...",
        menu,
    )

    # Load model in background so tray appears immediately
    threading.Thread(target=load_model, daemon=True).start()

    # Start global hotkey listener
    def run_listener():
        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.start()
        listener.join()

    threading.Thread(target=run_listener, daemon=True).start()

    tray_icon.run()


if __name__ == "__main__":
    main()
