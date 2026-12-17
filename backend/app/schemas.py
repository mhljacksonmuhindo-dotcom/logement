from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    name: str = Field(min_length=2)
    phone: str = Field(min_length=8)
    password: str = Field(min_length=6)
    role: str = "student"  # student / landlord


class LoginIn(BaseModel):
    phone: str
    password: str


class ReportIn(BaseModel):
    reason: str = Field(min_length=3)


class StatusIn(BaseModel):
    status: str
