import base64, os, random, logging, socket
from flask import Flask, render_template, Response, jsonify
from datetime import datetime

def start_web(shared, frame_queue):
    app = Flask(__name__, template_folder='templates', static_folder='statics')

    def gen_frames():
        """Stream frames from detection queue instead of webcam."""
        while True:
            try:
                frame = frame_queue.get(timeout=2)
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            except:
                continue

    @app.route('/video_feed')
    def video_feed():
        return Response(gen_frames(),
                        mimetype='multipart/x-mixed-replace; boundary=frame')

    @app.route('/')
    def index():
        return render_template(
            'index.html',
            team="Embedded AI Group",
            project="Jetson Smart Vision",
            server_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

    @app.route('/data')
    def get_data():
        return jsonify({
            "status": dict(shared.get("status", {})),
            "task_result": shared.get("task_result", "No recent task")
        })

    # Suppress Flask default logs
    log = logging.getLogger('werkzeug')
    log.setLevel(logging.ERROR)

    # Determine IP
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip.startswith("127."):
            ip = os.popen("hostname -I").read().strip().split()[0]
    except Exception:
        ip = "localhost"

    print(f"\n🌐 Web dashboard available at: http://{ip}:9000\n")
    app.run(host="0.0.0.0", port=9000, debug=False, use_reloader=False, threaded=True)

