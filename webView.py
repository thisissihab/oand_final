from flask import Flask, jsonify, render_template_string

def start_web(shared):
    app = Flask(__name__)

    @app.route("/")
    def index():
        return render_template_string("""
            <html>
            <head>
                <title>Jetson Dashboard</title>
                <script>
                    async function fetchData() {
                        const response = await fetch('/data');
                        const data = await response.json();
                        document.getElementById("gpio").innerText = data.key;
                    }
                    setInterval(fetchData, 1000); // every 1 second
                    window.onload = fetchData;
                </script>
            </head>
            <body>
                <h2>Jetson System Dashboard</h2>
                <p><b>Last GPIO Event:</b> <span id="gpio">Loading...</span></p>
            </body>
            </html>
        """)

    @app.route("/data")
    def data():
        return jsonify({"key": shared.get("key", "None")})

    app.run(host="0.0.0.0", port=8080, debug=False, use_reloader=False, threaded=True)
