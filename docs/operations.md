# 操作手册

## 1. 环境要求

- **Python** 3.8+
- **Node.js** 18+
- **npm** 9+

---

## 2. 快速启动

### 2.1 克隆项目

```bash
git clone <仓库地址>
cd my-vue-flask-app
```

### 2.2 启动后端

```bash
cd backend
pip install flask flask-cors
python app.py
```

后端服务启动在 `http://localhost:5000`

### 2.3 启动前端（开发模式）

新开一个终端：

```bash
cd frontend
npm install
npm run dev
```

前端开发服务器启动在 `http://localhost:5173`，API 请求自动代理到后端。

### 2.4 构建前端（生产模式）

```bash
cd frontend
npm run build
```

构建产物输出到 `frontend/dist/` 目录，由 Flask 自动托管。启动后端后访问 `http://localhost:5000` 即可使用。

---

## 3. 功能使用

### 3.1 总览页

- 顶部展示 4 个数据卡片：总收入、总支出、净收入、总资产
- 支出分类柱状图：按金额排序的支出分布
- 收支占比环形图：收入 vs 支出比例
- 趋势图：近 14 天支出变化

### 3.2 记账

1. 选择类型：支出 / 收入 / 转账
2. 填写金额（必填）
3. 选择日期（默认当天）
4. 选择分类（转账时无需分类）
5. 选择账户（转账时需选择转出和转入账户）
6. 选择成员
7. 填写备注（可选）
8. 点击「记一笔」提交

### 3.3 账单

查看所有历史交易记录，按时间倒序排列。每条记录包含分类图标、名称、日期、账户、金额。

### 3.4 统计

- 支出分类排行：各分类支出金额对比
- 收支比例：收入与支出的整体占比

### 3.5 管理

**分类管理：**
- 添加分类：填写名称、选择类型（支出/收入）、输入 emoji 图标、选择颜色
- 删除分类：点击右侧 ✕ 按钮

**账户管理：**
- 添加账户：填写名称、选择类型（现金/银行卡/微信/支付宝/信用卡）
- 删除账户：点击右侧 ✕ 按钮

---

## 4. API 接口文档

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/init | 初始化数据库 |
| GET | /api/members | 获取成员列表 |
| GET | /api/accounts | 获取账户列表 |
| POST | /api/accounts | 添加账户 |
| DELETE | /api/accounts?id= | 删除账户 |
| GET | /api/categories | 获取分类列表（支持 ?type=expense\|income 过滤） |
| POST | /api/categories | 添加分类 |
| DELETE | /api/categories?id= | 删除分类 |
| GET | /api/transactions | 获取最近 100 条交易 |
| POST | /api/transactions | 添加交易 |
| GET | /api/stats | 获取统计数据 |

---

## 5. 目录结构

```
my-vue-flask-app/
├── backend/
│   ├── app.py              # Flask 后端入口
│   └── family_finance.db   # SQLite 数据库文件
├── frontend/
│   ├── src/
│   │   ├── App.vue         # 主页面组件
│   │   ├── main.js         # Vue 入口
│   │   └── style.css       # 全局样式
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── docs/
│   ├── requirements.md     # 功能需求设计文档
│   ├── database.md         # 数据库表结构文档
│   ├── operations.md       # 操作手册文档
│   └── adr/                # 架构决策记录
│       ├── ADR-001-*.md
│       ├── ADR-002-*.md
│       └── ADR-003-*.md
└── README.md
```

---

## 6. 常见问题

### Q: 如何重置数据？
删除 `backend/family_finance.db` 文件，然后访问 `http://localhost:5000/api/init` 即可重新初始化。

### Q: 如何修改端口？
修改 `backend/app.py` 中 `app.run(port=5000)` 的参数，以及 `frontend/vite.config.js` 中的 proxy 目标地址。

### Q: 数据库在哪里？
数据库文件 `family_finance.db` 位于 `backend/` 目录下，可使用 SQLite 浏览器工具查看。
