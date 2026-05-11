from fastapi import HTTPException, status as fastapi_status

from app.models import WorkOrderStatus


class WorkOrderStateMachine:
    VALID_TRANSITIONS: dict[WorkOrderStatus, set[WorkOrderStatus]] = {
        WorkOrderStatus.PENDING: {WorkOrderStatus.ASSIGNED},
        WorkOrderStatus.ASSIGNED: {
            WorkOrderStatus.PENDING,
            WorkOrderStatus.PROCESSING,
        },
        WorkOrderStatus.PROCESSING: {
            WorkOrderStatus.ASSIGNED,
            WorkOrderStatus.DONE,
        },
        WorkOrderStatus.DONE: {WorkOrderStatus.CLOSED, WorkOrderStatus.PROCESSING},
        WorkOrderStatus.CLOSED: set(),
        WorkOrderStatus.CANCELLED: set(),
    }

    @classmethod
    def can_transition(
        cls, current_status: WorkOrderStatus, target_status: WorkOrderStatus
    ) -> bool:
        valid_targets = cls.VALID_TRANSITIONS.get(current_status, set())
        return target_status in valid_targets

    @classmethod
    def validate_transition(
        cls, current_status: WorkOrderStatus, target_status: WorkOrderStatus
    ) -> None:
        if not cls.can_transition(current_status, target_status):
            raise HTTPException(
                status_code=fastapi_status.HTTP_400_BAD_REQUEST,
                detail=f"无效的工单状态转换: {current_status.value} -> {target_status.value}",
            )

    @classmethod
    def is_editable(cls, status: WorkOrderStatus) -> bool:
        return status not in {WorkOrderStatus.CLOSED, WorkOrderStatus.CANCELLED}

    @classmethod
    def validate_editable(cls, current_status: WorkOrderStatus) -> None:
        if not cls.is_editable(current_status):
            raise HTTPException(
                status_code=fastapi_status.HTTP_400_BAD_REQUEST,
                detail=f"工单状态为 {current_status.value}，无法修改",
            )


work_order_state_machine = WorkOrderStateMachine()
