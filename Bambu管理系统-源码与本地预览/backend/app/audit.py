"""统一审计写入（FR-19）：只增不改不删。"""
import json
from typing import Any, Optional

from fastapi import Request
from sqlalchemy.orm import Session

from .ip_utils import get_client_ip
from .models import AuditLog


def record_audit(
    db: Session,
    request: Request,
    *,
    actor: str,
    action: str,
    object_type: str,
    object_id: Optional[Any] = None,
    actor_role: Optional[str] = None,
    reason: Optional[str] = None,
    result: str = "success",
    detail: Optional[dict] = None,
) -> AuditLog:
    entry = AuditLog(
        action=action,
        object_type=object_type,
        object_id=str(object_id) if object_id is not None else None,
        actor=actor,
        actor_role=actor_role,
        source_ip=get_client_ip(request),
        result=result,
        reason=reason,
        detail=json.dumps(detail, ensure_ascii=False) if detail is not None else None,
    )
    db.add(entry)
    return entry
