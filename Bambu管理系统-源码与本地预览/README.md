# Bambu 人员与访问黑名单模块

需求手册中 **FR-04 / FR-05 / FR-06 / FR-19** 的从零实现，按手册技术栈搭建（Next.js + FastAPI + SQLAlchemy）。这是整个系统的第一个落地模块，其余模块（MQTT 采集、库存、看板、路由器 ACL、视频网关）的扩展位已预留。

## 已实现范围

| 需求 | 实现 |
|---|---|
| FR-04 人员档案与来源 IP 绑定 | 人员 CRUD（姓名/工号/角色/联系方式）、绑定服务端实际看到的来源 IP；只有配置 `TRUSTED_PROXIES` 且直连地址可信时才解析 `X-Forwarded-For`，并从右向左跳过可信跳，防止伪造 |
| FR-05 任务归属人工登记 | 归属登记 API + 页面，保留外部任务引用、归属人员、登记人、时间；明确标注"人工登记"，绝不声称由 MQTT 事件自动识别发布人 |
| FR-06 应用访问黑名单 | 按 IP 或按人员拉黑/解除；受保护 API 命中黑名单立即返回 403；仅拦截本系统 API，不声称阻断直连打印机 |
| FR-19 审计 | 人员创建/更新/停用/IP 绑定、拉黑/解除、归属登记全部写入审计；审计只有只读接口，无更新/删除 |
| 权限地基 | 账号 + bcrypt 密码哈希 + JWT；admin / operator / viewer 三角色，服务端校验权限 |

**明确不在本模块范围**：网络层 ACL（路由器/防火墙）、打印机 MQTT 采集与扣料、库存账本、条码/NFC、墙面看板、视频网关、双数据库生产迁移演练。这些在需求手册中属于后续阶段，不能因本模块的黑名单生效就宣称已完成。

## 目录结构

```
.
├── backend/
│   ├── app/
│   │   ├── config.py        环境变量配置（密钥不写死）
│   │   ├── models.py        四张表：人员/黑名单/审计/归属
│   │   ├── ip_utils.py      来源 IP 解析（可信代理链）
│   │   ├── middleware.py    应用 API 黑名单拦截
│   │   ├── security.py      bcrypt + JWT + 角色依赖
│   │   ├── audit.py         统一审计写入
│   │   ├── routers/         auth / persons / blacklist / audit / attributions
│   │   └── main.py          应用入口、启动初始化管理员
│   ├── migrations/          Alembic 初始迁移
│   └── scripts/smoke_test.py  端到端验收脚本
├── frontend/app/            登录/人员/黑名单/归属/审计页面
├── .env.example             配置样例
└── docker-compose.yml       PostgreSQL（验收时用）
```

## 本地启动

环境：Python 3.10+、Node 20+。

```bash
# 1) 复制配置（本地开发值已填好，生产必须修改 SECRET_KEY / ADMIN_PASSWORD）
cp .env.example .env

# 2) 后端
cd backend
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-proxy-headers

# 3) 前端（另开终端）
cd frontend
npm install
npm run dev
```

打开 http://localhost:3000 ，用启动时打印的初始管理员账号登录（本地 `.env` 中为 `admin` / `Admin@123456`）。

> **关键：`--no-proxy-headers`。** Uvicorn 默认会自行解析 `X-Forwarded-For` 并改写 `request.client.host`，与应用的可信代理逻辑冲突，会让"来源是否可信"的判断失真。必须由应用统一负责 IP 解析；生产环境前面若有 Nginx，请把 `TRUSTED_PROXIES` 设为 Nginx 的地址。

## 端到端验收

```bash
# 后端运行中，另开终端
cd backend
python scripts/smoke_test.py
```

脚本用 `X-Forwarded-For` 模拟管理员（10.0.0.1）与被拉黑人员（10.0.0.88）两个终端，覆盖 16 项检查：

- 登录、当前用户、创建人员、密码哈希不外泄
- 可信代理下的来源 IP 绑定
- 拉黑后受保护 API 返回 403、其他 IP 不受影响
- 解除后恢复访问、操作人员无权读审计
- 人工归属登记、审计闭环完整

本地验收已在 `TRUSTED_PROXIES=127.0.0.1` + `--no-proxy-headers` 下全部通过。

## 数据库

- 本地默认 SQLite（`sqlite:///./bambu.db`），启动时 `create_all` 建表，便于零配置冒烟测试。
- 已有库的结构升级用 Alembic：`cd backend && python -m alembic upgrade head`（`create_all` 不会升级旧表字段）。
- 生产/验收可切换 MySQL 或 PostgreSQL：修改 `.env` 的 `DATABASE_URL`；PostgreSQL 可用 `docker compose up -d db` 启动。切换后需分别跑迁移、备份恢复与核心流程验证——这是需求手册的待确认事项，尚未验收。

## 安全边界

- 所有密钥来自环境变量；`SECRET_KEY` / `ADMIN_PASSWORD` 留空时随机生成并只打印到控制台，不进入代码、日志文件或版本库。
- 密码以 bcrypt 哈希存储，任何 Out 模型都不含 `password_hash`。
- 审计表只增不改不删；普通操作人员无法读取审计。
- 前端界面明确提示：IP 只是访问线索，应用黑名单不等于网络层阻断。

## 与手册待确认事项的对应关系

本模块采用的可落地默认：人员身份用"账号/工号 + 密码"，IP 仅作辅助字段；拉黑明确限定为"禁止访问本系统 API"。手册第 11 节其余事项（生产数据库选型、路由器型号与拓扑、视频网关、库存主模型、规模指标）仍待业务方确认，确认后再进入阶段 1/2 的实现。
