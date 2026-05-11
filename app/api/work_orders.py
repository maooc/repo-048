from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.auth import (
    CurrentUserDep,
    MaintenanceEngineerDep,
    PropertyManagerDep,
)
from app.core.database import get_db
from app.models import (
    AttachmentMock,
    AuditLog,
    Facility,
    FacilityStatus,
    User,
    UserRole,
    WorkOrder,
    WorkOrderStatus,
)
from app.schemas import (
    MessageResponse,
    WorkOrderAssign,
    WorkOrderComplete,
    WorkOrderResponse,
)
from app.services import work_order_state_machine

router = APIRouter(prefix="/work-orders", tags=["工单管理"])


async def _create_audit_log(
    db: AsyncSession,
    action: str,
    resource_type: str,
    resource_id: int | None,
    operator_id: int | None,
    detail: str | None = None,
) -> None:
    log = AuditLog(
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        operator_id=operator_id,
        detail=detail,
    )
    db.add(log)


@router.get("", response_model=list[WorkOrderResponse])
async def list_work_orders(
    current_user: CurrentUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
    assigned_only: bool = False,
    status: WorkOrderStatus | None = None,
) -> list[WorkOrder]:
    query = select(WorkOrder).options(selectinload(WorkOrder.facility))

    if assigned_only and current_user.role == UserRole.MAINTENANCE_ENGINEER:
        query = query.where(WorkOrder.assigned_to_id == current_user.id)

    if status:
        query = query.where(WorkOrder.status == status)

    query = query.order_by(WorkOrder.created_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())


@router.post("/{order_id}/assign", response_model=WorkOrderResponse)
async def assign_work_order(
    order_id: int,
    assign_data: WorkOrderAssign,
    current_user: PropertyManagerDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WorkOrder:
    order = await db.get(WorkOrder, order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工单不存在")

    work_order_state_machine.validate_editable(order.status)
    work_order_state_machine.validate_transition(order.status, WorkOrderStatus.ASSIGNED)

    engineer = await db.get(User, assign_data.assigned_to_id)
    if not engineer or engineer.role != UserRole.MAINTENANCE_ENGINEER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="指派的维修工程师无效"
        )

    order.assigned_to_id = assign_data.assigned_to_id
    order.status = WorkOrderStatus.ASSIGNED
    order.assigned_at = datetime.now(timezone.utc)

    db.add(order)

    await _create_audit_log(
        db=db,
        action="assign",
        resource_type="work_order",
        resource_id=order.id,
        operator_id=current_user.id,
        detail=f"派单给工程师 ID: {assign_data.assigned_to_id}",
    )
    await db.commit()
    await db.refresh(order)

    return order


@router.post("/{order_id}/start", response_model=WorkOrderResponse)
async def start_work_order(
    order_id: int,
    current_user: MaintenanceEngineerDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WorkOrder:
    order = await db.get(WorkOrder, order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工单不存在")

    if order.assigned_to_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="您不是该工单的指派人"
        )

    work_order_state_machine.validate_editable(order.status)
    work_order_state_machine.validate_transition(order.status, WorkOrderStatus.PROCESSING)

    order.status = WorkOrderStatus.PROCESSING
    order.started_at = datetime.now(timezone.utc)

    db.add(order)

    await _create_audit_log(
        db=db,
        action="start",
        resource_type="work_order",
        resource_id=order.id,
        operator_id=current_user.id,
        detail="开始处理工单",
    )
    await db.commit()
    await db.refresh(order)

    return order


@router.post("/{order_id}/complete", response_model=WorkOrderResponse)
async def complete_work_order(
    order_id: int,
    complete_data: WorkOrderComplete,
    current_user: MaintenanceEngineerDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> WorkOrder:
    order = await db.get(WorkOrder, order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工单不存在")

    if order.assigned_to_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="您不是该工单的指派人"
        )

    work_order_state_machine.validate_editable(order.status)
    work_order_state_machine.validate_transition(order.status, WorkOrderStatus.DONE)

    order.status = WorkOrderStatus.DONE
    order.completed_at = datetime.now(timezone.utc)
    order.resolution = complete_data.resolution

    db.add(order)

    if complete_data.mock_attachment_url:
        attachment = AttachmentMock(
            mock_url=complete_data.mock_attachment_url,
            file_name=complete_data.mock_attachment_name or "repair_attachment.jpg",
            work_order_id=order.id,
            uploaded_by_id=current_user.id,
        )
        db.add(attachment)

    await _create_audit_log(
        db=db,
        action="complete",
        resource_type="work_order",
        resource_id=order.id,
        operator_id=current_user.id,
        detail=f"完成维修: {complete_data.resolution}",
    )
    await db.commit()
    await db.refresh(order)

    return order


@router.post("/{order_id}/close", response_model=MessageResponse)
async def close_work_order(
    order_id: int,
    current_user: PropertyManagerDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> MessageResponse:
    order = await db.get(WorkOrder, order_id)
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工单不存在")

    work_order_state_machine.validate_editable(order.status)
    work_order_state_machine.validate_transition(order.status, WorkOrderStatus.CLOSED)

    order.status = WorkOrderStatus.CLOSED
    order.closed_at = datetime.now(timezone.utc)

    db.add(order)

    facility = await db.get(Facility, order.facility_id)
    if facility:
        facility.status = FacilityStatus.NORMAL
        db.add(facility)

    await _create_audit_log(
        db=db,
        action="close",
        resource_type="work_order",
        resource_id=order.id,
        operator_id=current_user.id,
        detail="验收关闭工单",
    )
    await db.commit()

    return MessageResponse(message="工单已关闭")
