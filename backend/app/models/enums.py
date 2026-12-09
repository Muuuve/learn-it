import enum


class UserRole(str, enum.Enum):
    USER = "user"
    ADMIN = "admin"


class MaterialType(str, enum.Enum):
    TEXT = "text"
    DOCUMENT = "document"
    TEST = "test"


class OrderStatus(str, enum.Enum):
    PENDING = "pending"
    PAID = "paid"
    CANCELLED = "cancelled"


class PaymentStatus(str, enum.Enum):
    MOCK_SUCCESS = "mock_success"
    MOCK_FAIL = "mock_fail"
