from pynput import keyboard

print("Press any key to see its name. Press Ctrl+C to quit.\n")

def on_press(key):
    print(f"Key pressed: {key}")

def on_release(key):
    print(f"Key released: {key}")

with keyboard.Listener(on_press=on_press, on_release=on_release) as listener:
    listener.join()
