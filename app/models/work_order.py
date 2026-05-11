from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import WorkOrderStatus

if TYPE_CHECKING:
    from app.models.attachment_mock import AttachmentMock
    from app.models.facility import Facility
    from app.models.inspection_record import InspectionRecord
    from app.models.user import User


class WorkOrder(Base):
    __tablename__ = "work_order"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    facility_id: Mapped[int] = mapped_column(ForeignKey("facility.id"), nullable=False, index=True)
    inspection_record_id: Mapped[int | None] = mapped_column(
        ForeignKey("inspection_record.id"), nullable=True, index=True
    )
    status: Mapped[WorkOrderStatus] = mapped_column(
        default=WorkOrderStatus.PENDING, nullable=False, index=True
    )
    priority: Mapped[int] = mapped_column(default=1, nullable=False)
    assigned_to_id: Mapped[int | None] = mapped_column(ForeignKey("user.id"), nullable=True, index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("user.id"), nullable=True)
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    resolution: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    facility: Mapped["Facility"] = relationship("Facility", back_populates="work_orders")
    inspection_record: Mapped["InspectionRecord"] = relationship(
        "InspectionRecord", back_populates="work_order"
    )
    assigned_to: Mapped["User"] = relationship(
        "User", foreign_keys=[assigned_to_id], back_populates="work_orders_assigned"
    )
    created_by: Mapped["User"] = relationship(
        "User", foreign_keys=[created_by_id], back_populates="work_orders_created"
    )
    attachments: Mapped[List["AttachmentMock"]] = relationship(
        "AttachmentMock", back_populates="work_order"
    )
