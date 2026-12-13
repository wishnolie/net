# 先看这里

这个压缩包包含两样东西：

## 1. 本地可交互网页（推荐先看）

双击根目录的 **`index.html`**，用浏览器打开即可。

- 单文件、离线可用，不需要安装任何东西。
- 左侧导航可切换 8 个页面：仪表盘、打印机、耗材库存、打印任务、人员管理、访问黑名单、路由器、墙面看板。
- 数据和操作保存在浏览器本地（localStorage），可自由增删体验；"恢复演示数据"可重置。

## 2. 完整前后端源码

目录结构与启动方式见 `README.md`：

```
backend/    FastAPI + SQLAlchemy + Alembic（人员与访问黑名单模块）
frontend/   Next.js 16 + React 19 管理界面
```

快速启动：

```bash
# 后端
cd backend
python -m pip install -r requirements.txt
cp ../.env.example ../.env        # 修改 SECRET_KEY / ADMIN_PASSWORD
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers

# 前端（另开终端）
cd frontend
npm install
npm run dev
```

## 说明

- 压缩包**不包含** `.env`（含密钥）、`node_modules`、`.next`、数据库文件和 Python 缓存，避免泄露和体积膨胀。
- 后端启动时必须加 `--no-proxy-headers`，否则 Uvicorn 会自行改写客户端 IP，导致可信代理判断失真（详见 README）。
- 验收脚本：`backend/scripts/smoke_test.py`，共 16 项端到端检查。
