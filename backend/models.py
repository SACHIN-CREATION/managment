from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Literal
from datetime import datetime, timezone
import uuid

# User Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    phone: str
    name: str
    role: Literal["chairman", "resident"]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_login: Optional[datetime] = None

class UserCreate(BaseModel):
    phone: str
    name: str
    role: Literal["chairman", "resident"]

# OTP Models
class OTPRequest(BaseModel):
    phone: str
    role: Literal["chairman", "resident"]

class OTPVerification(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    phone: str
    otp: str
    role: Literal["chairman", "resident"]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    verified: bool = False

class OTPVerify(BaseModel):
    phone: str
    otp: str
    role: Literal["chairman", "resident"]

class UserRegistration(BaseModel):
    phone: str
    name: str
    role: Literal["chairman", "resident"]

# Payment Models
class Payment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    user_name: str
    user_phone: str
    amount: float
    description: str
    payment_type: str = "Maintenance"
    payment_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "Completed"

class PaymentCreate(BaseModel):
    user_id: str
    amount: float
    description: str
    payment_type: str = "Maintenance"

# Auth Response Models
class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: User

class OTPResponse(BaseModel):
    message: str
    user_exists: bool
    phone: str
    requires_registration: bool
