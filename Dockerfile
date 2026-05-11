FROM postgres:15-bookworm

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV PGDATA=/var/lib/postgresql/data
ENV POSTGRES_USER=postgres
ENV POSTGRES_PASSWORD=postgres
ENV POSTGRES_DB=smart_park_mvp
ENV DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/smart_park_mvp
ENV SECRET_KEY=docker-secret-key-2026

RUN apt-get update && apt-get install -y --no-install-recommends --fix-missing \
    python3 \
    python3-pip \
    python3-dev \
    libpq-dev \
    git \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m pip install --upgrade pip --break-system-packages

WORKDIR /app

COPY pyproject.toml ./

RUN pip install --no-cache-dir --break-system-packages hatchling && \
    pip install --no-cache-dir --break-system-packages "fastapi>=0.109.0" \
    "uvicorn[standard]>=0.27.0" \
    "sqlalchemy>=2.0.25" \
    "alembic>=1.13.1" \
    "asyncpg>=0.29.0" \
    "python-jose[cryptography]>=3.3.0" \
    "passlib[bcrypt]>=1.7.4" \
    "python-multipart>=0.0.6" \
    "pydantic[email]>=2.5.0" \
    "pydantic-settings>=2.1.0" \
    "httpx>=0.26.0" \
    "pytest>=7.4.0" \
    "pytest-asyncio>=0.23.0"

COPY . .

RUN git config --global init.defaultBranch main && \
    git config --global user.email "docker@local.dev" && \
    git config --global user.name "Docker" && \
    git init && \
    git add -A && \
    git commit -m "Initial baseline" && \
    echo "__pycache__/" >> .gitignore && \
    echo "*.pyc" >> .gitignore && \
    echo "*.pyo" >> .gitignore && \
    git add .gitignore && \
    git commit --amend --no-edit

COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["docker-entrypoint.sh"]