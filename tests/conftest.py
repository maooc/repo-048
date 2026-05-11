from datetime import datetime, timezone
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import get_password_hash, create_access_token
from app.main import app
from app.models import (
    Facility,
    FacilityStatus,
    User,
    UserRole,
    WorkOrder,
    WorkOrderStatus,
)


@pytest.fixture(scope="session")
def test_db_url():
    return "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def engine(test_db_url):
    return create_async_engine(
        test_db_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


@pytest.fixture(scope="session")
def TestingSessionLocal(engine):
    return async_sessionmaker(
        autocommit=False, 
        autoflush=False, 
        bind=engine, 
        class_=AsyncSession,
        expire_on_commit=False,
    )


@pytest_asyncio.fixture(scope="function")
async def setup_db(engine, TestingSessionLocal):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with TestingSessionLocal() as session:
        yield session
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture(scope="function")
async def db_session(setup_db):
    yield setup_db


@pytest_asyncio.fixture(scope="function")
async def property_manager_user(db_session: AsyncSession):
    user = User(
        username="pm_test",
        email="pm@test.com",
        full_name="物业经理测试",
        role=UserRole.PROPERTY_MANAGER,
        hashed_password=get_password_hash("testpass123"),
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def maintenance_engineer_user(db_session: AsyncSession):
    user = User(
        username="me_test",
        email="me@test.com",
        full_name="维修工程师测试",
        role=UserRole.MAINTENANCE_ENGINEER,
        hashed_password=get_password_hash("testpass123"),
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def another_engineer_user(db_session: AsyncSession):
    user = User(
        username="me_another",
        email="another@test.com",
        full_name="另一位工程师",
        role=UserRole.MAINTENANCE_ENGINEER,
        hashed_password=get_password_hash("testpass123"),
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def test_facility(db_session: AsyncSession):
    facility = Facility(
        name="测试设施",
        code="TEST-001",
        description="用于测试的设施",
        location="A栋1层",
        status=FacilityStatus.NORMAL,
    )
    db_session.add(facility)
    await db_session.commit()
    await db_session.refresh(facility)
    return facility


@pytest_asyncio.fixture(scope="function")
async def pending_work_order(db_session: AsyncSession, test_facility: Facility):
    work_order = WorkOrder(
        title="测试维修工单",
        description="需要维修的问题描述",
        facility_id=test_facility.id,
        status=WorkOrderStatus.PENDING,
        priority=1,
    )
    db_session.add(work_order)
    await db_session.commit()
    await db_session.refresh(work_order)
    return work_order


@pytest_asyncio.fixture(scope="function")
async def assigned_work_order(
    db_session: AsyncSession,
    test_facility: Facility,
    maintenance_engineer_user: User,
):
    work_order = WorkOrder(
        title="已派单工单",
        description="已指派工程师的工单",
        facility_id=test_facility.id,
        status=WorkOrderStatus.ASSIGNED,
        priority=1,
        assigned_to_id=maintenance_engineer_user.id,
        assigned_at=datetime.now(timezone.utc),
    )
    db_session.add(work_order)
    await db_session.commit()
    await db_session.refresh(work_order)
    return work_order


@pytest_asyncio.fixture(scope="function")
async def processing_work_order(
    db_session: AsyncSession,
    test_facility: Facility,
    maintenance_engineer_user: User,
):
    work_order = WorkOrder(
        title="处理中工单",
        description="正在处理的工单",
        facility_id=test_facility.id,
        status=WorkOrderStatus.PROCESSING,
        priority=1,
        assigned_to_id=maintenance_engineer_user.id,
        assigned_at=datetime.now(timezone.utc),
        started_at=datetime.now(timezone.utc),
    )
    db_session.add(work_order)
    await db_session.commit()
    await db_session.refresh(work_order)
    return work_order


@pytest_asyncio.fixture(scope="function")
async def done_work_order(
    db_session: AsyncSession,
    test_facility: Facility,
    maintenance_engineer_user: User,
):
    work_order = WorkOrder(
        title="已完成工单",
        description="已完成维修的工单",
        facility_id=test_facility.id,
        status=WorkOrderStatus.DONE,
        priority=1,
        assigned_to_id=maintenance_engineer_user.id,
        assigned_at=datetime.now(timezone.utc),
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        resolution="维修完成，问题已解决",
    )
    db_session.add(work_order)
    await db_session.commit()
    await db_session.refresh(work_order)
    return work_order


@pytest_asyncio.fixture(scope="function")
async def closed_work_order(
    db_session: AsyncSession,
    test_facility: Facility,
    maintenance_engineer_user: User,
):
    work_order = WorkOrder(
        title="已关闭工单",
        description="已验收关闭的工单",
        facility_id=test_facility.id,
        status=WorkOrderStatus.CLOSED,
        priority=1,
        assigned_to_id=maintenance_engineer_user.id,
        assigned_at=datetime.now(timezone.utc),
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        closed_at=datetime.now(timezone.utc),
        resolution="维修完成",
    )
    db_session.add(work_order)
    await db_session.commit()
    await db_session.refresh(work_order)
    return work_order


def get_auth_token(user: User):
    return create_access_token(subject=user.id)


@pytest_asyncio.fixture(scope="function")
async def async_client(db_session: AsyncSession):
    async def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        yield client
    
    app.dependency_overrides.clear()
