from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.action_item import ActionItem
from app.models.chat_history import ChatHistory
from app.models.meeting import Meeting
from app.models.transcript import Transcript
from app.schemas import ActionItemCreate, ActionItemUpdate


class MeetingCRUD:
    def get(self, db: Session, meeting_id: int) -> Optional[Meeting]:
        return db.query(Meeting).filter(Meeting.id == meeting_id).first()

    def get_by_user(self, db: Session, user_id: int, skip: int = 0, limit: int = 50) -> List[Meeting]:
        return (
            db.query(Meeting)
            .filter(Meeting.user_id == user_id)
            .order_by(Meeting.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def create(self, db: Session, user_id: int, title: str, audio_filename: str, audio_path: str) -> Meeting:
        meeting = Meeting(
            user_id=user_id,
            title=title,
            status="processing",
            audio_filename=audio_filename,
            audio_path=audio_path,
        )
        db.add(meeting)
        db.commit()
        db.refresh(meeting)
        return meeting

    def update(self, db: Session, meeting: Meeting, **kwargs) -> Meeting:
        for key, value in kwargs.items():
            if value is not None:
                setattr(meeting, key, value)
        db.commit()
        db.refresh(meeting)
        return meeting

    def delete(self, db: Session, meeting: Meeting) -> None:
        db.delete(meeting)
        db.commit()

    def get_dashboard_stats(self, db: Session, user_id: int) -> dict:
        total_meetings = db.query(Meeting).filter(Meeting.user_id == user_id).count()

        pending_tasks = (
            db.query(ActionItem)
            .join(Meeting)
            .filter(Meeting.user_id == user_id, ActionItem.completed == False)  # noqa: E712
            .count()
        )

        completed_tasks = (
            db.query(ActionItem)
            .join(Meeting)
            .filter(Meeting.user_id == user_id, ActionItem.completed == True)  # noqa: E712
            .count()
        )

        upcoming_meetings = (
            db.query(Meeting)
            .filter(Meeting.user_id == user_id, Meeting.status == "completed")
            .count()
        )

        return {
            "total_meetings": total_meetings,
            "pending_tasks": pending_tasks,
            "completed_tasks": completed_tasks,
            "upcoming_meetings": upcoming_meetings,
        }


class TranscriptCRUD:
    def create(self, db: Session, meeting_id: int, content: str, segments: Optional[str] = None) -> Transcript:
        transcript = Transcript(meeting_id=meeting_id, content=content, segments=segments)
        db.add(transcript)
        db.commit()
        db.refresh(transcript)
        return transcript


class ActionItemCRUD:
    def create_bulk(self, db: Session, meeting_id: int, items: List[dict]) -> List[ActionItem]:
        action_items = []
        for item in items:
            action_item = ActionItem(
                meeting_id=meeting_id,
                title=item.get("title", "Untitled task"),
                owner=item.get("owner"),
                due_date=item.get("due_date"),
                priority=item.get("priority", "medium"),
                description=item.get("description"),
            )
            db.add(action_item)
            action_items.append(action_item)
        db.commit()
        for item in action_items:
            db.refresh(item)
        return action_items

    def update(self, db: Session, action_item: ActionItem, update_data: ActionItemUpdate) -> ActionItem:
        for key, value in update_data.model_dump(exclude_unset=True).items():
            setattr(action_item, key, value)
        db.commit()
        db.refresh(action_item)
        return action_item

    def get(self, db: Session, action_item_id: int) -> Optional[ActionItem]:
        return db.query(ActionItem).filter(ActionItem.id == action_item_id).first()


class ChatCRUD:
    def create(self, db: Session, meeting_id: int, user_id: int, role: str, content: str) -> ChatHistory:
        message = ChatHistory(
            meeting_id=meeting_id,
            user_id=user_id,
            role=role,
            content=content,
        )
        db.add(message)
        db.commit()
        db.refresh(message)
        return message

    def get_by_meeting(self, db: Session, meeting_id: int, limit: int = 50) -> List[ChatHistory]:
        return (
            db.query(ChatHistory)
            .filter(ChatHistory.meeting_id == meeting_id)
            .order_by(ChatHistory.created_at.asc())
            .limit(limit)
            .all()
        )


meeting_crud = MeetingCRUD()
transcript_crud = TranscriptCRUD()
action_item_crud = ActionItemCRUD()
chat_crud = ChatCRUD()
