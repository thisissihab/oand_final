from ultralytics import YOLO
import cv2, time, torch
from collections import Counter, defaultdict
import numpy as np

def get_zone(x1, x2, frame_w):
    cx = (x1 + x2) / 2
    if cx < frame_w / 3:
        return "Left"
    elif cx < 2 * frame_w / 3:
        return "Center"
    else:
        return "Right"

def describe_zone(zone_data):
    if not zone_data:
        return "nothing"
    return ", ".join([f"{v} {k}{'s' if v > 1 else ''}" for k, v in zone_data.items()])

def start_detection(shared, frame_queue):
    print("[Detector] Loading YOLOv8 model...")
    model = YOLO("yolov8n.pt")
    device = "cuda" if torch.cuda.is_available() else "cpu"

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[Detector] Cannot access webcam.")
        return
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    prev_time = 0
    shared["detection_summary"] = "No detection yet"
    shared["latest_frame"] = None  # <-- for BLIP access

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        # Save the raw frame (as bytes)
        _, jpeg_buf = cv2.imencode(".jpg", frame)
        shared["latest_frame"] = jpeg_buf.tobytes()

        frame_h, frame_w = frame.shape[:2]
        results = model.predict(frame, imgsz=640, conf=0.5, device=device, verbose=False)
        annotated = results[0].plot()

        # Region summary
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
        summary = f"{left_desc}|{center_desc}|{right_desc}"
        shared["detection_summary"] = summary

        one_third = frame_w // 3
        cv2.line(annotated, (one_third, 0), (one_third, frame_h), (255, 0, 0), 2)
        cv2.line(annotated, (2 * one_third, 0), (2 * one_third, frame_h), (255, 0, 0), 2)
        cv2.putText(annotated, summary, (10, frame_h - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        curr_time = time.time()
        fps = 1 / (curr_time - prev_time) if prev_time else 0
        prev_time = curr_time
        cv2.putText(annotated, f"FPS: {fps:.2f}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        _, buffer = cv2.imencode('.jpg', annotated)
        frame_bytes = buffer.tobytes()
        if frame_queue.full():
            try:
                frame_queue.get_nowait()
            except:
                pass
        frame_queue.put(frame_bytes)

