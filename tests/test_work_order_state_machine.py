import pytest
from fastapi import HTTPException, status

from app.models import WorkOrderStatus
from app.services.work_order_state_machine import WorkOrderStateMachine


class TestWorkOrderStateMachineValidTransitions:
    """测试状态机的有效状态转换"""

    def test_pending_can_transition_to_assigned(self):
        """PENDING 状态可以转换到 ASSIGNED"""
        assert WorkOrderStateMachine.can_transition(
            WorkOrderStatus.PENDING, WorkOrderStatus.ASSIGNED
        )

    def test_assigned_can_transition_to_pending(self):
        """ASSIGNED 状态可以转换回 PENDING"""
        assert WorkOrderStateMachine.can_transition(
            WorkOrderStatus.ASSIGNED, WorkOrderStatus.PENDING
        )

    def test_assigned_can_transition_to_processing(self):
        """ASSIGNED 状态可以转换到 PROCESSING"""
        assert WorkOrderStateMachine.can_transition(
            WorkOrderStatus.ASSIGNED, WorkOrderStatus.PROCESSING
        )

    def test_processing_can_transition_to_assigned(self):
        """PROCESSING 状态可以转换回 ASSIGNED"""
        assert WorkOrderStateMachine.can_transition(
            WorkOrderStatus.PROCESSING, WorkOrderStatus.ASSIGNED
        )

    def test_processing_can_transition_to_done(self):
        """PROCESSING 状态可以转换到 DONE"""
        assert WorkOrderStateMachine.can_transition(
            WorkOrderStatus.PROCESSING, WorkOrderStatus.DONE
        )

    def test_done_can_transition_to_closed(self):
        """DONE 状态可以转换到 CLOSED"""
        assert WorkOrderStateMachine.can_transition(
            WorkOrderStatus.DONE, WorkOrderStatus.CLOSED
        )

    def test_done_can_transition_to_processing(self):
        """DONE 状态可以转换回 PROCESSING"""
        assert WorkOrderStateMachine.can_transition(
            WorkOrderStatus.DONE, WorkOrderStatus.PROCESSING
        )


class TestWorkOrderStateMachineInvalidTransitions:
    """测试状态机的无效状态转换"""

    def test_pending_cannot_transition_to_processing(self):
        """PENDING 状态不能直接转换到 PROCESSING"""
        assert not WorkOrderStateMachine.can_transition(
            WorkOrderStatus.PENDING, WorkOrderStatus.PROCESSING
        )

    def test_pending_cannot_transition_to_done(self):
        """PENDING 状态不能直接转换到 DONE"""
        assert not WorkOrderStateMachine.can_transition(
            WorkOrderStatus.PENDING, WorkOrderStatus.DONE
        )

    def test_pending_cannot_transition_to_closed(self):
        """PENDING 状态不能直接转换到 CLOSED"""
        assert not WorkOrderStateMachine.can_transition(
            WorkOrderStatus.PENDING, WorkOrderStatus.CLOSED
        )

    def test_assigned_cannot_transition_to_done(self):
        """ASSIGNED 状态不能直接转换到 DONE"""
        assert not WorkOrderStateMachine.can_transition(
            WorkOrderStatus.ASSIGNED, WorkOrderStatus.DONE
        )

    def test_assigned_cannot_transition_to_closed(self):
        """ASSIGNED 状态不能直接转换到 CLOSED"""
        assert not WorkOrderStateMachine.can_transition(
            WorkOrderStatus.ASSIGNED, WorkOrderStatus.CLOSED
        )

    def test_processing_cannot_transition_to_closed(self):
        """PROCESSING 状态不能直接转换到 CLOSED"""
        assert not WorkOrderStateMachine.can_transition(
            WorkOrderStatus.PROCESSING, WorkOrderStatus.CLOSED
        )

    def test_closed_cannot_transition_to_any(self):
        """CLOSED 状态不能转换到任何其他状态"""
        for target_status in WorkOrderStatus:
            assert not WorkOrderStateMachine.can_transition(
                WorkOrderStatus.CLOSED, target_status
            )

    def test_cancelled_cannot_transition_to_any(self):
        """CANCELLED 状态不能转换到任何其他状态"""
        for target_status in WorkOrderStatus:
            assert not WorkOrderStateMachine.can_transition(
                WorkOrderStatus.CANCELLED, target_status
            )


class TestWorkOrderStateMachineValidateTransition:
    """测试状态机的状态转换验证方法"""

    def test_validate_transition_allows_valid_transition(self):
        """validate_transition 允许有效的状态转换"""
        try:
            WorkOrderStateMachine.validate_transition(
                WorkOrderStatus.PENDING, WorkOrderStatus.ASSIGNED
            )
        except HTTPException:
            pytest.fail("有效的状态转换不应该抛出异常")

    def test_validate_transition_raises_exception_for_invalid_transition(self):
        """validate_transition 对无效的状态转换抛出 HTTPException"""
        with pytest.raises(HTTPException) as exc_info:
            WorkOrderStateMachine.validate_transition(
                WorkOrderStatus.PENDING, WorkOrderStatus.DONE
            )

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "无效的工单状态转换" in exc_info.value.detail
        assert WorkOrderStatus.PENDING.value in exc_info.value.detail
        assert WorkOrderStatus.DONE.value in exc_info.value.detail


class TestWorkOrderStateMachineEditable:
    """测试状态机的可编辑性检查"""

    def test_pending_is_editable(self):
        """PENDING 状态是可编辑的"""
        assert WorkOrderStateMachine.is_editable(WorkOrderStatus.PENDING)

    def test_assigned_is_editable(self):
        """ASSIGNED 状态是可编辑的"""
        assert WorkOrderStateMachine.is_editable(WorkOrderStatus.ASSIGNED)

    def test_processing_is_editable(self):
        """PROCESSING 状态是可编辑的"""
        assert WorkOrderStateMachine.is_editable(WorkOrderStatus.PROCESSING)

    def test_done_is_editable(self):
        """DONE 状态是可编辑的"""
        assert WorkOrderStateMachine.is_editable(WorkOrderStatus.DONE)

    def test_closed_is_not_editable(self):
        """CLOSED 状态是不可编辑的"""
        assert not WorkOrderStateMachine.is_editable(WorkOrderStatus.CLOSED)

    def test_cancelled_is_not_editable(self):
        """CANCELLED 状态是不可编辑的"""
        assert not WorkOrderStateMachine.is_editable(WorkOrderStatus.CANCELLED)


class TestWorkOrderStateMachineValidateEditable:
    """测试状态机的可编辑性验证方法"""

    def test_validate_editable_allows_editable_status(self):
        """validate_editable 允许可编辑的状态"""
        try:
            WorkOrderStateMachine.validate_editable(WorkOrderStatus.PENDING)
        except HTTPException:
            pytest.fail("可编辑的状态不应该抛出异常")

    def test_validate_editable_raises_exception_for_closed(self):
        """validate_editable 对 CLOSED 状态抛出 HTTPException"""
        with pytest.raises(HTTPException) as exc_info:
            WorkOrderStateMachine.validate_editable(WorkOrderStatus.CLOSED)

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "无法修改" in exc_info.value.detail
        assert WorkOrderStatus.CLOSED.value in exc_info.value.detail

    def test_validate_editable_raises_exception_for_cancelled(self):
        """validate_editable 对 CANCELLED 状态抛出 HTTPException"""
        with pytest.raises(HTTPException) as exc_info:
            WorkOrderStateMachine.validate_editable(WorkOrderStatus.CANCELLED)

        assert exc_info.value.status_code == status.HTTP_400_BAD_REQUEST
        assert "无法修改" in exc_info.value.detail
        assert WorkOrderStatus.CANCELLED.value in exc_info.value.detail


class TestWorkOrderFullFlowTransitions:
    """测试工单完整的状态流转流程"""

    def test_full_work_order_flow_is_valid(self):
        """测试完整的工单状态流转流程：PENDING -> ASSIGNED -> PROCESSING -> DONE -> CLOSED"""
        flow = [
            (WorkOrderStatus.PENDING, WorkOrderStatus.ASSIGNED),
            (WorkOrderStatus.ASSIGNED, WorkOrderStatus.PROCESSING),
            (WorkOrderStatus.PROCESSING, WorkOrderStatus.DONE),
            (WorkOrderStatus.DONE, WorkOrderStatus.CLOSED),
        ]

        for from_status, to_status in flow:
            assert WorkOrderStateMachine.can_transition(from_status, to_status), \
                f"状态转换 {from_status.value} -> {to_status.value} 应该是有效的"
