from transformers import BlipProcessor, BlipForConditionalGeneration
from PIL import Image
import torch, cv2, numpy as np, pyttsx3, threading, os

# ============================================================
# ⚙️  Load BLIP model only once (global)
# ============================================================
print("[BLIP] Initializing BLIP model...")

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"[BLIP] Using device: {device}")

try:
    # Try local cache first (avoid downloading repeatedly)
    processor = BlipProcessor.from_pretrained(
        "Salesforce/blip-image-captioning-base",
        local_files_only=True
    )
    model_blip = BlipForConditionalGeneration.from_pretrained(
        "Salesforce/blip-image-captioning-base",
        torch_dtype=torch.float16 if device == "cuda" else None,
        local_files_only=True
    ).to(device)
    print("[BLIP] Loaded model from local cache.")
except Exception as e:
    print(f"[BLIP] Local cache not found or failed: {e}")
    print("[BLIP] Downloading model from Hugging Face hub (first run only)...")
    processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
    model_blip = BlipForConditionalGeneration.from_pretrained(
        "Salesforce/blip-image-captioning-base",
        torch_dtype=torch.float16 if device == "cuda" else None
    ).to(device)
    print("[BLIP] Model downloaded successfully and cached.")

# ============================================================
# 🗣️  Speech Function
# ============================================================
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

# ============================================================
# 🧩  BLIP Caption Function
# ============================================================
def run_blip_once(shared):
    """
    Run BLIP captioning once using the latest frame shared from YOLO.
    """
    print("[BLIP] Trigger received → running image caption generation...")
    shared["blip_result"] = "Processing caption..."

    # --- Get latest frame from shared memory ---
    img_bytes = shared.get("latest_frame", None)
    if img_bytes is None:
        print("[BLIP] No frame available from YOLO yet.")
        shared["blip_result"] = "No frame available"
        speak_now("Sorry, I could not access the camera frame.")
        return

    # --- Decode frame bytes ---
    try:
        arr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError("Frame decoding failed")
    except Exception as e:
        print("[BLIP] Error decoding frame:", e)
        shared["blip_result"] = "Frame decode failed"
        speak_now("Sorry, frame decoding failed.")
        return

    # --- Generate caption ---
    try:
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(rgb)
        inputs = processor(pil_img, return_tensors="pt").to(device)
        out = model_blip.generate(**inputs, max_new_tokens=70)
        caption = processor.decode(out[0], skip_special_tokens=True)
        caption = caption.replace("_", " ").strip().capitalize()

        if not caption:
            caption = "No objects detected."

        shared["blip_result"] = caption
        print(f"[BLIP] Caption: {caption}")
        speak_now(f"I can see {caption}")

    except Exception as e:
        print("[BLIP] Caption generation error:", e)
        shared["blip_result"] = "BLIP error"
        speak_now("Sorry, I could not describe the scene.")

