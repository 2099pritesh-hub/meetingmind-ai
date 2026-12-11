import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from fastapi.responses import Response
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user
from app.crud import action_item_crud, chat_crud, meeting_crud
from app.database.base import get_db
from app.models.action_item import ActionItem
from app.models.meeting import Meeting
from app.schemas import (
    ActionItemResponse,
    ActionItemUpdate,
    ChatRequest,
    ChatResponse,
    DashboardStats,
    MeetingDetail,
    MeetingListItem,
    UploadResponse,
)
from app.services.ai_service import ai_service
from app.services.export_service import export_service
from app.services.meeting_processor import meeting_processor
from app.services.upload_service import upload_service

logger = logging.getLogger(__name__)
router = APIRouter(tags=["meetings"])


def _meeting_to_list_item(meeting: Meeting) -> MeetingListItem:
    pending = sum(1 for item in meeting.action_items if not item.completed)
    return MeetingListItem(
        id=meeting.id,
        title=meeting.title,
        status=meeting.status,
        summary=meeting.summary,
        meeting_date=meeting.meeting_date,
        created_at=meeting.created_at,
        action_items_count=len(meeting.action_items),
        pending_tasks_count=pending,
    )


def _meeting_to_detail(meeting: Meeting) -> MeetingDetail:
    return MeetingDetail.model_validate(meeting)


def _meeting_to_dict(meeting: Meeting) -> dict:
    return {
        "title": meeting.title,
        "status": meeting.status,
        "created_at": str(meeting.created_at),
        "overview": meeting.overview,
        "summary": meeting.summary,
        "discussion": meeting.discussion,
        "risks": meeting.risks,
        "decisions": meeting.decisions,
        "follow_ups": meeting.follow_ups,
        "action_items": [
            {
                "title": item.title,
                "owner": item.owner,
                "due_date": str(item.due_date) if item.due_date else None,
                "priority": item.priority,
                "completed": item.completed,
            }
            for item in meeting.action_items
        ],
    }


async def _process_meeting_background(meeting_id: int):
    from app.database.base import SessionLocal

    db = SessionLocal()
    try:
        await meeting_processor.process_meeting(db, meeting_id)
    finally:
        db.close()


@router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    stats = meeting_crud.get_dashboard_stats(db, current_user["id"])
    return DashboardStats(**stats)


@router.get("/meetings", response_model=List[MeetingListItem])
async def list_meetings(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    meetings = (
        db.query(Meeting)
        .options(joinedload(Meeting.action_items))
        .filter(Meeting.user_id == current_user["id"])
        .order_by(Meeting.created_at.desc())
        .all()
    )
    return [_meeting_to_list_item(m) for m in meetings]


@router.get("/meeting/{meeting_id}", response_model=MeetingDetail)
async def get_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    meeting = (
        db.query(Meeting)
        .options(joinedload(Meeting.transcript), joinedload(Meeting.action_items))
        .filter(Meeting.id == meeting_id, Meeting.user_id == current_user["id"])
        .first()
    )
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return _meeting_to_detail(meeting)


@router.delete("/meeting/{meeting_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    meeting = meeting_crud.get(db, meeting_id)
    if not meeting or meeting.user_id != current_user["id"]:
        raise HTTPException(status_code=404, detail="Meeting not found")

    if meeting.audio_path:
        upload_service.delete_file(meeting.audio_path)

    meeting_crud.delete(db, meeting)


@router.post("/upload", response_model=UploadResponse)
async def upload_meeting(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    try:
        filename, file_path = await upload_service.save_file(file)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    title = file.filename.rsplit(".", 1)[0].replace("_", " ").replace("-", " ").title()
    meeting = meeting_crud.create(
        db,
        user_id=current_user["id"],
        title=title,
        audio_filename=file.filename,
        audio_path=file_path,
    )
    # Schedule AI processing outside the request/response cycle so the client doesn't hang.
    meeting_processor.schedule_processing(db, meeting.id)

    return UploadResponse(
        meeting_id=meeting.id,
        status="processing",
        message="Upload successful. Processing started.",
    )


@router.post("/chat", response_model=ChatResponse)
async def chat_with_meeting(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    meeting = (
        db.query(Meeting)
        .options(joinedload(Meeting.transcript), joinedload(Meeting.action_items))
        .filter(Meeting.id == request.meeting_id, Meeting.user_id == current_user["id"])
        .first()
    )
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    chat_crud.create(db, meeting.id, current_user["id"], "user", request.message)

    context = {
        "title": meeting.title,
        "summary": meeting.summary,
        "overview": meeting.overview,
        "discussion": meeting.discussion,
        "decisions": meeting.decisions,
        "transcript": meeting.transcript.content if meeting.transcript else "",
        "action_items": [
            {
                "title": item.title,
                "owner": item.owner,
                "due_date": str(item.due_date) if item.due_date else None,
                "priority": item.priority,
                "completed": item.completed,
            }
            for item in meeting.action_items
        ],
    }

    try:
        if ai_service.has_generation():
            answer = await ai_service.chat_about_meeting(request.message, context)
        else:
            answer = _mock_chat_response(request.message, context)
    except Exception as e:
        logger.exception("Chat error: %s", e)
        answer = "I'm sorry, I couldn't process your question. Please try again."

    response = chat_crud.create(db, meeting.id, current_user["id"], "assistant", answer)
    return ChatResponse.model_validate(response)


def _mock_chat_response(question: str, context: dict) -> str:
    q = question.lower()
    action_items = context.get("action_items", [])

    if "rahul" in q and ("promise" in q or "task" in q or "responsible" in q):
        rahul_tasks = [item for item in action_items if item.get("owner") and "rahul" in item["owner"].lower()]
        if rahul_tasks:
            tasks = "\n".join(f"- {t['title']}" for t in rahul_tasks)
            return f"Rahul is responsible for:\n{tasks}"
        return "I couldn't find any tasks assigned to Rahul in this meeting."

    if "pending" in q and "task" in q:
        pending = [item for item in action_items if not item.get("completed")]
        if pending:
            tasks = "\n".join(f"- {t['title']} ({t.get('owner', 'Unassigned')})" for t in pending)
            return f"Pending tasks:\n{tasks}"
        return "All tasks have been completed."

    if "decision" in q:
        return context.get("decisions", "No decisions were recorded in this meeting.")

    if "deadline" in q or "today" in q:
        from datetime import date
        today = date.today()
        today_tasks = [
            item for item in action_items
            if item.get("due_date") and str(item["due_date"]) == str(today)
        ]
        if today_tasks:
            tasks = "\n".join(f"- {t['title']} ({t.get('owner', 'Unassigned')})" for t in today_tasks)
            return f"Today's deadlines:\n{tasks}"
        return "No tasks are due today."

    return f"Based on the meeting notes: {context.get('summary', 'No summary available.')}"


@router.patch("/action-items/{action_item_id}", response_model=ActionItemResponse)
async def update_action_item(
    action_item_id: int,
    update_data: ActionItemUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    action_item = action_item_crud.get(db, action_item_id)
    if not action_item:
        raise HTTPException(status_code=404, detail="Action item not found")

    meeting = meeting_crud.get(db, action_item.meeting_id)
    if not meeting or meeting.user_id != current_user["id"]:
        raise HTTPException(status_code=404, detail="Action item not found")

    updated = action_item_crud.update(db, action_item, update_data)
    return ActionItemResponse.model_validate(updated)


@router.get("/meeting/{meeting_id}/export/markdown")
async def export_markdown(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    meeting = (
        db.query(Meeting)
        .options(joinedload(Meeting.action_items))
        .filter(Meeting.id == meeting_id, Meeting.user_id == current_user["id"])
        .first()
    )
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    markdown = export_service.generate_markdown(_meeting_to_dict(meeting))
    return Response(
        content=markdown,
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{meeting.title}.md"'},
    )


@router.get("/meeting/{meeting_id}/export/pdf")
async def export_pdf(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    meeting = (
        db.query(Meeting)
        .options(joinedload(Meeting.action_items))
        .filter(Meeting.id == meeting_id, Meeting.user_id == current_user["id"])
        .first()
    )
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")

    pdf_bytes = export_service.generate_pdf(_meeting_to_dict(meeting))
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{meeting.title}.pdf"'},
    )


@router.get("/meeting/{meeting_id}/chat", response_model=List[ChatResponse])
async def get_chat_history(
    meeting_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    meeting = meeting_crud.get(db, meeting_id)
    if not meeting or meeting.user_id != current_user["id"]:
        raise HTTPException(status_code=404, detail="Meeting not found")

    messages = chat_crud.get_by_meeting(db, meeting_id)
    return [ChatResponse.model_validate(m) for m in messages]
