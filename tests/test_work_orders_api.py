import pytest
from httpx import AsyncClient

from app.models import (
    User,
    WorkOrder,
    WorkOrderStatus,
)
from tests.conftest import get_auth_token


API_PREFIX = "/api/v1/work-orders"


class TestWorkOrderAssignment:
    """测试工单派单功能"""

    @pytest.mark.asyncio
    async def test_property_manager_can_assign_work_order(
        self,
        async_client: AsyncClient,
        property_manager_user: User,
        maintenance_engineer_user: User,
        pending_work_order: WorkOrder,
    ):
        """物业经理可以将 pending 状态的工单派单给维修工程师"""
        token = get_auth_token(property_manager_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{pending_work_order.id}/assign",
            json={"assigned_to_id": maintenance_engineer_user.id},
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == WorkOrderStatus.ASSIGNED.value
        assert data["assigned_to_id"] == maintenance_engineer_user.id
        assert data["assigned_at"] is not None

    @pytest.mark.asyncio
    async def test_engineer_cannot_assign_work_order(
        self,
        async_client: AsyncClient,
        maintenance_engineer_user: User,
        pending_work_order: WorkOrder,
    ):
        """维修工程师不能执行派单操作（需要物业经理角色）"""
        token = get_auth_token(maintenance_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{pending_work_order.id}/assign",
            json={"assigned_to_id": maintenance_engineer_user.id},
            headers=headers,
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_assign_to_non_engineer_returns_error(
        self,
        async_client: AsyncClient,
        property_manager_user: User,
        pending_work_order: WorkOrder,
    ):
        """指派给非维修工程师角色的用户会返回错误"""
        token = get_auth_token(property_manager_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{pending_work_order.id}/assign",
            json={"assigned_to_id": property_manager_user.id},
            headers=headers,
        )

        assert response.status_code == 400
        assert "维修工程师无效" in response.json()["detail"]


class TestWorkOrderStartProcessing:
    """测试工单开始处理功能"""

    @pytest.mark.asyncio
    async def test_assigned_engineer_can_start_assigned_work_order(
        self,
        async_client: AsyncClient,
        maintenance_engineer_user: User,
        assigned_work_order: WorkOrder,
    ):
        """被指派的工程师可以开始处理已派单的工单"""
        token = get_auth_token(maintenance_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{assigned_work_order.id}/start",
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == WorkOrderStatus.PROCESSING.value
        assert data["started_at"] is not None

    @pytest.mark.asyncio
    async def test_unassigned_engineer_cannot_start_work_order(
        self,
        async_client: AsyncClient,
        another_engineer_user: User,
        assigned_work_order: WorkOrder,
    ):
        """未被指派的工程师不能开始处理工单"""
        token = get_auth_token(another_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{assigned_work_order.id}/start",
            headers=headers,
        )

        assert response.status_code == 403
        assert "您不是该工单的指派人" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_cannot_start_pending_work_order(
        self,
        async_client: AsyncClient,
        maintenance_engineer_user: User,
        pending_work_order: WorkOrder,
    ):
        """不能开始处理 pending 状态（未派单）的工单 - 工程师无权处理未指派给他的工单"""
        token = get_auth_token(maintenance_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{pending_work_order.id}/start",
            headers=headers,
        )

        assert response.status_code == 403
        assert "您不是该工单的指派人" in response.json()["detail"]


class TestWorkOrderComplete:
    """测试工单完成维修功能"""

    @pytest.mark.asyncio
    async def test_assigned_engineer_can_complete_processing_work_order(
        self,
        async_client: AsyncClient,
        maintenance_engineer_user: User,
        processing_work_order: WorkOrder,
    ):
        """被指派的工程师可以完成处理中的工单"""
        token = get_auth_token(maintenance_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}
        resolution_text = "问题已修复，设备恢复正常运行"

        response = await async_client.post(
            f"{API_PREFIX}/{processing_work_order.id}/complete",
            json={"resolution": resolution_text},
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == WorkOrderStatus.DONE.value
        assert data["completed_at"] is not None
        assert data["resolution"] == resolution_text

    @pytest.mark.asyncio
    async def test_unassigned_engineer_cannot_complete_work_order(
        self,
        async_client: AsyncClient,
        another_engineer_user: User,
        processing_work_order: WorkOrder,
    ):
        """未被指派的工程师不能完成工单"""
        token = get_auth_token(another_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{processing_work_order.id}/complete",
            json={"resolution": "维修完成"},
            headers=headers,
        )

        assert response.status_code == 403
        assert "您不是该工单的指派人" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_cannot_complete_pending_work_order(
        self,
        async_client: AsyncClient,
        maintenance_engineer_user: User,
        pending_work_order: WorkOrder,
    ):
        """不能直接完成 pending 状态的工单 - 工程师无权处理未指派给他的工单"""
        token = get_auth_token(maintenance_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{pending_work_order.id}/complete",
            json={"resolution": "维修完成"},
            headers=headers,
        )

        assert response.status_code == 403
        assert "您不是该工单的指派人" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_cannot_complete_assigned_work_order(
        self,
        async_client: AsyncClient,
        maintenance_engineer_user: User,
        assigned_work_order: WorkOrder,
    ):
        """不能直接完成 assigned 状态的工单（需要先 start）"""
        token = get_auth_token(maintenance_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{assigned_work_order.id}/complete",
            json={"resolution": "维修完成"},
            headers=headers,
        )

        assert response.status_code == 400


class TestWorkOrderClose:
    """测试工单验收关闭功能"""

    @pytest.mark.asyncio
    async def test_property_manager_can_close_done_work_order(
        self,
        async_client: AsyncClient,
        property_manager_user: User,
        done_work_order: WorkOrder,
    ):
        """物业经理可以验收关闭已完成的工单"""
        token = get_auth_token(property_manager_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{done_work_order.id}/close",
            headers=headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "工单已关闭" in data["message"]

    @pytest.mark.asyncio
    async def test_engineer_cannot_close_work_order(
        self,
        async_client: AsyncClient,
        maintenance_engineer_user: User,
        done_work_order: WorkOrder,
    ):
        """维修工程师不能关闭工单"""
        token = get_auth_token(maintenance_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{done_work_order.id}/close",
            headers=headers,
        )

        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_cannot_close_pending_work_order(
        self,
        async_client: AsyncClient,
        property_manager_user: User,
        pending_work_order: WorkOrder,
    ):
        """不能直接关闭 pending 状态的工单"""
        token = get_auth_token(property_manager_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{pending_work_order.id}/close",
            headers=headers,
        )

        assert response.status_code == 400


class TestClosedWorkOrderCannotBeModified:
    """测试已关闭工单不能被修改"""

    @pytest.mark.asyncio
    async def test_cannot_assign_closed_work_order(
        self,
        async_client: AsyncClient,
        property_manager_user: User,
        maintenance_engineer_user: User,
        closed_work_order: WorkOrder,
    ):
        """已关闭的工单不能再次派单"""
        token = get_auth_token(property_manager_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{closed_work_order.id}/assign",
            json={"assigned_to_id": maintenance_engineer_user.id},
            headers=headers,
        )

        assert response.status_code == 400
        assert "无法修改" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_cannot_start_closed_work_order(
        self,
        async_client: AsyncClient,
        maintenance_engineer_user: User,
        closed_work_order: WorkOrder,
    ):
        """已关闭的工单不能再次开始处理"""
        token = get_auth_token(maintenance_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{closed_work_order.id}/start",
            headers=headers,
        )

        assert response.status_code == 400
        assert "无法修改" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_cannot_complete_closed_work_order(
        self,
        async_client: AsyncClient,
        maintenance_engineer_user: User,
        closed_work_order: WorkOrder,
    ):
        """已关闭的工单不能再次完成"""
        token = get_auth_token(maintenance_engineer_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{closed_work_order.id}/complete",
            json={"resolution": "再次维修"},
            headers=headers,
        )

        assert response.status_code == 400
        assert "无法修改" in response.json()["detail"]

    @pytest.mark.asyncio
    async def test_cannot_close_closed_work_order(
        self,
        async_client: AsyncClient,
        property_manager_user: User,
        closed_work_order: WorkOrder,
    ):
        """已关闭的工单不能再次关闭"""
        token = get_auth_token(property_manager_user)
        headers = {"Authorization": f"Bearer {token}"}

        response = await async_client.post(
            f"{API_PREFIX}/{closed_work_order.id}/close",
            headers=headers,
        )

        assert response.status_code == 400
        assert "无法修改" in response.json()["detail"]


class TestFullWorkOrderFlow:
    """测试工单完整的状态流转流程"""

    @pytest.mark.asyncio
    async def test_complete_work_order_lifecycle(
        self,
        async_client: AsyncClient,
        property_manager_user: User,
        maintenance_engineer_user: User,
        pending_work_order: WorkOrder,
        test_facility,
    ):
        """测试完整的工单生命周期：PENDING -> ASSIGNED -> PROCESSING -> DONE -> CLOSED"""
        pm_token = get_auth_token(property_manager_user)
        pm_headers = {"Authorization": f"Bearer {pm_token}"}
        engineer_token = get_auth_token(maintenance_engineer_user)
        engineer_headers = {"Authorization": f"Bearer {engineer_token}"}

        order_id = pending_work_order.id

        # Step 1: 派单 (PENDING -> ASSIGNED)
        response = await async_client.post(
            f"{API_PREFIX}/{order_id}/assign",
            json={"assigned_to_id": maintenance_engineer_user.id},
            headers=pm_headers,
        )
        assert response.status_code == 200
        assert response.json()["status"] == WorkOrderStatus.ASSIGNED.value

        # Step 2: 开始处理 (ASSIGNED -> PROCESSING)
        response = await async_client.post(
            f"{API_PREFIX}/{order_id}/start",
            headers=engineer_headers,
        )
        assert response.status_code == 200
        assert response.json()["status"] == WorkOrderStatus.PROCESSING.value

        # Step 3: 完成维修 (PROCESSING -> DONE)
        response = await async_client.post(
            f"{API_PREFIX}/{order_id}/complete",
            json={"resolution": "维修完成，设备已恢复正常"},
            headers=engineer_headers,
        )
        assert response.status_code == 200
        assert response.json()["status"] == WorkOrderStatus.DONE.value

        # Step 4: 验收关闭 (DONE -> CLOSED)
        response = await async_client.post(
            f"{API_PREFIX}/{order_id}/close",
            headers=pm_headers,
        )
        assert response.status_code == 200
        assert "工单已关闭" in response.json()["message"]

    @pytest.mark.asyncio
    async def test_non_existent_work_order_returns_404(
        self,
        async_client: AsyncClient,
        property_manager_user: User,
        maintenance_engineer_user: User,
    ):
        """测试不存在的工单返回 404"""
        pm_token = get_auth_token(property_manager_user)
        pm_headers = {"Authorization": f"Bearer {pm_token}"}
        engineer_token = get_auth_token(maintenance_engineer_user)
        engineer_headers = {"Authorization": f"Bearer {engineer_token}"}
        non_existent_order_id = 99999

        # Test assign
        response = await async_client.post(
            f"{API_PREFIX}/{non_existent_order_id}/assign",
            json={"assigned_to_id": maintenance_engineer_user.id},
            headers=pm_headers,
        )
        assert response.status_code == 404

        # Test start
        response = await async_client.post(
            f"{API_PREFIX}/{non_existent_order_id}/start",
            headers=engineer_headers,
        )
        assert response.status_code == 404

        # Test complete
        response = await async_client.post(
            f"{API_PREFIX}/{non_existent_order_id}/complete",
            json={"resolution": "test"},
            headers=engineer_headers,
        )
        assert response.status_code == 404

        # Test close
        response = await async_client.post(
            f"{API_PREFIX}/{non_existent_order_id}/close",
            headers=pm_headers,
        )
        assert response.status_code == 404
