import enum


class UserRole(str, enum.Enum):
    PROPERTY_MANAGER = "property_manager"
    INSPECTOR = "inspector"
    MAINTENANCE_ENGINEER = "maintenance_engineer"


class WorkOrderStatus(str, enum.Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    PROCESSING = "processing"
    DONE = "done"
    CLOSED = "closed"
    CANCELLED = "cancelled"


class InspectionResult(str, enum.Enum):
    NORMAL = "normal"
    ABNORMAL = "abnormal"


class FacilityStatus(str, enum.Enum):
    NORMAL = "normal"
    NEEDS_REPAIR = "needs_repair"
    UNDER_REPAIR = "under_repair"
