from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import FacilityStatus

if TYPE_CHECKING:
    from app.models.inspection_record import InspectionRecord
    from app.models.inspection_task import InspectionTask
    from app.models.work_order import WorkOrder


class Facility(Base):
    __tablename__ = "facility"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[FacilityStatus] = mapped_column(default=FacilityStatus.NORMAL, nullable=False)
    qr_code_url: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    inspection_tasks: Mapped[List["InspectionTask"]] = relationship(
        "InspectionTask", back_populates="facility"
    )
    inspection_records: Mapped[List["InspectionRecord"]] = relationship(
        "InspectionRecord", back_populates="facility"
    )
    work_orders: Mapped[List["WorkOrder"]] = relationship("WorkOrder", back_populates="facility")
