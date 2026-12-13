"""任务归属人工登记（FR-05）。

打印机 MQTT 状态不含任务提交端 IP，因此绝不把事件上报当作自动识别的发布人。
external_task_ref 是外部/未来打印任务的引用，待任务模块落地后对接。
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..audit import record_audit
from ..database import get_db
from ..models import Attribution, Person
from ..schemas import AttributionIn, AttributionOut
from ..security import require_operator

router = APIRouter(prefix="/api/attributions", tags=["任务归属"])


@router.post(
    "",
    response_model=AttributionOut,
    status_code=status.HTTP_201_CREATED,
    summary="人工登记任务归属",
)
def create_attribution(
    payload: AttributionIn,
    request: Request,
    db: Session = Depends(get_db),
    current: Person = Depends(require_operator),
):
    person = (
        db.query(Person)
        .filter(Person.id == payload.person_id, Person.is_active.is_(True))
        .first()
    )
    if person is None:
        raise HTTPException(status_code=404, detail="人员不存在或已停用")

    actor = current.employee_id or current.name
    entry = Attribution(
        external_task_ref=payload.external_task_ref,
        person_id=person.id,
        registrant=actor,
        note=payload.note,
    )
    db.add(entry)
    record_audit(
        db,
        request,
        actor=actor,
        actor_role=current.role,
        action="attribution.manual_register",
        object_type="task_attribution",
        object_id=payload.external_task_ref,
        detail={
            "person_id": person.id,
            "person_name": person.name,
            "is_manual": True,
        },
    )
    db.commit()
    db.refresh(entry)
    return entry


@router.get("", response_model=List[AttributionOut], summary="归属登记记录")
def list_attributions(
    limit: int = 200,
    db: Session = Depends(get_db),
    _: Person = Depends(require_operator),
):
    return db.query(Attribution).order_by(Attribution.id.desc()).limit(limit).all()
