#!/bin/bash

set -e

echo "Checking PostgreSQL data directory..."
if [ ! -f /var/lib/postgresql/data/PG_VERSION ]; then
    echo "Initializing PostgreSQL database cluster..."
    mkdir -p /var/lib/postgresql/data
    chown -R postgres:postgres /var/lib/postgresql/data
    su postgres -c "/usr/lib/postgresql/15/bin/initdb -D /var/lib/postgresql/data"
    echo "host all all 0.0.0.0/0 trust" >> /var/lib/postgresql/data/pg_hba.conf
    echo "listen_addresses='*'" >> /var/lib/postgresql/data/postgresql.conf
fi

echo "Starting PostgreSQL..."
mkdir -p /var/log/postgresql
chown postgres:postgres /var/log/postgresql
su postgres -c "/usr/lib/postgresql/15/bin/pg_ctl -D /var/lib/postgresql/data -l /var/log/postgresql/postgresql.log start"

echo "Waiting for PostgreSQL to be ready..."
for i in {1..30}; do
    if su postgres -c "pg_isready -q"; then
        echo "PostgreSQL is ready!"
        break
    fi
    if [ "$i" -eq 30 ]; then
        echo "PostgreSQL failed to start"
        cat /var/log/postgresql/postgresql.log 2>/dev/null || echo "No log file found"
        exit 1
    fi
    sleep 1
done

echo "Setting up postgres user password..."
su postgres -c "psql -c \"ALTER USER postgres PASSWORD 'postgres';\""

echo "Creating database if not exists..."
DB_EXISTS=$(su postgres -c "psql -t -c \"SELECT 1 FROM pg_database WHERE datname = 'smart_park_mvp';\"")
if [ -z "$(echo "$DB_EXISTS" | tr -d ' ')" ]; then
    su postgres -c "createdb smart_park_mvp"
    echo "Database created: smart_park_mvp"
else
    echo "Database already exists: smart_park_mvp"
fi

echo "Running database setup..."
cd /app
export DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/smart_park_mvp"
export SECRET_KEY="docker-secret-key-2026"

python3 -c "
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine

async def init_db():
    engine = create_async_engine('postgresql+asyncpg://postgres:postgres@localhost:5432/smart_park_mvp')
    from app.models import User, Facility, InspectionTask, InspectionRecord, WorkOrder, AttachmentMock, AuditLog
    from app.core.database import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await engine.dispose()

asyncio.run(init_db())
"

echo "Seeding initial data..."
python3 -m scripts.seed_data

echo "Starting API server..."
uvicorn app.main:app --host 0.0.0.0 --port 8000