import json
import os
import threading
import queue
import time
from flask import Flask, request, jsonify, Response, send_from_directory
from chatgpt_register import run_batch

app = Flask(__name__)

# 全局变量
log_queue = queue.Queue(maxsize=1000)
is_running = False
config_path = "config.json"
config_example_path = "config.example.json"

def load_config():
    if not os.path.exists(config_path):
        if os.path.exists(config_example_path):
            with open(config_example_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_config(config):
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)

def log_callback(msg):
    log_queue.put(msg)

@app.route("/")
def index():
    return send_from_directory(".", "index.html")

@app.route("/api/config", methods=["GET", "POST"])
def manage_config():
    if request.method == "POST":
        config = request.json
        save_config(config)
        return jsonify({"status": "success"})
    return jsonify(load_config())

@app.route("/api/start", methods=["POST"])
def start_registration():
    global is_running
    if is_running:
        return jsonify({"status": "error", "message": "Registration is already running"}), 400
    
    config = load_config()
    total_accounts = int(request.json.get("total_accounts", config.get("total_accounts", 1)))
    max_workers = int(request.json.get("max_workers", 3))
    
    # 异步运行
    def run_worker():
        global is_running
        is_running = True
        try:
            # 更新环境变量以便 run_batch 使用
            os.environ["DUCKMAIL_BEARER"] = config.get("duckmail_bearer", "")
            
            run_batch(
                total_accounts=total_accounts,
                output_file=config.get("output_file", "registered_accounts.txt"),
                max_workers=max_workers,
                proxy=config.get("proxy"),
                log_callback=log_callback
            )
        except Exception as e:
            log_callback(f"CRIT_ERROR: {str(e)}")
        finally:
            is_running = False
            log_callback("DONE: 所有任务已结束")

    threading.Thread(target=run_worker, daemon=True).start()
    return jsonify({"status": "success"})

@app.route("/api/logs")
def stream_logs():
    def generate():
        while True:
            try:
                msg = log_queue.get(timeout=30)
                yield f"data: {json.dumps({'msg': msg})}\n\n"
            except queue.Empty:
                yield "data: {\"msg\": \"ping\"}\n\n"
    return Response(generate(), mimetype="text/event-stream")

@app.route("/api/status")
def get_status():
    return jsonify({"is_running": is_running})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5005, debug=True)
