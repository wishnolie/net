"""FastAPI 应用入口。

启动约定：
- 新库：启动时 create_all 建表，便于零配置冒烟测试。
- 已有库：使用 `alembic upgrade head` 做结构升级（create_all 不会升级旧表字段）。
- SECRET_KEY / ADMIN_PASSWORD 留空时随机生成并打印到控制台，不写入代码或版本库。
"""
import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  注册模型
from .config import settings
from .database import Base, SessionLocal, engine
from .middleware import BlacklistMiddleware
from .models import Person
from .routers import attribution, audit, auth, blacklist, persons
from .security import hash_password

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("bambu")

if not settings.secret_key:
    settings.secret_key = secrets.token_urlsafe(48)
    log.warning(
        "SECRET_KEY 未设置：已生成临时随机密钥（重启后令牌失效）。生产环境必须显式设置。"
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        admin = (
            db.query(Person)
            .filter(Person.employee_id == settings.admin_username)
            .first()
        )
        if admin is None:
            password = settings.admin_password or secrets.token_urlsafe(12)
            db.add(
                Person(
                    name=settings.admin_display_name,
                    employee_id=settings.admin_username,
                    role="admin",
                    is_active=True,
                    password_hash=hash_password(password),
                    created_by="system-bootstrap",
                )
            )
            db.commit()
            if settings.admin_password:
                log.info("初始管理员已创建：%s", settings.admin_username)
            else:
                log.warning(
                    "初始管理员账号：%s / 密码：%s（仅本次显示，请妥善保存；生产请用 ADMIN_PASSWORD）",
                    settings.admin_username,
                    password,
                )
    finally:
        db.close()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

# CORS 后加入，位于黑名单中间件外层，确保 403 响应也带 CORS 头
app.add_middleware(BlacklistMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(persons.router)
app.include_router(blacklist.router)
app.include_router(attribution.router)
app.include_router(audit.router)


@app.get("/api/health", tags=["系统"], summary="健康检查")
def health():
    return {"status": "ok", "scope": "人员与访问黑名单模块"}
