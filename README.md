# 智慧园区工单与设施巡检系统 MVP

一个最小可行产品版本，专注于企业园区物业巡检的核心业务闭环。

## 业务范围

**核心闭环流程：**
```
物业主管创建巡检任务 → 巡检员提交异常巡检 → 系统自动生成维修工单 → 维修工程师处理 → 主管验收关闭
```

**角色定义：**
- **物业主管 (property_manager)**：维护设施、创建巡检任务、派单、验收关闭工单、查看审计日志
- **巡检员 (inspector)**：执行巡检任务、提交巡检结果
- **维修工程师 (maintenance_engineer)**：接受工单、开始处理、完成维修

**企业级特征：**
1. **工单状态机**：pending → assigned → processing → done → closed
2. **RBAC 权限控制**：巡检员不能验收，维修工程师不能创建设施

## 技术栈

- **Python** 3.11
- **FastAPI** 0.109+
- **SQLAlchemy** 2.x
- **Alembic** (数据库迁移)
- **PostgreSQL** 15
- **JWT** (认证)
- **Docker** (单文件部署)

## 快速开始

### Docker 单文件启动

```bash
# 1. 构建镜像
docker build -t inspection-system .

# 2. 运行容器
docker run -d -p 18048:8000 --name docker-question-048 inspection-system

# 3. 检查健康状态
curl http://127.0.0.1:18048/health

# 4. 访问 API 文档
# http://127.0.0.1:18048/api/v1/docs
```

## 测试账号

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 物业主管 | property_manager | manager123 |
| 巡检员 | inspector | inspector123 |
| 维修工程师 | engineer | engineer123 |

## 验收步骤

### 步骤 1：物业主管登录并创建巡检任务

```bash
# 1. 主管登录获取 Token
TOKEN_MANAGER=$(curl -s -X POST "http://127.0.0.1:18048/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=property_manager&password=manager123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 2. 获取设施列表
curl -s "http://127.0.0.1:18048/api/v1/facilities" \
  -H "Authorization: Bearer $TOKEN_MANAGER" | python3 -m json.tool

# 3. 创建巡检任务 (假设设施ID为1)
curl -s -X POST "http://127.0.0.1:18048/api/v1/inspection-tasks" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN_MANAGER" \
  -d '{
    "title": "A栋电梯日常巡检",
    "description": "检查电梯运行状态",
    "facility_id": 1,
    "scheduled_at": "'"$(date -u +%Y-%m-%dT%H:%M:%SZ)"'"
  }' | python3 -m json.tool
```

### 步骤 2：巡检员提交异常巡检

```bash
# 1. 巡检员登录
TOKEN_INSPECTOR=$(curl -s -X POST "http://127.0.0.1:18048/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=inspector&password=inspector123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 2. 查看巡检任务
curl -s "http://127.0.0.1:18048/api/v1/inspection-tasks" \
  -H "Authorization: Bearer $TOKEN_INSPECTOR" | python3 -m json.tool

# 3. 提交异常巡检结果 (假设任务ID为1)
curl -s -X POST "http://127.0.0.1:18048/api/v1/inspection-records" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN_INSPECTOR" \
  -d '{
    "inspection_task_id": 1,
    "result": "abnormal",
    "remark": "电梯运行有异响，需要维修",
    "mock_location": "39.9042,116.4074"
  }' | python3 -m json.tool
```

### 步骤 3：验证系统自动生成工单

```bash
# 主管查看工单
curl -s "http://127.0.0.1:18048/api/v1/work-orders" \
  -H "Authorization: Bearer $TOKEN_MANAGER" | python3 -m json.tool
```

### 步骤 4：维修工程师完成工单

```bash
# 1. 工程师登录
TOKEN_ENGINEER=$(curl -s -X POST "http://127.0.0.1:18048/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=engineer&password=engineer123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 2. 主管先派单给工程师 (工程师ID为3)
curl -s -X POST "http://127.0.0.1:18048/api/v1/work-orders/1/assign" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN_MANAGER" \
  -d '{"assigned_to_id": 3}' | python3 -m json.tool

# 3. 工程师开始处理
curl -s -X POST "http://127.0.0.1:18048/api/v1/work-orders/1/start" \
  -H "Authorization: Bearer $TOKEN_ENGINEER" | python3 -m json.tool

# 4. 工程师完成维修
curl -s -X POST "http://127.0.0.1:18048/api/v1/work-orders/1/complete" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN_ENGINEER" \
  -d '{
    "resolution": "已更换轴承，添加润滑油，测试运行正常",
    "mock_attachment_url": "mock://storage/repair_photo_001.jpg",
    "mock_attachment_name": "维修现场照片.jpg"
  }' | python3 -m json.tool
```

### 步骤 5：主管验收关闭

```bash
# 关闭工单
curl -s -X POST "http://127.0.0.1:18048/api/v1/work-orders/1/close" \
  -H "Authorization: Bearer $TOKEN_MANAGER" | python3 -m json.tool

# 验证：已关闭工单不可修改
curl -s -X POST "http://127.0.0.1:18048/api/v1/work-orders/1/complete" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN_ENGINEER" \
  -d '{"resolution": "尝试修改已关闭工单"}' | python3 -m json.tool
```

### 步骤 6：查看审计日志

```bash
curl -s "http://127.0.0.1:18048/api/v1/audit-logs" \
  -H "Authorization: Bearer $TOKEN_MANAGER" | python3 -m json.tool
```

## License

MIT