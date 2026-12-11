import asyncio
import logging
from typing import Optional

from sqlalchemy.orm import Session

from app.crud import action_item_crud, meeting_crud, transcript_crud
from app.models.meeting import Meeting
from app.services.ai_service import ai_service

logger = logging.getLogger(__name__)


class MeetingProcessor:
    async def process_meeting(self, db: Session, meeting_id: int) -> None:
        meeting = meeting_crud.get(db, meeting_id)
        if not meeting:
            return

        try:
            meeting_crud.update(db, meeting, status="transcribing")

            if ai_service.has_transcription() and meeting.audio_path:
                try:
                    transcript_data = await ai_service.transcribe_audio(meeting.audio_path)
                except Exception as exc:
                    logger.warning("Whisper transcription failed, using mock transcript: %s", exc)
                    transcript_data = {
                        "content": ai_service.generate_mock_transcript(meeting.audio_filename or "meeting"),
                        "segments": None,
                    }
            else:
                transcript_data = {
                    "content": ai_service.generate_mock_transcript(meeting.audio_filename or "meeting"),
                    "segments": None,
                }

            transcript_crud.create(
                db,
                meeting_id=meeting.id,
                content=transcript_data["content"],
                segments=transcript_data.get("segments"),
            )

            meeting_crud.update(db, meeting, status="analyzing")

            if ai_service.has_generation():
                try:
                    analysis = await ai_service.analyze_meeting(transcript_data["content"])
                except Exception as exc:
                    logger.warning("Gemini analysis failed, using mock analysis: %s", exc)
                    analysis = ai_service.generate_mock_analysis(meeting.audio_filename or "meeting")
            else:
                analysis = ai_service.generate_mock_analysis(meeting.audio_filename or "meeting")

            meeting_crud.update(
                db,
                meeting,
                status="completed",
                title=analysis.get("title", meeting.title),
                summary=analysis.get("summary"),
                overview=analysis.get("overview"),
                discussion=analysis.get("discussion"),
                risks=analysis.get("risks"),
                decisions=analysis.get("decisions"),
                follow_ups=analysis.get("follow_ups"),
                speakers=analysis.get("speakers"),
            )

            if analysis.get("action_items"):
                action_item_crud.create_bulk(db, meeting.id, analysis["action_items"])

        except Exception as e:
            logger.exception(f"Failed to process meeting {meeting_id}: {e}")
            meeting_crud.update(db, meeting, status="failed")

    def schedule_processing(self, db: Session, meeting_id: int) -> None:
        asyncio.create_task(self._process_with_new_session(meeting_id))

    async def _process_with_new_session(self, meeting_id: int) -> None:
        from app.database.base import SessionLocal

        db = SessionLocal()
        try:
            await self.process_meeting(db, meeting_id)
        finally:
            db.close()


meeting_processor = MeetingProcessor()
