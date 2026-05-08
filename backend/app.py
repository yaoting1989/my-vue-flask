from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime, timedelta
import json

app = Flask(__name__, static_folder=None)
CORS(app)

DB_PATH = 'family_finance.db'
FRONTEND_DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'frontend', 'dist')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # 家庭成员表
    c.execute('''CREATE TABLE IF NOT EXISTS members
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  role TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # 账户表
    c.execute('''CREATE TABLE IF NOT EXISTS accounts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  type TEXT,
                  balance REAL DEFAULT 0,
                  member_id INTEGER,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (member_id) REFERENCES members(id))''')
    
    # 分类表
    c.execute('''CREATE TABLE IF NOT EXISTS categories
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  type TEXT,
                  parent_id INTEGER,
                  icon TEXT,
                  color TEXT,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # 交易记录表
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
    
    # 预算表
    c.execute('''CREATE TABLE IF NOT EXISTS budgets
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  category_id INTEGER,
                  amount REAL,
                  period TEXT,
                  member_id INTEGER,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (category_id) REFERENCES categories(id),
                  FOREIGN KEY (member_id) REFERENCES members(id))''')
    
    # 插入默认分类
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
    
    c.executemany('INSERT OR IGNORE INTO categories (name, type, parent_id, icon, color) VALUES (?,?,?,?,?)', categories)
    
    # 插入默认账户
    accounts = [
        ('现金', 'cash', 0),
        ('微信', 'wechat', 0),
        ('支付宝', 'alipay', 0),
        ('银行卡', 'bank', 0)
    ]
    c.executemany('INSERT OR IGNORE INTO accounts (name, type, balance) VALUES (?,?,?)', accounts)
    
    # 插入默认成员
    c.execute('INSERT OR IGNORE INTO members (name, role) VALUES (?,?)', ('默认成员', 'admin'))
    
    conn.commit()
    conn.close()

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ===== API 接口 =====

@app.route('/api/init')
def init():
    init_db()
    return jsonify({"success": True, "message": "数据库初始化完成"})

@app.route('/api/members', methods=['GET'])
def get_members():
    conn = get_db()
    members = conn.execute('SELECT * FROM members').fetchall()
    conn.close()
    return jsonify([dict(m) for m in members])

@app.route('/api/accounts', methods=['GET', 'POST', 'DELETE'])
def get_accounts():
    conn = get_db()
    
    if request.method == 'POST':
        data = request.json
        conn.execute('INSERT INTO accounts (name, type, balance, member_id) VALUES (?,?,?,?)',
                    (data['name'], data['type'], data.get('balance', 0), data.get('member_id')))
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
        accounts = conn.execute('SELECT * FROM accounts').fetchall()
        conn.close()
        return jsonify([dict(a) for a in accounts])

@app.route('/api/categories', methods=['GET', 'POST', 'DELETE'])
def categories():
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
            categories = conn.execute(query, (type_filter,)).fetchall()
        else:
            categories = conn.execute(query).fetchall()
        conn.close()
        return jsonify([dict(c) for c in categories])

@app.route('/api/transactions', methods=['GET', 'POST'])
def transactions():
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
        
        # 插入交易记录
        conn.execute('''INSERT INTO transactions 
                       (type, amount, date, category_id, account_id, to_account_id, member_id, note, tags)
                       VALUES (?,?,?,?,?,?,?,?,?)''',
                    (t_type, amount, date, category_id, account_id, to_account_id, member_id, note, tags))
        
        # 更新账户余额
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
        query = 'SELECT t.*, c.name as category_name, c.icon as category_icon, a.name as account_name, m.name as member_name FROM transactions t LEFT JOIN categories c ON t.category_id = c.id LEFT JOIN accounts a ON t.account_id = a.id LEFT JOIN members m ON t.member_id = m.id'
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

        query += ' ORDER BY t.date DESC LIMIT 100'
        transactions = conn.execute(query, params).fetchall()
        conn.close()
        return jsonify([dict(t) for t in transactions])

@app.route('/api/stats', methods=['GET'])
def get_stats():
    conn = get_db()
    now = datetime.now()
    this_month = now.strftime('%Y-%m')
    last_month = (now.replace(day=1) - timedelta(days=1)).strftime('%Y-%m')
    thirty_days_ago = (now - timedelta(days=30)).strftime('%Y-%m-%d')

    # 总收入
    income = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'income'").fetchone()

    # 总支出
    expense = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'expense'").fetchone()

    # 账户总额
    total_accounts = conn.execute("SELECT SUM(balance) as total FROM accounts").fetchone()

    # 分类统计（TOP10 支出）
    category_stats = conn.execute('''SELECT c.name, c.icon, SUM(t.amount) as total 
                                    FROM transactions t 
                                    JOIN categories c ON t.category_id = c.id 
                                    WHERE t.type = 'expense' 
                                    GROUP BY t.category_id 
                                    ORDER BY total DESC LIMIT 10''').fetchall()

    # 本月收支
    this_month_income = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'income' AND strftime('%Y-%m', date) = ?", (this_month,)).fetchone()
    this_month_expense = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'expense' AND strftime('%Y-%m', date) = ?", (this_month,)).fetchone()

    # 上月收支（环比）
    last_month_income = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'income' AND strftime('%Y-%m', date) = ?", (last_month,)).fetchone()
    last_month_expense = conn.execute("SELECT COALESCE(SUM(amount), 0) as total FROM transactions WHERE type = 'expense' AND strftime('%Y-%m', date) = ?", (last_month,)).fetchone()

    # 近30天逐日趋势
    trend = conn.execute('''SELECT date, type, SUM(amount) as total 
                           FROM transactions 
                           WHERE date >= ? 
                           GROUP BY date, type 
                           ORDER BY date''', (thirty_days_ago,)).fetchall()

    conn.close()

    def calc_ratio(current, previous):
        if previous and previous > 0:
            return round((current - previous) / previous * 100, 1)
        return 0

    return jsonify({
        "total_income": income['total'],
        "total_expense": expense['total'],
        "net_income": income['total'] - expense['total'],
        "total_assets": total_accounts['total'],
        "category_stats": [dict(c) for c in category_stats],
        "this_month_income": this_month_income['total'],
        "this_month_expense": this_month_expense['total'],
        "income_change": calc_ratio(this_month_income['total'], last_month_income['total']),
        "expense_change": calc_ratio(this_month_expense['total'], last_month_expense['total']),
        "trend": [dict(t) for t in trend]
    })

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
