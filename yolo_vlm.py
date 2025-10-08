from ultralytics import YOLO
import cv2, time, pyttsx3, threading
from collections import Counter, defaultdict
from transformers import BlipProcessor, BlipForConditionalGeneration
from PIL import Image
import torch
import numpy as np

# ---------------- Setup ----------------
print("Loading YOLOv8 model...")
model = YOLO("yolov8n.pt")  # or 'yolov8s.pt' for higher accuracy

print("Loading BLIP (Vision-Language Model)...")
device = "cuda" if torch.cuda.is_available() else "cpu"
processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
model_blip = BlipForConditionalGeneration.from_pretrained(
    "Salesforce/blip-image-captioning-base",
    torch_dtype=torch.float16 if device == "cuda" else None
).to(device)

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Cannot access the webcam.")
    exit(1)

print(" Webcam connected.")
print("Press 'A' for region detection, 'S' for BLIP caption, 'Q' to quit.")
prev_time = 0


# ---------------- Helper Functions ----------------
def normalize_frame(frame):
    """Convert frame to pure contiguous np.ndarray for YOLO compatibility."""
    if hasattr(frame, "get"):  # handle cv2.UMat
        frame = frame.get()
    frame = np.array(frame, dtype=np.uint8, copy=True, order="C")  # contiguous C-array
    return frame


def get_zone(x1, x2, frame_w):
    """Classify bounding box as Left / Center / Right."""
    cx = (x1 + x2) / 2
    if cx < frame_w / 3:
        return "Left"
    elif cx < 2 * frame_w / 3:
        return "Center"
    else:
        return "Right"


def describe_zone(zone_data):
    """Summarize detected objects in a region."""
    if not zone_data:
        return "nothing"
    return ", ".join([f"{v} {k}{'s' if v > 1 else ''}" for k, v in zone_data.items()])


def build_sentence(left, center, right):
    """Create readable voice description with movement advice."""
    text = f"I can see on the left: {left}. In the center: {center}. On the right: {right}."

    # Movement advice
    if left == center == right == "nothing":
        text += " The area is completely clear. You may move forward safely."
    elif center == "nothing" and (left != "nothing" or right != "nothing"):
        text += " The center path is open. You can move straight ahead."
    elif left == "nothing" and right != "nothing":
        text += " The left side is clear if you need to move that way."
    elif right == "nothing" and left != "nothing":
        text += " The right side looks clear and safe to move."
    elif center != "nothing" and left == right == "nothing":
        text += " The left and right sides are clear, but something is ahead."
    elif center != "nothing" and left == "nothing":
        text += " You can move slightly to the left to avoid obstacles."
    elif center != "nothing" and right == "nothing":
        text += " You can move slightly to the right to avoid obstacles."
    else:
        text += " All areas appear occupied. Please stop or proceed with caution."

    return text


def speak_now(text):
    """Reliable TTS output using a background thread."""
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
            print("Speech error:", e)
    threading.Thread(target=_speak, daemon=True).start()


# ---------------- Main Loop ----------------
while True:
    ret, frame = cap.read()
    if not ret:
        break

    # normalize for macOS / Jetson compatibility
    frame = normalize_frame(frame)
    frame_h, frame_w = frame.shape[:2]

    # YOLO inference (avoid predict_cli path)
    results = model([frame], imgsz=640, conf=0.5, device=device, verbose=False)
    annotated = results[0].plot()

    # Draw dividing lines
    one_third = frame_w // 3
    cv2.line(annotated, (one_third, 0), (one_third, frame_h), (255, 0, 0), 2)
    cv2.line(annotated, (2 * one_third, 0), (2 * one_third, frame_h), (255, 0, 0), 2)
    cv2.putText(annotated, "LEFT", (one_third // 4, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)
    cv2.putText(annotated, "CENTER", (one_third + 60, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)
    cv2.putText(annotated, "RIGHT", (2*one_third + 80, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 2)

    # Count detections by region
    zone_counts = defaultdict(Counter)
    boxes = results[0].boxes
    if boxes is not None and len(boxes) > 0:
        for box, cls_id, conf in zip(boxes.xyxy, boxes.cls, boxes.conf):
            x1, y1, x2, y2 = map(int, box.tolist())
            name = model.names[int(cls_id)]
            zone = get_zone(x1, x2, frame_w)
            zone_counts[zone][name] += 1

    left_desc = describe_zone(zone_counts["Left"])
    center_desc = describe_zone(zone_counts["Center"])
    right_desc = describe_zone(zone_counts["Right"])

    summary = f"Left: {left_desc} | Center: {center_desc} | Right: {right_desc}"
    cv2.putText(annotated, summary, (10, frame_h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,255), 2)

    # FPS Display
    curr_time = time.time()
    fps = 1 / (curr_time - prev_time) if prev_time else 0
    prev_time = curr_time
    cv2.putText(annotated, f"FPS: {fps:.2f}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)

    cv2.imshow("YOLOv8 + BLIP Navigation", annotated)
    key = cv2.waitKey(1) & 0xFF

    # --- Key Controls ---
    if key == ord('q') or key == 27:
        break

    elif key == ord('a'):
        sentence = build_sentence(left_desc, center_desc, right_desc)
        print(f"\n {sentence}")
        speak_now(sentence)

    elif key == ord('s'):
        try:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb)
            inputs = processor(img, return_tensors="pt").to(device)
            out = model_blip.generate(**inputs, max_new_tokens=70)
            caption = processor.decode(out[0], skip_special_tokens=True)
            caption = caption.replace("_", " ").strip().capitalize()
            print("BLIP Caption:", caption)
            speak_now(f"I can see {caption}")
        except Exception as e:
            print("BLIP error:", e)
            speak_now("Sorry, BLIP captioning failed.")

cap.release()
cv2.destroyAllWindows()
print(" Finished.")
