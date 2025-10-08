# eventListener.py
from pynput import keyboard

class KeyCapture:
    def __init__(self, shared):
        self.shared = shared

    def onPress(self, k):
        try:
            key_value = k.char
        except AttributeError:
            key_value = str(k)

        print(f"Key pressed: {key_value}")
        self.shared["key"] = key_value   # update shared dict live

    def onRelease(self, k):
        if k == keyboard.Key.esc:
            print("Closing listener!")
            return False  # Stop listener

def start_listener(shared):
    capture = KeyCapture(shared)
    with keyboard.Listener(on_press=capture.onPress, on_release=capture.onRelease) as listener:
        listener.join()
