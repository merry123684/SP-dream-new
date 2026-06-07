# 🎮 SPCLAW 创想天地

一个面向小学课堂的创意作品展示平台，支持 HTML5 游戏、Flash 动画和视频的发布、播放与成绩追踪。

## ✨ 功能

- 🧑‍🎓 学生注册 / 登录
- 🎯 游戏作品上传、管理、分类（HTML5 / Flash / 视频）
- 🏆 游戏成绩自动记录 & 排行榜
- 📸 成绩截图上传验证
- 📊 统计数据面板
- 👨‍🏫 管理员后台（用户管理、作品管理、分类管理）

## 🛠 技术栈

| 层 | 技术 |
|---|------|
| 后端 | Python 3 + Flask |
| 数据库 | SQLite |
| 前端 | 原生 HTML/CSS/JS（单文件 SPA） |

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动

```bash
python app.py
```

访问 `http://localhost:3000`

### 3. 默认管理员

- 用户名: `admin`
- 密码: `admin888`

> ⚠️ 生产部署时请通过环境变量修改管理员密码：`ADMIN_USER` / `ADMIN_PASS`

## 📁 项目结构

```
spclaw-platform/
├── app.py              # Flask 主程序
├── templates/
│   └── index.html      # 前端 SPA 页面
├── uploads/
│   ├── games/          # HTML5 游戏文件
│   └── flash/          # Flash SWF 文件
├── requirements.txt
├── 启动平台.bat        # Windows 一键启动
└── .gitignore
```

## 🌍 部署建议

### 本地 / 内网
直接运行 `python app.py`，局域网内均可访问。

### 云端部署
推荐以下平台（均支持 SQLite 持久化）：

| 平台 | 说明 |
|------|------|
| [Render](https://render.com) | 免费层级，原生 Python 支持 |
| [Railway](https://railway.app) | 一键部署，持久磁盘 |
| [Fly.io](https://fly.io) | 免费 3 VM，支持 volumes |

> ⚠️ **不适用 Vercel** — Vercel 是无状态 Serverless 平台，不支持 SQLite 文件数据库。

## 📝 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `PORT` | `3000` | 服务端口 |
| `ADMIN_USER` | `admin` | 管理员用户名 |
| `ADMIN_PASS` | `admin888` | 管理员密码 |
| `SECRET_KEY` | `spclaw-dev-key` | Flask 密钥 |
