from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime, timedelta
import json
import time
import logging
import traceback
import shutil
import gzip
import csv
import io

from pathlib import Path
from log_config import logger, get_logger, read_logs

app = Flask(__name__, static_folder=None)
CORS(app)

# ===== Request Logging Middleware =====

@app.before_request
def log_request():
    request._start_time = time.time()
    if request.path.startswith('/api/'):
        ctx = {
            'method': request.method,
            'path': request.path,
            'args': dict(request.args),
        }
        if request.method in ('POST', 'PATCH'):
            try:
                ctx['body'] = request.get_json(silent=True)
            except Exception:
                ctx['body'] = '(parse error)'
        logger.info(f"→ {request.method} {request.path}", extra={'ctx': ctx, 'req_data': ctx})

@app.after_request
def log_response(response):
    if hasattr(request, '_start_time') and request.path.startswith('/api/'):
        elapsed = round((time.time() - request._start_time) * 1000)
        status = response.status_code
        level = logging.WARNING if status >= 400 else logging.INFO
        resp_data = None
        try:
            if response.content_type and 'json' in response.content_type:
                resp_data = response.get_json()
        except Exception:
            pass
        logger.log(level, f"← {status} {elapsed}ms", extra={
            'resp_data': {'status': status, 'elapsed_ms': elapsed, 'body': resp_data}
        })
    return response

@app.errorhandler(Exception)
def handle_error(error):
    logger.error(f"Unhandled: {type(error).__name__}: {error}", exc_info=True)
    return jsonify({"error": "Internal server error"}), 500

DB_PATH = 'family_finance.db'
FRONTEND_DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend', 'dist')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS members
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  role TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')

    c.execute('''CREATE TABLE IF NOT EXISTS accounts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  type TEXT,
                  balance REAL DEFAULT 0,
                  status TEXT DEFAULT 'active',
                  member_id INTEGER,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (member_id) REFERENCES members(id))''')

    c.execute('''CREATE TABLE IF NOT EXISTS categories
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  type TEXT,
                  parent_id INTEGER,
                  icon TEXT,
                  color TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')

    c.execute('''CREATE TABLE IF NOT EXISTS transactions
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  type TEXT NOT NULL,
                  amount REAL NOT NULL,
                  date DATE NOT NULL,
                  category_id INTEGER,
                  account_id INTEGER,
                  to_account_id INTEGER,
                  member_id INTEGER,
                  note TEXT,
                  tags TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (category_id) REFERENCES categories(id),
                  FOREIGN KEY (account_id) REFERENCES accounts(id),
                  FOREIGN KEY (to_account_id) REFERENCES accounts(id),
                  FOREIGN KEY (member_id) REFERENCES members(id))''')

    c.execute('''CREATE TABLE IF NOT EXISTS budgets
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  category_id INTEGER UNIQUE,
                  amount REAL DEFAULT 0,
                  period TEXT DEFAULT 'monthly',
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (category_id) REFERENCES categories(id))''')

    categories = [
        ('餐饮美食', 'expense', None, '🍚', '#FF6B6B'),
        ('居家水电', 'expense', None, '🏠', '#4ECDC4'),
        ('日用购物', 'expense', None, '🛒', '#45B7D1'),
        ('子女教育', 'expense', None, '📚', '#96CEB4'),
        ('医疗健康', 'expense', None, '💊', '#FFEAA7'),
        ('交通出行', 'expense', None, '🚗', '#DDA0DD'),
        ('人情随礼', 'expense', None, '🎁', '#FF9FF3'),
        ('娱乐休闲', 'expense', None, '🎮', '#54A0FF'),
        ('工资薪酬', 'income', None, '💰', '#2ECC71'),
        ('红包礼金', 'income', None, '🧧', '#E74C3C'),
        ('兼职收入', 'income', None, '💼', '#3498DB'),
        ('理财收益', 'income', None, '📈', '#F39C12'),
        ('奖金补贴', 'income', None, '🎉', '#9B59B6')
    ]
    # 迁移：防止分类重复
    try:
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_categories_name ON categories(name)")
    except sqlite3.OperationalError:
        pass

    c.executemany('INSERT OR IGNORE INTO categories (name, type, parent_id, icon, color) VALUES (?,?,?,?,?)', categories)

    # 迁移：兼容旧数据库（必须在数据插入前执行）
    for col, dtype, default in [('status', 'TEXT', "'active'"), ('is_default', 'INTEGER', '0')]:
        try:
            c.execute(f"ALTER TABLE accounts ADD COLUMN {col} {dtype} DEFAULT {default}")
        except sqlite3.OperationalError:
            pass
    try:
        c.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_budgets_category ON budgets(category_id)")
    except sqlite3.OperationalError:
        pass
    # 将已存在的默认账户标记为 is_default
    c.execute("UPDATE accounts SET is_default=1 WHERE name IN ('现金','微信','支付宝','银行卡') AND is_default=0")

    default_accounts = [
        ('现金', 'cash', 0),
        ('微信', 'wechat', 0),
        ('支付宝', 'alipay', 0),
        ('银行卡', 'bank', 0)
    ]
    if c.execute("SELECT COUNT(*) FROM accounts WHERE is_default='1'").fetchone()[0] == 0:
        for name, typ, bal in default_accounts:
            c.execute('INSERT INTO accounts (name, type, balance, is_default) VALUES (?,?,?,1)', (name, typ, bal))

    c.execute('INSERT OR IGNORE INTO members (name, role) VALUES (?,?)', ('默认成员', 'admin'))

    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ===== Accounts =====

@app.route('/api/accounts', methods=['GET', 'POST', 'PATCH', 'DELETE'])
def accounts_api():
    conn = get_db()

    if request.method == 'POST':
        data = request.json
        conn.execute('INSERT INTO accounts (name, type, balance, member_id) VALUES (?,?,?,?)',
                     (data['name'], data['type'], data.get('balance', 0), data.get('member_id')))
        conn.commit()
        conn.close()
        return jsonify({"success": True})

    elif request.method == 'PATCH':
        data = request.json
        acc_id = data.get('id')
        if data.get('status'):
            conn.execute('UPDATE accounts SET status = ? WHERE id = ?', (data['status'], acc_id))
        if data.get('balance') is not None:
            conn.execute('UPDATE accounts SET balance = ? WHERE id = ?', (data['balance'], acc_id))
        conn.commit()
        conn.close()
        return jsonify({"success": True})

    elif request.method == 'DELETE':
        acc_id = request.args.get('id')
        conn.execute('DELETE FROM accounts WHERE id = ?', (acc_id,))
        conn.commit()
        conn.close()
        return jsonify({"success": True})

    else:
        show_all = request.args.get('all')
        if show_all:
            accounts = conn.execute('SELECT * FROM accounts ORDER BY status, id').fetchall()
        else:
            accounts = conn.execute("SELECT * FROM accounts WHERE status = 'active' ORDER BY id").fetchall()
        conn.close()
        return jsonify([dict(a) for a in accounts])

# ===== Categories =====

@app.route('/api/categories', methods=['GET', 'POST', 'DELETE'])
def categories_api():
    conn = get_db()

    if request.method == 'POST':
        data = request.json
        conn.execute('INSERT INTO categories (name, type, parent_id, icon, color) VALUES (?,?,?,?,?)',
                     (data['name'], data['type'], data.get('parent_id'), data.get('icon', '📌'), data.get('color', '#999')))
        conn.commit()
        conn.close()
        return jsonify({"success": True})

    elif request.method == 'DELETE':
        cat_id = request.args.get('id')
        conn.execute('DELETE FROM categories WHERE id = ?', (cat_id,))
        conn.commit()
        conn.close()
        return jsonify({"success": True})

    else:
        type_filter = request.args.get('type')
        query = 'SELECT * FROM categories'
        if type_filter:
            query += ' WHERE type = ?'
            cats = conn.execute(query, (type_filter,)).fetchall()
        else:
            cats = conn.execute(query).fetchall()
        conn.close()
        return jsonify([dict(c) for c in cats])

# ===== Budgets =====

@app.route('/api/budgets', methods=['GET', 'POST'])
def budgets_api():
    conn = get_db()

    if request.method == 'POST':
        data = request.json
        cat_id = data['category_id']
        amount = data['amount']
        conn.execute('''INSERT INTO budgets (category_id, amount, period)
                       VALUES (?,?, 'monthly')
                       ON CONFLICT(category_id) DO UPDATE SET amount = ?''',
                     (cat_id, amount, amount))
        conn.commit()
        conn.close()
        return jsonify({"success": True})

    budgets = conn.execute('''SELECT b.id, b.category_id, b.amount as budget_amount, b.period,
                              c.name, c.icon, c.type,
                              COALESCE((SELECT SUM(t.amount) FROM transactions t
                                        WHERE t.category_id = b.category_id
                                        AND t.type = 'expense'
                                        AND strftime('%Y-%m', t.date) = strftime('%Y-%m', 'now')), 0) as spent
                           FROM budgets b
                           JOIN categories c ON b.category_id = c.id''').fetchall()
    conn.close()
    return jsonify([dict(b) for b in budgets])

# ===== Members =====

@app.route('/api/members', methods=['GET'])
def get_members():
    conn = get_db()
    members = conn.execute('SELECT * FROM members').fetchall()
    conn.close()
    return jsonify([dict(m) for m in members])

# ===== Transactions =====

@app.route('/api/transactions', methods=['GET', 'POST'])
def transactions_api():
    conn = get_db()

    if request.method == 'POST':
        data = request.json
        t_type = data.get('type')
        amount = data.get('amount')
        date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
        category_id = data.get('category_id')
        account_id = data.get('account_id')
        to_account_id = data.get('to_account_id')
        member_id = data.get('member_id')
        note = data.get('note', '')
        tags = json.dumps(data.get('tags', []))

        conn.execute('''INSERT INTO transactions
                       (type, amount, date, category_id, account_id, to_account_id, member_id, note, tags)
                       VALUES (?,?,?,?,?,?,?,?,?)''',
                     (t_type, amount, date, category_id, account_id, to_account_id, member_id, note, tags))

        if t_type == 'expense':
            conn.execute('UPDATE accounts SET balance = balance - ? WHERE id = ?', (amount, account_id))
        elif t_type == 'income':
            conn.execute('UPDATE accounts SET balance = balance + ? WHERE id = ?', (amount, account_id))
        elif t_type == 'transfer':
            conn.execute('UPDATE accounts SET balance = balance - ? WHERE id = ?', (amount, account_id))
            conn.execute('UPDATE accounts SET balance = balance + ? WHERE id = ?', (amount, to_account_id))

        conn.commit()
        conn.close()
        return jsonify({"success": True})

    else:
        query = '''SELECT t.*, c.name as category_name, c.icon as category_icon,
                          a.name as account_name, m.name as member_name
                   FROM transactions t
                   LEFT JOIN categories c ON t.category_id = c.id
                   LEFT JOIN accounts a ON t.account_id = a.id
                   LEFT JOIN members m ON t.member_id = m.id'''
        conditions = []
        params = []

        type_filter = request.args.get('type')
        if type_filter:
            conditions.append('t.type = ?')
            params.append(type_filter)

        start_date = request.args.get('start_date')
        if start_date:
            conditions.append('t.date >= ?')
            params.append(start_date)

        end_date = request.args.get('end_date')
        if end_date:
            conditions.append('t.date <= ?')
            params.append(end_date)

        account_id = request.args.get('account_id')
        if account_id:
            conditions.append('t.account_id = ?')
            params.append(account_id)

        category_id = request.args.get('category_id')
        if category_id:
            conditions.append('t.category_id = ?')
            params.append(category_id)

        if conditions:
            query += ' WHERE ' + ' AND '.join(conditions)

        query += ' ORDER BY t.date DESC, t.id DESC LIMIT 100'
        transactions = conn.execute(query, params).fetchall()
        conn.close()
        return jsonify([dict(t) for t in transactions])

# ===== Stats =====

@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db()
    now = datetime.now()
    this_month = now.strftime('%Y-%m')
    last_month = (now.replace(day=1) - timedelta(days=1)).strftime('%Y-%m')
    thirty_days_ago = (now - timedelta(days=30)).strftime('%Y-%m-%d')

    total_income = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'income'").fetchone()
    total_expense = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'expense'").fetchone()
    total_accounts = conn.execute("SELECT SUM(balance) as total FROM accounts").fetchone()

    category_stats = conn.execute('''SELECT c.name, c.icon, SUM(t.amount) as total
                                    FROM transactions t
                                    JOIN categories c ON t.category_id = c.id
                                    WHERE t.type = 'expense'
                                    GROUP BY t.category_id
                                    ORDER BY total DESC LIMIT 10''').fetchall()

    this_month_income = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'income' AND strftime('%Y-%m', date)=?", (this_month,)).fetchone()
    this_month_expense = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'expense' AND strftime('%Y-%m', date)=?", (this_month,)).fetchone()
    last_month_income = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'income' AND strftime('%Y-%m', date)=?", (last_month,)).fetchone()
    last_month_expense = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'expense' AND strftime('%Y-%m', date)=?", (last_month,)).fetchone()

    trend = conn.execute('''SELECT date, type, SUM(amount) as total
                           FROM transactions WHERE date >= ?
                           GROUP BY date, type ORDER BY date''', (thirty_days_ago,)).fetchall()

    # Budget data
    budgets = conn.execute('''SELECT b.id, b.category_id, b.amount as budget_amount, c.name, c.icon
                            FROM budgets b JOIN categories c ON b.category_id = c.id''').fetchall()
    budget_list = []
    for b in budgets:
        spent = conn.execute("SELECT COALESCE(SUM(amount),0) as total FROM transactions WHERE category_id=? AND type='expense' AND strftime('%Y-%m', date)=?", (b['category_id'], this_month)).fetchone()
        budget_list.append({
            'category_id': b['category_id'],
            'name': b['name'],
            'icon': b['icon'],
            'budget': b['budget_amount'],
            'spent': spent['total']
        })

    # Monthly breakdown for stats page
    monthly = conn.execute('''SELECT strftime('%Y-%m', date) as month,
                                    SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income,
                                    SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expense
                             FROM transactions
                             GROUP BY month ORDER BY month DESC LIMIT 12''').fetchall()

    conn.close()

    def calc_ratio(current, previous):
        if previous and previous > 0:
            return round((current - previous) / previous * 100, 1)
        return 0

    return jsonify({
        "total_income": total_income['total'],
        "total_expense": total_expense['total'],
        "net_income": total_income['total'] - total_expense['total'],
        "total_assets": total_accounts['total'],
        "category_stats": [dict(c) for c in category_stats],
        "this_month_income": this_month_income['total'],
        "this_month_expense": this_month_expense['total'],
        "income_change": calc_ratio(this_month_income['total'], last_month_income['total']),
        "expense_change": calc_ratio(this_month_expense['total'], last_month_expense['total']),
        "trend": [dict(t) for t in trend],
        "budgets": budget_list,
        "monthly": [dict(m) for m in monthly]
    })

# ===== Logs API =====

@app.route('/api/logs')
def get_logs():
    lines = request.args.get('lines', 100, type=int)
    level = request.args.get('level')
    logs = read_logs(lines=min(lines, 500), level=level)
    return jsonify(logs)

@app.route('/api/logs/clear', methods=['POST'])
def clear_logs():
    log_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs', 'app.log')
    try:
        open(log_file, 'w').close()
        logger.info("Log cleared manually")
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

# ===== Export =====

@app.route('/api/export')
def export_data():
    fmt = request.args.get('format', 'csv')
    conn = get_db()
    rows = conn.execute('''SELECT t.id, t.type, t.amount, t.date,
                                  c.name as category_name, a.name as account_name,
                                  m.name as member_name, t.note
                           FROM transactions t
                           LEFT JOIN categories c ON t.category_id = c.id
                           LEFT JOIN accounts a ON t.account_id = a.id
                           LEFT JOIN members m ON t.member_id = m.id
                           ORDER BY t.date DESC''').fetchall()
    conn.close()

    if fmt == 'json':
        return jsonify([dict(r) for r in rows])

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', '类型', '金额', '日期', '分类', '账户', '成员', '备注'])
    for r in rows:
        type_label = {'expense': '支出', 'income': '收入', 'transfer': '转账'}.get(r['type'], r['type'])
        writer.writerow([r['id'], type_label, r['amount'], r['date'], r['category_name'] or '', r['account_name'] or '', r['member_name'] or '', r['note'] or ''])
    csv_content = output.getvalue()
    output.close()

    from flask import Response
    return Response(
        csv_content,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename=bills_{datetime.now().strftime("%Y%m%d")}.csv'}
    )

# ===== Backup & Restore =====

BACKUP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backups')
Path(BACKUP_DIR).mkdir(exist_ok=True)

@app.route('/api/backup', methods=['POST'])
def create_backup():
    try:
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_file = os.path.join(BACKUP_DIR, f'family_finance_backup_{ts}.db')
        shutil.copy2(DB_PATH, backup_file)
        # Compress
        with open(backup_file, 'rb') as f_in:
            with gzip.open(backup_file + '.gz', 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        os.remove(backup_file)
        size = os.path.getsize(backup_file + '.gz')
        logger.info(f"Backup created: {backup_file}.gz ({size} bytes)")
        return jsonify({"success": True, "file": f'family_finance_backup_{ts}.db.gz', "size": size})
    except Exception as e:
        logger.error(f"Backup failed: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)})

@app.route('/api/backup/list')
def list_backups():
    try:
        files = []
        for f in sorted(os.listdir(BACKUP_DIR), reverse=True):
            if f.endswith('.gz'):
                path = os.path.join(BACKUP_DIR, f)
                files.append({
                    'name': f,
                    'size': os.path.getsize(path),
                    'time': datetime.fromtimestamp(os.path.getmtime(path)).strftime('%Y-%m-%d %H:%M:%S')
                })
        return jsonify(files)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/backup/restore', methods=['POST'])
def restore_backup():
    try:
        data = request.json
        name = data.get('name')
        backup_path = os.path.join(BACKUP_DIR, name)
        if not os.path.exists(backup_path):
            return jsonify({"success": False, "error": "备份文件不存在"}), 404
        # Decompress
        temp_db = DB_PATH + '.restore_temp'
        with gzip.open(backup_path, 'rb') as f_in:
            with open(temp_db, 'wb') as f_out:
                shutil.copyfileobj(f_in, f_out)
        shutil.copy2(temp_db, DB_PATH)
        os.remove(temp_db)
        logger.warning(f"Database restored from backup: {name}")
        return jsonify({"success": True})
    except Exception as e:
        logger.error(f"Restore failed: {e}", exc_info=True)
        return jsonify({"success": False, "error": str(e)})

# ===== Static Files =====

@app.route('/')
def home():
    return send_from_directory(FRONTEND_DIST, 'index.html')

@app.route('/assets/<path:filename>')
def serve_assets(filename):
    return send_from_directory(os.path.join(FRONTEND_DIST, 'assets'), filename)

@app.route('/favicon.svg')
def serve_favicon():
    return send_from_directory(FRONTEND_DIST, 'favicon.svg')

@app.route('/<path:path>')
def catch_all(path):
    if path.startswith('api/'):
        return jsonify({"error": "Not found"}), 404
    return send_from_directory(FRONTEND_DIST, 'index.html')

if __name__ == '__main__':
    init_db()
    app.run(debug=False, host='0.0.0.0', port=5000)
