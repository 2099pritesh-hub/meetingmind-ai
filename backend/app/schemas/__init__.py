from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserResponse"


class UserResponse(BaseModel):
    id: int
    email: str
    name: str

    class Config:
        from_attributes = True


class ActionItemCreate(BaseModel):
    title: str
    owner: Optional[str] = None
    due_date: Optional[date] = None
    priority: str = "medium"
    description: Optional[str] = None


class ActionItemUpdate(BaseModel):
    completed: Optional[bool] = None
    title: Optional[str] = None
    owner: Optional[str] = None
    due_date: Optional[date] = None
    priority: Optional[str] = None


class ActionItemResponse(BaseModel):
    id: int
    meeting_id: int
    title: str
    owner: Optional[str] = None
    due_date: Optional[date] = None
    priority: str
    completed: bool
    description: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TranscriptResponse(BaseModel):
    id: int
    meeting_id: int
    content: str
    segments: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class MeetingListItem(BaseModel):
    id: int
    title: str
    status: str
    summary: Optional[str] = None
    meeting_date: Optional[datetime] = None
    created_at: datetime
    action_items_count: int = 0
    pending_tasks_count: int = 0

    class Config:
        from_attributes = True


class MeetingDetail(BaseModel):
    id: int
    user_id: int
    title: str
    status: str
    audio_filename: Optional[str] = None
    duration_seconds: Optional[int] = None
    summary: Optional[str] = None
    overview: Optional[str] = None
    discussion: Optional[str] = None
    risks: Optional[str] = None
    decisions: Optional[str] = None
    follow_ups: Optional[str] = None
    speakers: Optional[str] = None
    meeting_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    transcript: Optional[TranscriptResponse] = None
    action_items: List[ActionItemResponse] = []

    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    total_meetings: int
    pending_tasks: int
    completed_tasks: int
    upcoming_meetings: int


class ChatRequest(BaseModel):
    message: str
    meeting_id: int


class ChatResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class UploadResponse(BaseModel):
    meeting_id: int
    status: str
    message: str
