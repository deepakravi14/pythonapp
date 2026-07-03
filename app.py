"""
Simple Flask web application for Kubernetes deployment demo.

Displays (per assignment spec):
 - Hostname
 - Current Date & Time
 - Pod Name
 - Container IP
 - Version

Also exposes:
 - /health endpoint for Kubernetes liveness & readiness probes
 - /info endpoint returning the same data as JSON (useful for curl-based testing / monitoring)

APP_VERSION and APP_NAME are read from environment variables, which are populated via a
Kubernetes ConfigMap (see k8s/02-configmap.yaml) - this lets us change the displayed
version without rebuilding the image, and is also what makes the rolling update visible.
"""

import os
import socket
from datetime import datetime

from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

APP_VERSION = os.environ.get("APP_VERSION", "v1")
APP_NAME = os.environ.get("APP_NAME", "innovoprism-demo-app")


def get_container_ip():
    """Best-effort lookup of the container's own IP address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "unknown"


# Kubernetes injects the pod name into HOSTNAME automatically; POD_NAME (via Downward API,
# see the deployment manifest) is the more explicit/portable way to get it.
POD_NAME = os.environ.get("POD_NAME", socket.gethostname())

PAGE_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <title>{{ app_name }} - {{ version }}</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: {{ bg_color }};
            color: #fff;
            text-align: center;
            padding-top: 80px;
        }
        .card {
            display: inline-block;
            background: rgba(0,0,0,0.35);
            padding: 40px 60px;
            border-radius: 12px;
        }
        h1 { font-size: 2.5em; margin-bottom: 0; }
        h2 { font-weight: normal; opacity: 0.9; }
        code {
            background: rgba(255,255,255,0.15);
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 1.2em;
        }
        table {
            margin: 20px auto 0;
            border-collapse: collapse;
        }
        td {
            padding: 6px 16px;
            text-align: left;
        }
        td.label { opacity: 0.8; }
    </style>
</head>
<body>
    <div class="card">
        <h1>{{ app_name }}</h1>
        <h2>Application Version: <code>{{ version }}</code></h2>
        <table>
            <tr><td class="label">Hostname</td><td><code>{{ hostname }}</code></td></tr>
            <tr><td class="label">Pod Name</td><td><code>{{ pod_name }}</code></td></tr>
            <tr><td class="label">Container IP</td><td><code>{{ container_ip }}</code></td></tr>
            <tr><td class="label">Date &amp; Time</td><td>{{ time }}</td></tr>
        </table>
    </div>
</body>
</html>
"""

# Different background color per version, so a rolling update is visually obvious
COLORS = {
    "v1": "#2c3e50",
    "v2": "#27ae60",
}


@app.route("/")
def index():
    return render_template_string(
        PAGE_TEMPLATE,
        app_name=APP_NAME,
        version=APP_VERSION,
        hostname=socket.gethostname(),
        pod_name=POD_NAME,
        container_ip=get_container_ip(),
        time=datetime.utcnow().isoformat() + "Z",
        bg_color=COLORS.get(APP_VERSION, "#2c3e50"),
    )


@app.route("/health")
def health():
    """Used by Kubernetes liveness & readiness probes."""
    return jsonify(status="ok"), 200


@app.route("/info")
def info():
    return jsonify(
        app_name=APP_NAME,
        version=APP_VERSION,
        hostname=socket.gethostname(),
        pod_name=POD_NAME,
        container_ip=get_container_ip(),
        time=datetime.utcnow().isoformat() + "Z",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
