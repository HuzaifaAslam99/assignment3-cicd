import os
import time
import mysql.connector
from flask import Flask, redirect, render_template_string, request, url_for

app = Flask(__name__)

DB_HOST = os.getenv("DB_HOST", "assignment3-db")
DB_NAME = os.getenv("DB_NAME", "appdb")
DB_USER = os.getenv("DB_USER", "appuser")
DB_PASSWORD = os.getenv("DB_PASSWORD", "apppass")

HTML_TEMPLATE = """
<!doctype html>
<html>
<head><title>Task Board</title></head>
<body>
  <h1>Task Board</h1>
  <form method="POST" action="/add">
    <input type="text" name="title" placeholder="Enter a task" required />
    <button type="submit">Add Task</button>
  </form>
  <ul>
    {% for task in tasks %}
      <li>{{ task[1] }}</li>
    {% endfor %}
  </ul>
</body>
</html>
"""


def get_db_connection(retries=10, delay=2):
    last_err = None
    for _ in range(retries):
        try:
            return mysql.connector.connect(
                host=DB_HOST,
                database=DB_NAME,
                user=DB_USER,
                password=DB_PASSWORD,
            )
        except mysql.connector.Error as err:
            last_err = err
            time.sleep(delay)
    raise last_err


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INT AUTO_INCREMENT PRIMARY KEY,
            title VARCHAR(255) NOT NULL
        )
        """
    )
    conn.commit()
    cursor.close()
    conn.close()


@app.route("/health")
def health():
    conn = get_db_connection(retries=2, delay=1)
    conn.close()
    return "OK", 200


@app.route("/")
def index():
    init_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, title FROM tasks ORDER BY id DESC")
    tasks = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template_string(HTML_TEMPLATE, tasks=tasks)


@app.route("/add", methods=["POST"])
def add_task():
    title = request.form.get("title", "").strip()
    if title:
        init_db()
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO tasks (title) VALUES (%s)", (title,))
        conn.commit()
        cursor.close()
        conn.close()
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)