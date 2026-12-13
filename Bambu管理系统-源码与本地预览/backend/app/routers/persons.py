"""人员档案与来源 IP 绑定（FR-04、FR-05）。"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..audit import record_audit
from ..config import settings
from ..database import get_db
from ..ip_utils import get_client_ip
from ..models import Person
from ..schemas import BindIpOut, MessageOut, PersonCreate, PersonOut, PersonUpdate
from ..security import get_current_user, hash_password, require_admin, require_operator

router = APIRouter(prefix="/api/persons", tags=["人员"])


@router.get("", response_model=List[PersonOut], summary="人员列表")
def list_persons(
    skip: int = 0,
    limit: int = 200,
    db: Session = Depends(get_db),
    _: Person = Depends(require_operator),
):
    return db.query(Person).order_by(Person.id).offset(skip).limit(limit).all()


@router.post(
    "",
    response_model=PersonOut,
    status_code=status.HTTP_201_CREATED,
    summary="新建人员（管理员）",
)
def create_person(
    payload: PersonCreate,
    request: Request,
    db: Session = Depends(get_db),
    current: Person = Depends(require_admin),
):
    if payload.employee_id:
        exists = (
            db.query(Person)
            .filter(Person.employee_id == payload.employee_id)
            .first()
        )
        if exists:
            raise HTTPException(status_code=409, detail="工号/账号已存在")

    person = Person(
        name=payload.name,
        employee_id=payload.employee_id,
        phone=payload.phone,
        email=payload.email,
        role=payload.role,
        ip_binding=payload.ip_binding,
        is_active=payload.is_active,
        password_hash=hash_password(payload.password) if payload.password else None,
        created_by=current.employee_id,
    )
    db.add(person)
    record_audit(
        db,
        request,
        actor=current.employee_id or current.name,
        actor_role=current.role,
        action="person.create",
        object_type="person",
        object_id=payload.employee_id or payload.name,
        detail={"role": payload.role, "has_password": bool(payload.password)},
    )
    db.commit()
    db.refresh(person)
    return person


@router.patch("/{person_id}", response_model=PersonOut, summary="编辑人员（管理员）")
def update_person(
    person_id: int,
    payload: PersonUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current: Person = Depends(require_admin),
):
    person = db.query(Person).filter(Person.id == person_id).first()
    if person is None:
        raise HTTPException(status_code=404, detail="人员不存在")

    changes = {}
    for field in ("name", "phone", "email", "role", "ip_binding", "is_active"):
        value = getattr(payload, field)
        if value is not None:
            setattr(person, field, value)
            changes[field] = value
    if payload.password:
        person.password_hash = hash_password(payload.password)
        changes["password"] = "***已更新***"

    if changes:
        record_audit(
            db,
            request,
            actor=current.employee_id or current.name,
            actor_role=current.role,
            action="person.update",
            object_type="person",
            object_id=person.employee_id or person.id,
            detail=changes,
        )
    db.commit()
    db.refresh(person)
    return person


@router.post(
    "/{person_id}/bind-current-ip",
    response_model=BindIpOut,
    summary="绑定当前来源 IP（管理员可绑定任意人员；操作人员仅可绑定自己）",
)
def bind_current_ip(
    person_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current: Person = Depends(require_operator),
):
    if current.role != "admin" and current.id != person_id:
        raise HTTPException(status_code=403, detail="只能绑定自己的来源 IP")

    person = db.query(Person).filter(Person.id == person_id).first()
    if person is None:
        raise HTTPException(status_code=404, detail="人员不存在")

    source_ip = get_client_ip(request)
    trusted_used = (
        bool(settings.trusted_proxies)
        and (request.client is not None)
        and request.client.host in settings.trusted_proxy_list
    )
    person.ip_binding = source_ip

    record_audit(
        db,
        request,
        actor=current.employee_id or current.name,
        actor_role=current.role,
        action="person.bind_ip",
        object_type="person",
        object_id=person.employee_id or person.id,
        detail={"source_ip": source_ip, "trusted_proxy_used": trusted_used},
    )
    db.commit()
    return BindIpOut(
        person_id=person.id,
        ip_binding=source_ip,
        source_ip=source_ip,
        trusted_proxy_used=trusted_used,
    )


@router.delete("/{person_id}", response_model=MessageOut, summary="停用人员（不物理删除）")
def deactivate_person(
    person_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current: Person = Depends(require_admin),
):
    person = db.query(Person).filter(Person.id == person_id).first()
    if person is None:
        raise HTTPException(status_code=404, detail="人员不存在")
    person.is_active = False
    record_audit(
        db,
        request,
        actor=current.employee_id or current.name,
        actor_role=current.role,
        action="person.deactivate",
        object_type="person",
        object_id=person.employee_id or person.id,
    )
    db.commit()
    return MessageOut(message="人员已停用")
