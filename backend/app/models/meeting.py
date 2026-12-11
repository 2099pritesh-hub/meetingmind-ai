from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from app.database.base import Base


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String(500), nullable=False)
    status = Column(String(50), default="processing", nullable=False)
    audio_filename = Column(String(500))
    audio_path = Column(String(1000))
    duration_seconds = Column(Integer)
    summary = Column(Text)
    overview = Column(Text)
    discussion = Column(Text)
    risks = Column(Text)
    decisions = Column(Text)
    follow_ups = Column(Text)
    speakers = Column(Text)
    meeting_date = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    user = relationship("User", backref="meetings")
    transcript = relationship("Transcript", back_populates="meeting", uselist=False, cascade="all, delete-orphan")
    action_items = relationship("ActionItem", back_populates="meeting", cascade="all, delete-orphan")
    chat_messages = relationship("ChatHistory", back_populates="meeting", cascade="all, delete-orphan")
