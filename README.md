# Vue + Flask 项目

## 项目结构
```
my-vue-flask-app/
├── frontend/          # Vue 前端
│   ├── src/
│   │   └── App.vue   # 主页面
│   └── package.json
└── backend/           # Flask 后端
    └── app.py        # 后端入口
```

## 启动步骤

### 1. 启动后端 (Flask)
```bash
cd backend
python app.py
```
后端会在 http://localhost:5000 运行

### 2. 启动前端 (Vue)
新开一个终端窗口：
```bash
cd frontend
npm run dev
```
前端会在 http://localhost:5173 运行

## 功能
- 前端展示九九乘法表
- 通过 API 从后端获取数据
- 前后端分离架构

## 技术栈
- 前端：Vue 3 + Vite
- 后端：Flask + Flask-CORS
