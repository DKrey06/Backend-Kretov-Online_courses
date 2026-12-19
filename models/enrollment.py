from pydantic import BaseModel, Field, EmailStr
from typing import Optional

class EnrollmentCreate(BaseModel):
    student: str = Field(..., min_length=1, description="Имя слушателя")
    email: Optional[str] = Field("no-email@example.com", description="Email слушателя")
    enrolled_at: str = Field(..., description="Дата записи (YYYY-MM-DD)")

class EnrollmentResponse(EnrollmentCreate):
    id: int
    course_id: int