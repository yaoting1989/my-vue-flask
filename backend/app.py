from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3
import os

app = Flask(__name__)
CORS(app)

DB_PATH = 'database.db'

def init_db():
    if not os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS messages
                     (id INTEGER PRIMARY KEY AUTOINCREMENT,
                      content TEXT NOT NULL,
                      created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        c.execute("INSERT INTO messages (content) VALUES ('Hello from SQLite Database!')")
        conn.commit()
        conn.close()

@app.route('/')
def home():
    return jsonify({"message": "Hello from Flask Backend!"})

@app.route('/api/multiply/<int:n>')
def multiply(n):
    result = []
    for i in range(1, 10):
        for j in range(1, i + 1):
            result.append(f"{j}×{i}={i*j}")
    return jsonify({"table": result})

@app.route('/api/messages', methods=['GET'])
def get_messages():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM messages ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    return jsonify({"messages": [{"id": r[0], "content": r[1], "time": r[2]} for r in rows]})

@app.route('/api/messages', methods=['POST'])
def add_message():
    data = request.json
    content = data.get('content', '')
    if content:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("INSERT INTO messages (content) VALUES (?)", (content,))
        conn.commit()
        conn.close()
        return jsonify({"success": True})
    return jsonify({"success": False}), 400

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
