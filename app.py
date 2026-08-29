"""
Network Discovery Tool - Flask Application
Web UI for discovering devices on a local network, resolving hostnames,
and scanning common ports.
"""

import threading
import uuid

from flask import Flask, jsonify, render_template, request

import scanner

app = Flask(__name__)

# In-memory job store: {job_id: {"status": ..., "progress": ..., "total": ..., "results": [...]}}
JOBS = {}


@app.route("/")
def index():
    subnet, local_ip = scanner.get_local_subnet()
    return render_template(
        "index.html",
        default_subnet=subnet,
        local_ip=local_ip,
        scapy_available=scanner.SCAPY_AVAILABLE,
    )


@app.route("/api/local-info")
def local_info():
    subnet, local_ip = scanner.get_local_subnet()
    return jsonify({"subnet": subnet, "local_ip": local_ip, "scapy_available": scanner.SCAPY_AVAILABLE})


@app.route("/api/scan", methods=["POST"])
def start_scan():
    data = request.get_json(force=True)
    subnet = data.get("subnet", "").strip()
    scan_ports_flag = bool(data.get("scan_ports", True))

    if not subnet:
        return jsonify({"error": "Subnet is required (e.g. 192.168.1.0/24)"}), 400

    job_id = str(uuid.uuid4())
    JOBS[job_id] = {"status": "running", "progress": 0, "total": 0, "results": []}

    def progress_cb(completed, total):
        JOBS[job_id]["progress"] = completed
        JOBS[job_id]["total"] = total

    def run_scan():
        try:
            devices = scanner.full_discovery(subnet, scan_ports_flag, progress_cb)
            JOBS[job_id]["results"] = devices
            JOBS[job_id]["status"] = "done"
        except Exception as e:
            JOBS[job_id]["status"] = "error"
            JOBS[job_id]["error"] = str(e)

    thread = threading.Thread(target=run_scan, daemon=True)
    thread.start()

    return jsonify({"job_id": job_id})


@app.route("/api/scan/<job_id>")
def scan_status(job_id):
    job = JOBS.get(job_id)
    if not job:
        return jsonify({"error": "Unknown job id"}), 404
    return jsonify(job)


@app.route("/api/scan-single-host", methods=["POST"])
def scan_single_host():
    """Re-scan ports for a single host (used for the 'rescan' button per device)."""
    data = request.get_json(force=True)
    ip = data.get("ip", "").strip()
    if not ip:
        return jsonify({"error": "IP is required"}), 400
    open_ports = scanner.scan_ports(ip)
    hostname = scanner.resolve_hostname(ip)
    return jsonify({"ip": ip, "hostname": hostname, "open_ports": open_ports})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
