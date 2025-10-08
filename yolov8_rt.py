from ultralytics import YOLO
import cv2

def run_yolo(shared):
    model = YOLO("yolov8n.pt")
    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        results = model(frame, stream=True)
        detected = []

        for r in results:
            for c in r.boxes.cls:
                detected.append(model.names[int(c)])

        shared["detected_objects"] = detected

        # Optional: visualize
        cv2.imshow("YOLOv8 Stream", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
