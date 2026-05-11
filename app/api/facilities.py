from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import CurrentUserDep
from app.core.database import get_db
from app.models import Facility
from app.schemas import FacilityResponse

router = APIRouter(prefix="/facilities", tags=["设施管理"])


@router.get("", response_model=list[FacilityResponse])
async def list_facilities(
    current_user: CurrentUserDep,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> list[Facility]:
    result = await db.execute(select(Facility).order_by(Facility.name))
    return list(result.scalars().all())
