# blipModel.py
from transformers import BlipProcessor, BlipForConditionalGeneration
from PIL import Image
import torch, cv2, numpy as np, pyttsx3, threading

def speak_now(text):
    """Speak text asynchronously using pyttsx3."""
    def _speak():
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 150)
            engine.setProperty("volume", 1.0)
            voices = engine.getProperty("voices")
            if len(voices) > 1:
                engine.setProperty("voice", voices[1].id)
            engine.say(text)
            engine.runAndWait()
            engine.stop()
        except Exception as e:
            print("[BLIP] Speech error:", e)
    threading.Thread(target=_speak, daemon=True).start()

def run_blip_once(shared):
    print("[BLIP] Loading model...")
    device = "cuda" if torch.cuda.is_available() else "cpu"
    processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
    model_blip = BlipForConditionalGeneration.from_pretrained(
        "Salesforce/blip-image-captioning-base",
        torch_dtype=torch.float16 if device == "cuda" else None
    ).to(device)

    # Get latest YOLO frame
    img_bytes = shared.get("latest_frame", None)
    if img_bytes is None:
        print("[BLIP] No frame available from YOLO yet.")
        speak_now("Sorry, I could not access the camera frame.")
        return

    arr = np.frombuffer(img_bytes, np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        print("[BLIP] Frame decode failed.")
        speak_now("Sorry, frame decoding failed.")
        return

    # Generate caption
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(rgb)
    inputs = processor(pil_img, return_tensors="pt").to(device)
    out = model_blip.generate(**inputs, max_new_tokens=70)
    caption = processor.decode(out[0], skip_special_tokens=True)
    caption = caption.replace("_", " ").strip().capitalize()

    shared["blip_result"] = caption
    print(f"[BLIP] Caption: {caption}")

    # Speak the result
    speak_now(f"I can see {caption}")

