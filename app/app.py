import os
import socket
import time
from flask import Flask, Response, jsonify, redirect, render_template_string, request, url_for
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

app = Flask(__name__)
APP_VERSION = os.getenv("APP_VERSION", "v1.0.0")

# In-memory task store
tasks = [
    {"id": 1, "title": "Build Flask Web Application", "done": True},
    {"id": 2, "title": "Containerize with Docker", "done": False},
    {"id": 3, "title": "Set up CI/CD & Kubernetes", "done": False},
]
next_id = 4

tasks = [
    {"id": 1, "title": "Build Flask Web Application", "done": True},
    {"id": 2, "title": "Containerize with Docker", "done": True},
    {"id": 3, "title": "Set up CI/CD & Kubernetes", "done": True},
    {"id": 4, "title": "Monitor with Prometheus & Grafana", "done": True},
]
next_id = 5

# Prometheus Metrics
REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests handled by the application",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["endpoint"],
)
ACTIVE_TASKS = Gauge(
    "app_tasks_active",
    "Current number of tasks in the tracker",
)
TASKS_CREATED = Counter(
    "app_tasks_created_total",
    "Total number of tasks created",
)
ACTIVE_TASKS.set(len(tasks))

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>DevOps Task Tracker</title>
  <style>
    * { box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }
    body { margin: 0; background: #0f172a; color: #e2e8f0; min-height: 100vh; display: flex; justify-content: center; padding: 40px 16px; }
    .card { width: 100%; max-width: 680px; background: #1e293b; border-radius: 16px; padding: 28px; box-shadow: 0 20px 50px rgba(0,0,0,0.4); border: 1px solid #334155; }
    .header { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 20px; }
    h1 { margin: 0; font-size: 1.6rem; color: #38bdf8; }
    .badges { display: flex; gap: 8px; flex-wrap: wrap; }
    .badge { background: #0f172a; border: 1px solid #334155; padding: 4px 10px; border-radius: 999px; font-size: 0.8rem; color: #94a3b8; }
    .badge strong { color: #22c55e; }
    form.add-form { display: flex; gap: 10px; margin-bottom: 22px; }
    input[type="text"] { flex: 1; padding: 12px 14px; border-radius: 10px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; font-size: 0.95rem; }
    button { background: #0284c7; color: white; border: none; padding: 12px 18px; border-radius: 10px; cursor: pointer; font-weight: 600; }
    button:hover { background: #0369a1; }
    ul { list-style: none; padding: 0; margin: 0; display: flex; flex-direction: column; gap: 10px; }
    li { display: flex; justify-content: space-between; align-items: center; background: #0f172a; padding: 12px 16px; border-radius: 10px; border: 1px solid #334155; }
    .done { text-decoration: line-through; color: #64748b; }
    .actions { display: flex; gap: 8px; }
    .btn-sm { padding: 6px 10px; font-size: 0.8rem; border-radius: 6px; text-decoration: none; color: white; }
    .btn-toggle { background: #16a34a; }
    .btn-del { background: #dc2626; }
    .footer { margin-top: 24px; padding-top: 16px; border-top: 1px solid #334155; display: flex; justify-content: space-between; font-size: 0.85rem; color: #94a3b8; }
    .footer a { color: #38bdf8; text-decoration: none; margin-left: 14px; }
  </style>
</head>
<body>
  <div class="card">
    <div class="header">
      <h1>DevOps Task Tracker</h1>
      <div class="badges">
        <span class="badge">Version: <strong>{{ version }}</strong></span>
        <span class="badge">Host/Pod: <strong>{{ hostname }}</strong></span>
      </div>
    </div>

    <form class="add-form" method="POST" action="/tasks/add">
      <input type="text" name="title" placeholder="Enter a new DevOps task..." required />
      <button type="submit">+ Add Task</button>
    </form>

    <ul>
      {% for task in tasks %}
      <li>
        <span class="{{ 'done' if task.done else '' }}">{{ task.title }}</span>
        <div class="actions">
          <a class="btn-sm btn-toggle" href="/tasks/toggle/{{ task.id }}">{{ 'Undo' if task.done else 'Done' }}</a>
          <a class="btn-sm btn-del" href="/tasks/delete/{{ task.id }}">Delete</a>
        </div>
      </li>
      {% endfor %}
    </ul>

    <div class="footer">
      <span>Total Tasks: {{ tasks|length }}</span>
      <div>
        <a href="/health" target="_blank">/health</a>
        <a href="/api/tasks" target="_blank">/api/tasks</a>
        <a href="/metrics" target="_blank">/metrics</a>
      </div>
    </div>
  </div>
</body>
</html>
"""


@app.before_request
def start_timer():
    request._start_time = time.time()


@app.after_request
def record_metrics(response):
    if request.path != "/metrics":
        latency = time.time() - getattr(request, "_start_time", time.time())
        REQUEST_COUNT.labels(request.method, request.path, str(response.status_code)).inc()
        REQUEST_LATENCY.labels(request.path).observe(latency)
    return response


@app.route("/")
def index():
    return render_template_string(
        HTML_TEMPLATE,
        tasks=tasks,
        version=APP_VERSION,
        hostname=socket.gethostname(),
    )


@app.route("/tasks/add", methods=["POST"])
def add_task_form():
    global next_id
    title = request.form.get("title", "").strip()
    if title:
        tasks.append({"id": next_id, "title": title, "done": False})
        next_id += 1
        TASKS_CREATED.inc()
        ACTIVE_TASKS.set(len(tasks))
    return redirect(url_for("index"))


@app.route("/tasks/toggle/<int:task_id>")
def toggle_task(task_id):
    for task in tasks:
        if task["id"] == task_id:
            task["done"] = not task["done"]
            break
    return redirect(url_for("index"))


@app.route("/tasks/delete/<int:task_id>")
def delete_task(task_id):
    global tasks
    tasks = [t for t in tasks if t["id"] != task_id]
    ACTIVE_TASKS.set(len(tasks))
    return redirect(url_for("index"))


@app.route("/api/tasks", methods=["GET", "POST"])
def api_tasks():
    global next_id
    if request.method == "POST":
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or "").strip()
        if not title:
            return jsonify({"error": "title is required"}), 400
        task = {"id": next_id, "title": title, "done": False}
        tasks.append(task)
        next_id += 1
        TASKS_CREATED.inc()
        ACTIVE_TASKS.set(len(tasks))
        return jsonify(task), 201
    return jsonify({"version": APP_VERSION, "hostname": socket.gethostname(), "tasks": tasks})


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "version": APP_VERSION,
        "hostname": socket.gethostname(),
    }), 200


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)