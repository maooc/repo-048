"""Seed data script for development."""
import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.security import get_password_hash
from app.models import (
    Facility,
    FacilityStatus,
    User,
    UserRole,
)

engine = create_async_engine(settings.database_url, echo=True)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


TEST_USERS = [
    {
        "username": "property_manager",
        "email": "manager@park.com",
        "password": "manager123",
        "full_name": "张主管",
        "role": UserRole.PROPERTY_MANAGER,
        "phone": "13800138001",
    },
    {
        "username": "inspector",
        "email": "inspector@park.com",
        "password": "inspector123",
        "full_name": "李巡检",
        "role": UserRole.INSPECTOR,
        "phone": "13800138002",
    },
    {
        "username": "engineer",
        "email": "engineer@park.com",
        "password": "engineer123",
        "full_name": "王工程师",
        "role": UserRole.MAINTENANCE_ENGINEER,
        "phone": "13800138003",
    },
]

TEST_FACILITIES = [
    {
        "name": "A栋电梯-1号",
        "code": "FAC-001",
        "description": "A栋一楼主电梯",
        "location": "A栋1楼大厅东侧",
        "status": FacilityStatus.NORMAL,
        "qr_code_url": "mock://qrcode/fac-001",
    },
    {
        "name": "A栋消防系统",
        "code": "FAC-002",
        "description": "A栋消防报警及喷淋系统",
        "location": "A栋各楼层",
        "status": FacilityStatus.NORMAL,
        "qr_code_url": "mock://qrcode/fac-002",
    },
    {
        "name": "B栋中央空调",
        "code": "FAC-003",
        "description": "B栋中央空调主机",
        "location": "B栋楼顶机房",
        "status": FacilityStatus.NORMAL,
        "qr_code_url": "mock://qrcode/fac-003",
    },
    {
        "name": "停车场道闸-入口",
        "code": "FAC-004",
        "description": "园区主入口停车场道闸",
        "location": "园区南门入口",
        "status": FacilityStatus.NORMAL,
        "qr_code_url": "mock://qrcode/fac-004",
    },
    {
        "name": "监控中心大屏",
        "code": "FAC-005",
        "description": "安保监控中心显示大屏",
        "location": "1号楼监控室",
        "status": FacilityStatus.NORMAL,
        "qr_code_url": "mock://qrcode/fac-005",
    },
]


async def seed_data():
    print("Starting data seeding...")

    async with async_session() as session:
        print("Creating users...")
        for user_data in TEST_USERS:
            result = await session.execute(
                select(User).where(User.username == user_data["username"])
            )
            existing_user = result.scalar_one_or_none()

            if not existing_user:
                new_user = User(
                    username=user_data["username"],
                    email=user_data["email"],
                    hashed_password=get_password_hash(user_data["password"]),
                    full_name=user_data["full_name"],
                    role=user_data["role"],
                    phone=user_data["phone"],
                    is_active=True,
                )
                session.add(new_user)
                print(f"  Created user: {user_data['username']} ({user_data['role'].value})")
            else:
                print(f"  User already exists: {user_data['username']}")

        await session.flush()

        print("Creating facilities...")
        for facility_data in TEST_FACILITIES:
            result = await session.execute(
                select(Facility).where(Facility.code == facility_data["code"])
            )
            existing_facility = result.scalar_one_or_none()

            if not existing_facility:
                new_facility = Facility(
                    name=facility_data["name"],
                    code=facility_data["code"],
                    description=facility_data["description"],
                    location=facility_data["location"],
                    status=facility_data["status"],
                    qr_code_url=facility_data["qr_code_url"],
                )
                session.add(new_facility)
                print(f"  Created facility: {facility_data['name']}")
            else:
                print(f"  Facility already exists: {facility_data['name']}")

        await session.commit()
        print("\nSeeding completed successfully!")
        print("\nTest Accounts:")
        print("=" * 60)
        print(f"物业主管: username='property_manager', password='manager123'")
        print(f"巡检员:   username='inspector', password='inspector123'")
        print(f"维修工程师: username='engineer', password='engineer123'")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(seed_data())
