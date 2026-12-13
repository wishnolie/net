"""人员与访问黑名单模块的领域模型。

设计要点：
- Person 的 ip_binding 只是访问线索，不是身份凭证（DHCP/NAT/随机 MAC 均会影响准确性）。
- BlacklistEntry 按 IP 生效，可关联人员；撤销采用置 is_active=False，不物理删除。
- AuditLog 只增不改不删，记录对象、操作者、时间、结果与原因。
- Attribution 为任务归属登记预留，external_task_ref 关联未来打印任务，明确标注人工登记。
"""
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Person(Base):
    __tablename__ = "persons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    employee_id: Mapped[Optional[str]] = mapped_column(
        String(64), unique=True, nullable=True, index=True, comment="工号/账号，登录使用"
    )
    phone: Mapped[Optional[str]] = mapped_column(String(32))
    email: Mapped[Optional[str]] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(16), default="operator", nullable=False,
                                      comment="admin / operator / viewer")
    ip_binding: Mapped[Optional[str]] = mapped_column(String(64), comment="来源 IP 绑定，辅助线索")
    password_hash: Mapped[Optional[str]] = mapped_column(String(128), comment="bcrypt 哈希，不返回前端")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    created_by: Mapped[Optional[str]] = mapped_column(String(64))


class BlacklistEntry(Base):
    __tablename__ = "blacklist_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    ip: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    person_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[Optional[str]] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    revoked_by: Mapped[Optional[str]] = mapped_column(String(64))
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    object_type: Mapped[str] = mapped_column(String(64), nullable=False)
    object_id: Mapped[Optional[str]] = mapped_column(String(64))
    actor: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_role: Mapped[Optional[str]] = mapped_column(String(16))
    source_ip: Mapped[Optional[str]] = mapped_column(String(64))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    result: Mapped[str] = mapped_column(String(16), default="success", nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text)
    detail: Mapped[Optional[str]] = mapped_column(Text, comment="JSON 字符串，补充上下文")


class Attribution(Base):
    __tablename__ = "attributions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    external_task_ref: Mapped[str] = mapped_column(
        String(128), nullable=False, index=True, comment="外部/未来打印任务引用"
    )
    person_id: Mapped[int] = mapped_column(Integer, nullable=False)
    registrant: Mapped[str] = mapped_column(String(64), nullable=False, comment="登记人账号")
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    note: Mapped[Optional[str]] = mapped_column(Text, comment="人工登记说明")
