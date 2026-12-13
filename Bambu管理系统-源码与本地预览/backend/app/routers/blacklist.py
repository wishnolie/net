"""应用访问黑名单（FR-06）。

范围说明：仅拦截本系统受保护 API；不阻断客户端到打印机的直连网络。
网络层阻断由路由器/防火墙 ACL 执行，属于后续阶段，不可在此谎称已完成。
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..audit import record_audit
from ..database import get_db
from ..models import BlacklistEntry, Person, utcnow
from ..schemas import BlacklistIn, BlacklistOut
from ..security import require_admin

router = APIRouter(prefix="/api/blacklist", tags=["黑名单"])


@router.get("", response_model=List[BlacklistOut], summary="黑名单记录")
def list_blacklist(
    include_revoked: bool = False,
    db: Session = Depends(get_db),
    _: Person = Depends(require_admin),
):
    query = db.query(BlacklistEntry)
    if not include_revoked:
        query = query.filter(BlacklistEntry.is_active.is_(True))
    return query.order_by(BlacklistEntry.id.desc()).all()


@router.post(
    "",
    response_model=BlacklistOut,
    status_code=status.HTTP_201_CREATED,
    summary="拉黑 IP 或人员（管理员）",
)
def block(
    payload: BlacklistIn,
    request: Request,
    db: Session = Depends(get_db),
    current: Person = Depends(require_admin),
):
    person = None
    if payload.person_id is not None:
        person = db.query(Person).filter(Person.id == payload.person_id).first()
        if person is None:
            raise HTTPException(status_code=404, detail="人员不存在")
        if not person.ip_binding:
            raise HTTPException(
                status_code=400,
                detail="该人员尚未绑定来源 IP，请先绑定或直接指定 IP",
            )
        ip = person.ip_binding
    elif payload.ip:
        ip = payload.ip.strip()
    else:
        raise HTTPException(status_code=400, detail="必须提供 ip 或 person_id")

    existing = (
        db.query(BlacklistEntry)
        .filter(BlacklistEntry.ip == ip, BlacklistEntry.is_active.is_(True))
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="该 IP 已在黑名单中")

    entry = BlacklistEntry(
        ip=ip,
        person_id=person.id if person else None,
        reason=payload.reason,
        is_active=True,
        created_by=current.employee_id or current.name,
    )
    db.add(entry)
    record_audit(
        db,
        request,
        actor=current.employee_id or current.name,
        actor_role=current.role,
        action="blacklist.block",
        object_type="ip",
        object_id=ip,
        reason=payload.reason,
        detail={
            "person_id": person.id if person else None,
            "scope": "application-api-only",
        },
    )
    db.commit()
    db.refresh(entry)
    return entry


@router.post("/{entry_id}/revoke", response_model=BlacklistOut, summary="解除拉黑（管理员）")
def revoke(
    entry_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current: Person = Depends(require_admin),
):
    entry = db.query(BlacklistEntry).filter(BlacklistEntry.id == entry_id).first()
    if entry is None:
        raise HTTPException(status_code=404, detail="黑名单记录不存在")
    if not entry.is_active:
        raise HTTPException(status_code=400, detail="该记录已解除")

    entry.is_active = False
    entry.revoked_by = current.employee_id or current.name
    entry.revoked_at = utcnow()
    record_audit(
        db,
        request,
        actor=current.employee_id or current.name,
        actor_role=current.role,
        action="blacklist.revoke",
        object_type="ip",
        object_id=entry.ip,
        detail={"entry_id": entry.id},
    )
    db.commit()
    db.refresh(entry)
    return entry
