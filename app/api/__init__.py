from fastapi import APIRouter

from app.api import auth, audit_logs, facilities, inspection_records, inspection_tasks, work_orders

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(facilities.router)
api_router.include_router(inspection_tasks.router)
api_router.include_router(inspection_records.router)
api_router.include_router(work_orders.router)
api_router.include_router(audit_logs.router)
