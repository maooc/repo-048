from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import PropertyManagerDep
from app.core.database import get_db
from app.models import AuditLog
from app.schemas import AuditLogResponse

router = APIRouter(prefix="/audit-logs", tags=["审计日志"])


@router.get("", response_model=list[AuditLogResponse])
async def list_audit_logs(
    current_user: PropertyManagerDep,
    db: Annotated[AsyncSession, Depends(get_db)],
    action: str | None = Query(None, description="操作类型过滤"),
    resource_type: str | None = Query(None, description="资源类型过滤"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量限制"),
) -> list[AuditLog]:
    query = select(AuditLog)

    if action:
        query = query.where(AuditLog.action == action)
    if resource_type:
        query = query.where(AuditLog.resource_type == resource_type)

    query = query.order_by(AuditLog.created_at.desc()).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())
