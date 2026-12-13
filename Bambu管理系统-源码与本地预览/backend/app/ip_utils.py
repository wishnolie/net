"""来源 IP 解析。

FR-04 验收要点：使用服务端实际看到的 IP；只有配置可信代理后，才处理 X-Forwarded-For。
算法从右向左跳过可信代理跳，取第一个不可信地址，避免客户端伪造左侧链。
"""
from fastapi import Request

from .config import settings


def get_client_ip(request: Request) -> str:
    direct = request.client.host if request.client else ""
    if direct not in settings.trusted_proxy_list:
        return direct

    forwarded = request.headers.get("x-forwarded-for", "")
    candidates = [part.strip() for part in forwarded.split(",") if part.strip()]
    for candidate in reversed(candidates):
        if candidate not in settings.trusted_proxy_list:
            return candidate
    return candidates[-1] if candidates else direct
