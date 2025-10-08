from flask import Flask, render_template, Response, jsonify
import cv2
import os
import random
import base64
from datetime import datetime

app = Flask(__name__)

# --- Configuration ---
# allowed image extensions to pick from in same directory as this script
IMAGE_EXTS = ('.jpg', '.jpeg', '.png', '.bmp', '.webp')
SAMPLE_TEXTS = [
    "System initialized successfully.",
    "Remember to backup your work.",
    "New module test passed.",
    "Design review scheduled at 3 PM.",
    "Random thought: Keep it simple.",
    "Deployment checklist: All green.",
    "Make sure to update the README.",
    "Performance metrics within expected range."
]


def get_images_in_folder():
    # get images from static folder
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
    files = [os.path.join(base, f) for f in os.listdir(base) if f.lower().endswith(IMAGE_EXTS)]
    return files


@app.route('/')
def index():
    # initial server time string
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    team = "Team 7"               # change if you want — or make dynamic
    project_name = "My Project"   # change as needed
    return render_template('index.html', server_time=now, team=team, project=project_name)


def gen_frames():
    # Video streaming generator using OpenCV
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        # If camera can't be opened, yield a small error frame (white image with text)
        # but here we simply stop generator
        return

    try:
        while True:
            success, frame = cap.read()
            if not success:
                break
            # optionally resize to reasonable size for streaming
            frame = cv2.resize(frame, (640, 480))
            # encode as jpeg
            ret, buffer = cv2.imencode('.jpg', frame)
            frame_bytes = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpg\r\n\r\n' + frame_bytes + b'\r\n')
    finally:
        cap.release()


@app.route('/video_feed')
def video_feed():
    # stream the video frames as multipart
    return Response(gen_frames(),
                    mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/random_image')
def random_image():
    # pick random image from folder, encode to base64, return random text
    images = get_images_in_folder()
    if not images:
        return jsonify({"error": "No images found in script directory. Place at least one image (jpg/png) next to app.py."}), 400

    chosen = random.choice(images)
    with open(chosen, 'rb') as f:
        img_bytes = f.read()
    b64 = base64.b64encode(img_bytes).decode('utf-8')

    text = random.choice(SAMPLE_TEXTS)
    filename = os.path.basename(chosen)
    return jsonify({
        "filename": filename,
        "image_b64": b64,
        "text": text
    })


@app.route('/time')
def time_route():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return jsonify({"time": now})


if __name__ == "__main__":
    # app.run(debug=True)  # for development
    app.run(host='0.0.0.0', port=9000, debug=True)


