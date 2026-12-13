"""登录与当前用户。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Person
from ..schemas import LoginIn, LoginOut, UserBrief
from ..security import create_access_token, get_current_user, verify_password

router = APIRouter(prefix="/api/auth", tags=["认证"])


@router.post("/login", response_model=LoginOut, summary="账号密码登录")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    person = (
        db.query(Person)
        .filter(Person.employee_id == payload.username, Person.is_active.is_(True))
        .first()
    )
    if person is None or not verify_password(payload.password, person.password_hash):
        # 统一错误信息，避免泄露账号是否存在
        raise HTTPException(status_code=400, detail="账号或密码错误")
    return LoginOut(
        access_token=create_access_token(person.employee_id, person.role),
        user=UserBrief(
            id=person.id,
            name=person.name,
            employee_id=person.employee_id,
            role=person.role,
        ),
    )


@router.get("/me", response_model=UserBrief, summary="当前登录用户")
def me(current: Person = Depends(get_current_user)):
    return UserBrief(
        id=current.id,
        name=current.name,
        employee_id=current.employee_id,
        role=current.role,
    )
