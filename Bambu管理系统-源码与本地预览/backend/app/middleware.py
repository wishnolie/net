"""应用 API 层黑名单拦截（FR-06）。

注意：这里只拦截对本系统受保护 API 的访问，不切断客户端到打印机的直连网络。
网络层阻断需由路由器/防火墙 ACL 执行并验证，见需求手册 3/7.2 节。
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from .config import settings
from .database import SessionLocal
from .ip_utils import get_client_ip
from .models import BlacklistEntry

# 登录与健康检查必须放行，否则被拉黑者无法得到明确的拒绝说明，健康检查也失效。
EXEMPT_PATHS = {"/api/auth/login", "/api/health", "/docs", "/openapi.json", "/redoc"}


class BlacklistMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if (
            path.startswith(settings.protected_api_prefix)
            and path not in EXEMPT_PATHS
        ):
            ip = get_client_ip(request)
            db = SessionLocal()
            try:
                blocked = (
                    db.query(BlacklistEntry)
                    .filter(
                        BlacklistEntry.ip == ip,
                        BlacklistEntry.is_active.is_(True),
                    )
                    .first()
                )
            finally:
                db.close()

            if blocked:
                return JSONResponse(
                    status_code=403,
                    content={
                        "detail": "该来源 IP 已被拉黑，访问受保护 API 被拒绝",
                        "scope": "application-api-only",
                    },
                )
        return await call_next(request)
