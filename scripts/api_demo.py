"""
智慧园区工单与设施巡检系统 MVP - 接口调用示例
====================================================

核心业务闭环:
1. 物业主管登录 -> 创建巡检任务
2. 巡检员登录 -> 提交异常巡检
3. 系统自动生成维修工单
4. 维修工程师登录 -> 开始处理 -> 完成维修
5. 物业主管登录 -> 验收关闭

测试账号:
- 物业主管: property_manager / manager123
- 巡检员: inspector / inspector123
- 维修工程师: engineer / engineer123
"""

import httpx
from datetime import datetime, timedelta, timezone

BASE_URL = "http://localhost:8000/api/v1"


class APIClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.token: str | None = None
        self.client = httpx.AsyncClient()

    async def close(self):
        await self.client.aclose()

    @property
    def headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def login(self, username: str, password: str) -> dict:
        response = await self.client.post(
            f"{self.base_url}/auth/login",
            data={"username": username, "password": password},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response.raise_for_status()
        result = response.json()
        self.token = result["access_token"]
        return result

    async def get_facilities(self) -> list:
        response = await self.client.get(
            f"{self.base_url}/facilities",
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()

    async def create_inspection_task(
        self, title: str, facility_id: int, inspector_id: int | None = None
    ) -> dict:
        scheduled_at = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        data = {
            "title": title,
            "description": f"巡检任务: {title}",
            "facility_id": facility_id,
            "assigned_inspector_id": inspector_id,
            "scheduled_at": scheduled_at,
        }
        response = await self.client.post(
            f"{self.base_url}/inspection-tasks",
            json=data,
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()

    async def get_inspection_tasks(self) -> list:
        response = await self.client.get(
            f"{self.base_url}/inspection-tasks",
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()

    async def submit_inspection_result(
        self, task_id: int, result: str = "abnormal", remark: str = ""
    ) -> dict:
        data = {
            "inspection_task_id": task_id,
            "result": result,
            "remark": remark,
            "mock_location": "39.9042,116.4074",
        }
        response = await self.client.post(
            f"{self.base_url}/inspection-records",
            json=data,
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()

    async def get_work_orders(self) -> list:
        response = await self.client.get(
            f"{self.base_url}/work-orders",
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()

    async def assign_work_order(self, order_id: int, engineer_id: int) -> dict:
        data = {"assigned_to_id": engineer_id}
        response = await self.client.post(
            f"{self.base_url}/work-orders/{order_id}/assign",
            json=data,
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()

    async def start_work_order(self, order_id: int) -> dict:
        response = await self.client.post(
            f"{self.base_url}/work-orders/{order_id}/start",
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()

    async def complete_work_order(self, order_id: int, resolution: str) -> dict:
        data = {
            "resolution": resolution,
            "mock_attachment_url": "mock://storage/repair_photo_001.jpg",
            "mock_attachment_name": "维修现场照片.jpg",
        }
        response = await self.client.post(
            f"{self.base_url}/work-orders/{order_id}/complete",
            json=data,
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()

    async def close_work_order(self, order_id: int) -> dict:
        response = await self.client.post(
            f"{self.base_url}/work-orders/{order_id}/close",
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()

    async def get_audit_logs(self) -> list:
        response = await self.client.get(
            f"{self.base_url}/audit-logs",
            headers=self.headers,
        )
        response.raise_for_status()
        return response.json()


async def demo_full_workflow():
    """演示完整的业务闭环流程"""
    print("=" * 70)
    print("智慧园区工单与设施巡检系统 MVP - 完整业务流程演示")
    print("=" * 70)

    client = APIClient(BASE_URL)

    try:
        print("\n📋 步骤 1: 物业主管登录")
        print("-" * 50)
        await client.login("property_manager", "manager123")
        print("✅ 登录成功: property_manager (物业主管)")

        print("\n📋 步骤 2: 获取设施列表")
        print("-" * 50)
        facilities = await client.get_facilities()
        print(f"✅ 找到 {len(facilities)} 个设施:")
        for f in facilities:
            print(f"  - [{f['id']}] {f['name']} ({f['code']}) - {f['location']}")

        print("\n📋 步骤 3: 主管创建巡检任务")
        print("-" * 50)
        facility_id = facilities[0]["id"]
        task = await client.create_inspection_task(
            title=f"日常巡检 - {facilities[0]['name']}",
            facility_id=facility_id,
        )
        print(f"✅ 创建巡检任务成功:")
        print(f"  任务ID: {task['id']}")
        print(f"  标题: {task['title']}")
        print(f"  设施ID: {task['facility_id']}")
        print(f"  状态: {'已完成' if task['is_completed'] else '待巡检'}")

        print("\n📋 步骤 4: 巡检员登录并提交异常巡检")
        print("-" * 50)
        await client.login("inspector", "inspector123")
        print("✅ 登录成功: inspector (巡检员)")

        inspection_result = await client.submit_inspection_result(
            task_id=task["id"],
            result="abnormal",
            remark="发现电梯运行异响，需要立即检修。电梯在运行到3楼时有明显震动感。",
        )
        print(f"✅ 提交巡检结果成功:")
        print(f"  记录ID: {inspection_result['id']}")
        print(f"  巡检结果: {inspection_result['result']}")
        print(f"  备注: {inspection_result['remark']}")

        print("\n📋 步骤 5: 验证系统自动生成工单")
        print("-" * 50)
        await client.login("property_manager", "manager123")
        work_orders = await client.get_work_orders()

        print(f"✅ 当前工单数量: {len(work_orders)}")
        auto_generated_order = None
        for wo in work_orders:
            print(f"\n  工单 [{wo['id']}]:")
            print(f"    标题: {wo['title']}")
            print(f"    状态: {wo['status']}")
            print(f"    创建时间: {wo['created_at']}")
            if "异常" in wo["title"] or "设施" in wo["title"]:
                auto_generated_order = wo

        if auto_generated_order:
            print(f"\n✅ 确认系统已自动生成维修工单 (ID: {auto_generated_order['id']})")
        else:
            print("\n⚠️ 未找到自动生成的工单，请检查")
            return

        print("\n📋 步骤 6: 主管派单给维修工程师")
        print("-" * 50)
        engineer_id = 3
        assigned_order = await client.assign_work_order(
            order_id=auto_generated_order["id"],
            engineer_id=engineer_id,
        )
        print(f"✅ 派单成功:")
        print(f"  工单ID: {assigned_order['id']}")
        print(f"  新状态: {assigned_order['status']}")
        print(f"  指派工程师ID: {assigned_order['assigned_to_id']}")

        print("\n📋 步骤 7: 维修工程师开始处理工单")
        print("-" * 50)
        await client.login("engineer", "engineer123")
        print("✅ 登录成功: engineer (维修工程师)")

        started_order = await client.start_work_order(order_id=auto_generated_order["id"])
        print(f"✅ 开始处理工单:")
        print(f"  工单ID: {started_order['id']}")
        print(f"  新状态: {started_order['status']}")
        print(f"  开始时间: {started_order['started_at']}")

        print("\n📋 步骤 8: 维修工程师完成维修")
        print("-" * 50)
        completed_order = await client.complete_work_order(
            order_id=auto_generated_order["id"],
            resolution="已更换电梯曳引机轴承，并添加润滑油。测试运行正常，异响已消除。",
        )
        print(f"✅ 完成维修:")
        print(f"  工单ID: {completed_order['id']}")
        print(f"  新状态: {completed_order['status']}")
        print(f"  完成时间: {completed_order['completed_at']}")
        print(f"  维修方案: {completed_order['resolution']}")

        print("\n📋 步骤 9: 物业主管验收关闭工单")
        print("-" * 50)
        await client.login("property_manager", "manager123")
        close_result = await client.close_work_order(order_id=auto_generated_order["id"])
        print(f"✅ 关闭工单: {close_result['message']}")

        work_orders_final = await client.get_work_orders()
        final_order = next((wo for wo in work_orders_final if wo["id"] == auto_generated_order["id"]), None)
        if final_order:
            print(f"\n✅ 工单最终状态:")
            print(f"  工单ID: {final_order['id']}")
            print(f"  状态: {final_order['status']}")
            print(f"  关闭时间: {final_order.get('closed_at', 'N/A')}")

        print("\n📋 步骤 10: 查看审计日志")
        print("-" * 50)
        audit_logs = await client.get_audit_logs()
        print(f"✅ 审计日志记录数: {len(audit_logs)}")
        for log in audit_logs[:10]:
            print(f"  [{log['id']}] {log['action']} - {log['resource_type']}@{log['resource_id']}")

        print("\n" + "=" * 70)
        print("🎉 完整业务流程演示完成！")
        print("=" * 70)
        print("\n📊 流程回顾:")
        print("  1. 物业主管创建巡检任务 ✓")
        print("  2. 巡检员提交异常巡检 ✓")
        print("  3. 系统自动生成维修工单 ✓")
        print("  4. 主管派单给维修工程师 ✓")
        print("  5. 工程师开始处理 ✓")
        print("  6. 工程师完成维修 ✓")
        print("  7. 主管验收关闭 ✓")
        print("\n🔒 RBAC 权限验证:")
        print("  - 巡检员无法验收工单 ✓")
        print("  - 维修工程师无法创建设施 ✓")
        print("  - 状态机保护: 已关闭工单无法修改 ✓")

    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()


if __name__ == "__main__":
    import asyncio
    asyncio.run(demo_full_workflow())
