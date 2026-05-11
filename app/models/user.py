from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import UserRole

if TYPE_CHECKING:
    from app.models.audit_log import AuditLog
    from app.models.inspection_record import InspectionRecord
    from app.models.inspection_task import InspectionTask
    from app.models.work_order import WorkOrder


class User(Base):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    role: Mapped[UserRole] = mapped_column(default=UserRole.INSPECTOR, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    inspection_tasks_assigned: Mapped[List["InspectionTask"]] = relationship(
        "InspectionTask",
        foreign_keys="InspectionTask.assigned_inspector_id",
        back_populates="assigned_inspector",
    )
    inspection_records_created: Mapped[List["InspectionRecord"]] = relationship(
        "InspectionRecord", back_populates="inspector"
    )
    work_orders_assigned: Mapped[List["WorkOrder"]] = relationship(
        "WorkOrder", foreign_keys="WorkOrder.assigned_to_id", back_populates="assigned_to"
    )
    work_orders_created: Mapped[List["WorkOrder"]] = relationship(
        "WorkOrder", foreign_keys="WorkOrder.created_by_id", back_populates="created_by"
    )
    audit_logs_created: Mapped[List["AuditLog"]] = relationship(
        "AuditLog", back_populates="operator"
    )
