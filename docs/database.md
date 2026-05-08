# 数据库表结构文档

## 概述

项目使用 SQLite 作为数据库，文件路径：`backend/family_finance.db`。

---

## 1. members — 家庭成员表

存储家庭成员信息，用于区分不同成员的收支记录。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 主键 |
| name | TEXT | NOT NULL | 成员名称 |
| role | TEXT | — | 角色（如 admin） |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |

**默认数据：**

| id | name | role |
|----|------|------|
| 1 | 默认成员 | admin |

---

## 2. accounts — 账户表

存储用户的资金账户信息。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 主键 |
| name | TEXT | NOT NULL | 账户名称 |
| type | TEXT | — | 账户类型（cash/wechat/alipay/bank/credit） |
| balance | REAL | DEFAULT 0 | 当前余额 |
| member_id | INTEGER | FOREIGN KEY → members(id) | 所属成员 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |

**余额更新逻辑：**
- 支出（expense）：`balance = balance - amount`
- 收入（income）：`balance = balance + amount`
- 转账（transfer）：转出账户减金额，转入账户加金额

**默认数据：**

| id | name | type | balance |
|----|------|------|---------|
| 1 | 现金 | cash | 0 |
| 2 | 微信 | wechat | 0 |
| 3 | 支付宝 | alipay | 0 |
| 4 | 银行卡 | bank | 0 |

---

## 3. categories — 分类表

定义收支分类，用于交易记录的分类聚合。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 主键 |
| name | TEXT | NOT NULL | 分类名称 |
| type | TEXT | — | 分类类型（expense=支出 / income=收入） |
| parent_id | INTEGER | — | 父分类 ID（预留层级） |
| icon | TEXT | — | 图标（emoji） |
| color | TEXT | — | 颜色（十六进制） |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |

**默认数据（支出）：**

| id | name | type | icon | color |
|----|------|------|------|-------|
| 1 | 餐饮美食 | expense | 🍚 | #FF6B6B |
| 2 | 居家水电 | expense | 🏠 | #4ECDC4 |
| 3 | 日用购物 | expense | 🛒 | #45B7D1 |
| 4 | 子女教育 | expense | 📚 | #96CEB4 |
| 5 | 医疗健康 | expense | 💊 | #FFEAA7 |
| 6 | 交通出行 | expense | 🚗 | #DDA0DD |
| 7 | 人情随礼 | expense | 🎁 | #FF9FF3 |
| 8 | 娱乐休闲 | expense | 🎮 | #54A0FF |

**默认数据（收入）：**

| id | name | type | icon | color |
|----|------|------|------|-------|
| 9 | 工资薪酬 | income | 💰 | #2ECC71 |
| 10 | 红包礼金 | income | 🧧 | #E74C3C |
| 11 | 兼职收入 | income | 💼 | #3498DB |
| 12 | 理财收益 | income | 📈 | #F39C12 |
| 13 | 奖金补贴 | income | 🎉 | #9B59B6 |

---

## 4. transactions — 交易记录表

存储每一笔收支或转账记录，是系统的核心数据表。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 主键 |
| type | TEXT | NOT NULL | 类型（expense/income/transfer） |
| amount | REAL | NOT NULL | 金额 |
| date | DATE | NOT NULL | 交易日期 |
| category_id | INTEGER | FOREIGN KEY → categories(id) | 分类（转账时为 null） |
| account_id | INTEGER | FOREIGN KEY → accounts(id) | 账户（转出账户） |
| to_account_id | INTEGER | FOREIGN KEY → accounts(id) | 转入账户（仅转账） |
| member_id | INTEGER | FOREIGN KEY → members(id) | 成员 |
| note | TEXT | — | 备注 |
| tags | TEXT | — | 标签（JSON 数组） |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |

**查询示例：**

```sql
-- 最近 100 条交易（含关联信息）
SELECT t.*, c.name as category_name, a.name as account_name, m.name as member_name
FROM transactions t
LEFT JOIN categories c ON t.category_id = c.id
LEFT JOIN accounts a ON t.account_id = a.id
LEFT JOIN members m ON t.member_id = m.id
ORDER BY t.date DESC
LIMIT 100;

-- 按分类统计支出
SELECT c.name, c.icon, SUM(t.amount) as total
FROM transactions t
JOIN categories c ON t.category_id = c.id
WHERE t.type = 'expense'
GROUP BY t.category_id
ORDER BY total DESC
LIMIT 10;

-- 统计总收入/总支出
SELECT COALESCE(SUM(amount), 0) as total
FROM transactions
WHERE type = 'income';
```

---

## 5. budgets — 预算表

预算功能预留表，当前版本未实现前端交互。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PRIMARY KEY AUTOINCREMENT | 主键 |
| category_id | INTEGER | FOREIGN KEY → categories(id) | 分类 |
| amount | REAL | — | 预算金额 |
| period | TEXT | — | 周期（monthly/yearly） |
| member_id | INTEGER | FOREIGN KEY → members(id) | 成员 |
| created_at | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | 创建时间 |

---

## 关系图

```
members 1──N transactions
members 1──N accounts
accounts 1──N transactions (account_id)
accounts 1──N transactions (to_account_id)
categories 1──N transactions
categories 1──N budgets
```
