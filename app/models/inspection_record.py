from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import InspectionResult

if TYPE_CHECKING:
    from app.models.attachment_mock import AttachmentMock
    from app.models.facility import Facility
    from app.models.inspection_task import InspectionTask
    from app.models.user import User
    from app.models.work_order import WorkOrder


class InspectionRecord(Base):
    __tablename__ = "inspection_record"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    inspection_task_id: Mapped[int] = mapped_column(
        ForeignKey("inspection_task.id"), unique=True, nullable=False, index=True
    )
    facility_id: Mapped[int] = mapped_column(ForeignKey("facility.id"), nullable=False, index=True)
    inspector_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False, index=True)
    result: Mapped[InspectionResult] = mapped_column(nullable=False)
    remark: Mapped[str | None] = mapped_column(Text)
    mock_location: Mapped[str | None] = mapped_column(String(200))
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    inspection_task: Mapped["InspectionTask"] = relationship(
        "InspectionTask", back_populates="inspection_record"
    )
    facility: Mapped["Facility"] = relationship("Facility", back_populates="inspection_records")
    inspector: Mapped["User"] = relationship("User", back_populates="inspection_records_created")
    work_order: Mapped["WorkOrder"] = relationship(
        "WorkOrder", back_populates="inspection_record", uselist=False
    )
    attachments: Mapped[List["AttachmentMock"]] = relationship(
        "AttachmentMock", back_populates="inspection_record"
    )
