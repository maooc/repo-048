from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.inspection_record import InspectionRecord
    from app.models.work_order import WorkOrder


class AttachmentMock(Base):
    __tablename__ = "attachment_mock"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    mock_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_name: Mapped[str] = mapped_column(String(200), nullable=False)
    work_order_id: Mapped[int | None] = mapped_column(ForeignKey("work_order.id"), nullable=True, index=True)
    inspection_record_id: Mapped[int | None] = mapped_column(
        ForeignKey("inspection_record.id"), nullable=True, index=True
    )
    uploaded_by_id: Mapped[int | None] = mapped_column(ForeignKey("user.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    work_order: Mapped["WorkOrder"] = relationship("WorkOrder", back_populates="attachments")
    inspection_record: Mapped["InspectionRecord"] = relationship(
        "InspectionRecord", back_populates="attachments"
    )
