from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import (
    FacilityStatus,
    InspectionResult,
    UserRole,
    WorkOrderStatus,
)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenPayload(BaseModel):
    sub: int | None = None


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=100)
    phone: str | None = Field(None, max_length=20)
    role: UserRole = UserRole.INSPECTOR


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserLogin(BaseModel):
    username: str
    password: str


class FacilityBase(BaseModel):
    name: str = Field(..., max_length=100)
    code: str = Field(..., max_length=50)
    description: str | None = None
    location: str = Field(..., max_length=200)


class FacilityCreate(FacilityBase):
    pass


class FacilityUpdate(BaseModel):
    name: str | None = Field(None, max_length=100)
    description: str | None = None
    location: str | None = Field(None, max_length=200)
    status: FacilityStatus | None = None


class FacilityResponse(FacilityBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: FacilityStatus
    qr_code_url: str | None = None
    created_at: datetime
    updated_at: datetime


class InspectionTaskBase(BaseModel):
    title: str = Field(..., max_length=200)
    description: str | None = None
    facility_id: int
    assigned_inspector_id: int | None = None
    scheduled_at: datetime


class InspectionTaskCreate(InspectionTaskBase):
    pass


class InspectionTaskResponse(InspectionTaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_completed: bool
    created_by_id: int
    created_at: datetime
    updated_at: datetime


class InspectionRecordBase(BaseModel):
    inspection_task_id: int
    result: InspectionResult
    remark: str | None = None
    mock_location: str | None = Field(None, max_length=200)


class InspectionRecordCreate(InspectionRecordBase):
    pass


class InspectionRecordResponse(InspectionRecordBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    facility_id: int
    inspector_id: int
    submitted_at: datetime


class WorkOrderBase(BaseModel):
    title: str = Field(..., max_length=200)
    description: str | None = None
    facility_id: int
    priority: int = Field(default=1, ge=1, le=5)


class WorkOrderCreate(WorkOrderBase):
    inspection_record_id: int | None = None


class WorkOrderAssign(BaseModel):
    assigned_to_id: int


class WorkOrderComplete(BaseModel):
    resolution: str = Field(..., min_length=1)
    mock_attachment_url: str | None = None
    mock_attachment_name: str | None = None


class WorkOrderResponse(WorkOrderBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: WorkOrderStatus
    inspection_record_id: int | None = None
    assigned_to_id: int | None = None
    created_by_id: int | None = None
    assigned_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    closed_at: datetime | None = None
    resolution: str | None = None
    created_at: datetime
    updated_at: datetime


class AttachmentMockBase(BaseModel):
    mock_url: str = Field(..., max_length=500)
    file_name: str = Field(..., max_length=200)


class AttachmentMockResponse(AttachmentMockBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    work_order_id: int | None = None
    inspection_record_id: int | None = None
    uploaded_by_id: int | None = None
    created_at: datetime


class AuditLogBase(BaseModel):
    action: str = Field(..., max_length=100)
    resource_type: str = Field(..., max_length=50)
    resource_id: int | None = None
    detail: str | None = None
    ip_address: str | None = Field(None, max_length=50)


class AuditLogResponse(AuditLogBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    operator_id: int | None = None
    created_at: datetime


class MessageResponse(BaseModel):
    message: str
