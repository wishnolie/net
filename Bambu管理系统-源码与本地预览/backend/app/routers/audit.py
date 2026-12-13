"""审计记录只读查询（FR-19）。无更新/删除接口，普通操作人员不可访问。"""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AuditLog, Person
from ..schemas import AuditOut
from ..security import require_admin

router = APIRouter(prefix="/api/audit", tags=["审计"])


@router.get("", response_model=List[AuditOut], summary="审计日志（管理员只读）")
def list_audit(
    action: Optional[str] = None,
    actor: Optional[str] = None,
    object_type: Optional[str] = None,
    limit: int = Query(default=200, le=1000),
    db: Session = Depends(get_db),
    _: Person = Depends(require_admin),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    if actor:
        query = query.filter(AuditLog.actor == actor)
    if object_type:
        query = query.filter(AuditLog.object_type == object_type)
    return query.order_by(AuditLog.id.desc()).limit(limit).all()
