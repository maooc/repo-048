from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import InspectorDep
from app.core.database import get_db
from app.models import (
    Facility,
    FacilityStatus,
    InspectionRecord,
    InspectionResult,
    InspectionTask,
    WorkOrder,
    WorkOrderStatus,
)
from app.schemas import InspectionRecordCreate, InspectionRecordResponse

router = APIRouter(prefix="/inspection-records", tags=["巡检记录"])


@router.post("", response_model=InspectionRecordResponse, status_code=status.HTTP_201_CREATED)
async def submit_inspection_record(
    record_data: InspectionRecordCreate,
    current_user: InspectorDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> InspectionRecord:
    task = await db.execute(
        select(InspectionTask)
        .options(selectinload(InspectionTask.facility))
        .where(InspectionTask.id == record_data.inspection_task_id)
    )
    task = task.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="巡检任务不存在")

    if task.is_completed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="该巡检任务已完成"
        )

    if (
        task.assigned_inspector_id is not None
        and task.assigned_inspector_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="您没有权限提交此巡检任务"
        )

    existing_record = await db.execute(
        select(InspectionRecord).where(
            InspectionRecord.inspection_task_id == record_data.inspection_task_id
        )
    )
    if existing_record.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="该巡检任务已提交过记录"
        )

    new_record = InspectionRecord(
        inspection_task_id=record_data.inspection_task_id,
        facility_id=task.facility_id,
        inspector_id=current_user.id,
        result=record_data.result,
        remark=record_data.remark,
        mock_location=record_data.mock_location,
    )

    db.add(new_record)
    await db.flush()

    task.is_completed = True
    db.add(task)

    if record_data.result == InspectionResult.ABNORMAL:
        if task.facility:
            task.facility.status = FacilityStatus.NEEDS_REPAIR
            db.add(task.facility)

        work_order = WorkOrder(
            title=f"设施异常维修: {task.facility.name if task.facility else '未知设施'}",
            description=f"巡检异常描述: {record_data.remark or '无详细描述'}\n巡检任务: {task.title}",
            facility_id=task.facility_id,
            inspection_record_id=new_record.id,
            status=WorkOrderStatus.PENDING,
            priority=2,
            created_by_id=None,
        )
        db.add(work_order)

    await db.commit()
    await db.refresh(new_record)

    return new_record
