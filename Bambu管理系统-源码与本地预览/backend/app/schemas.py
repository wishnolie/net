"""Pydantic 输入输出模型：密码哈希等敏感字段不出现在任何 Out 模型。"""
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["admin", "operator", "viewer"]


class LoginIn(BaseModel):
    username: str = Field(..., description="工号/账号")
    password: str


class UserBrief(BaseModel):
    id: int
    name: str
    employee_id: Optional[str] = None
    role: str


class LoginOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserBrief


class PersonBase(BaseModel):
    name: str
    employee_id: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    role: Role = "operator"
    ip_binding: Optional[str] = None
    is_active: bool = True


class PersonCreate(PersonBase):
    password: Optional[str] = Field(
        default=None, description="可选；设置后才能登录本系统。以 bcrypt 哈希存储"
    )


class PersonUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    role: Optional[Role] = None
    ip_binding: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None


class PersonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    employee_id: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    role: str
    ip_binding: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str]


class BindIpOut(BaseModel):
    person_id: int
    ip_binding: str
    source_ip: str
    trusted_proxy_used: bool
    note: str = "IP 仅为访问线索，DHCP/NAT/随机 MAC 会影响准确性，不能作为身份认证"


class BlacklistIn(BaseModel):
    ip: Optional[str] = Field(default=None, description="直接指定 IP，与 person_id 二选一")
    person_id: Optional[int] = Field(default=None, description="按人员拉黑（取其绑定 IP）")
    reason: Optional[str] = None


class BlacklistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ip: str
    person_id: Optional[int]
    reason: Optional[str]
    is_active: bool
    created_by: Optional[str]
    created_at: datetime
    revoked_by: Optional[str]
    revoked_at: Optional[datetime]


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    object_type: str
    object_id: Optional[str]
    actor: str
    actor_role: Optional[str]
    source_ip: Optional[str]
    timestamp: datetime
    result: str
    reason: Optional[str]
    detail: Optional[str]


class AttributionIn(BaseModel):
    external_task_ref: str = Field(..., description="外部/未来打印任务引用")
    person_id: int
    note: Optional[str] = None


class AttributionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    external_task_ref: str
    person_id: int
    registrant: str
    registered_at: datetime
    note: Optional[str]


class MessageOut(BaseModel):
    message: str
