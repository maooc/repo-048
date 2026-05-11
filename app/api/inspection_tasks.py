from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import CurrentUserDep, PropertyManagerDep
from app.core.database import get_db
from app.models import Facility, InspectionTask, User, UserRole
from app.schemas import InspectionTaskCreate, InspectionTaskResponse

router = APIRouter(prefix="/inspection-tasks", tags=["巡检任务"])


@router.post("", response_model=InspectionTaskResponse, status_code=status.HTTP_201_CREATED)
async def create_inspection_task(
    task_data: InspectionTaskCreate,
    current_user: PropertyManagerDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> InspectionTask:
    facility = await db.get(Facility, task_data.facility_id)
    if not facility:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="设施不存在")

    if task_data.assigned_inspector_id:
        inspector = await db.get(User, task_data.assigned_inspector_id)
        if not inspector or inspector.role != UserRole.INSPECTOR:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="指派的巡检员无效"
            )

    new_task = InspectionTask(
        title=task_data.title,
        description=task_data.description,
        facility_id=task_data.facility_id,
        assigned_inspector_id=task_data.assigned_inspector_id,
        scheduled_at=task_data.scheduled_at,
        created_by_id=current_user.id,
    )

    db.add(new_task)
    await db.commit()
    await db.refresh(new_task)

    return new_task


@router.get("", response_model=list[InspectionTaskResponse])
async def list_inspection_tasks(
    current_user: CurrentUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
    assigned_only: bool = False,
) -> list[InspectionTask]:
    query = select(InspectionTask).options(selectinload(InspectionTask.facility))

    if assigned_only and current_user.role == UserRole.INSPECTOR:
        query = query.where(InspectionTask.assigned_inspector_id == current_user.id)

    query = query.order_by(InspectionTask.scheduled_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())
