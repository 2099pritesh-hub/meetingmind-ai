import json
import os
from datetime import datetime
from typing import Any, Dict

import httpx
from openai import AsyncOpenAI

from app.core.config import settings
from app.services.prompts import (
    CHAT_PROMPT,
    CHAT_SYSTEM,
    MEETING_ANALYSIS_PROMPT,
    MEETING_ANALYSIS_SYSTEM,
)


class AIService:
    def __init__(self):
        self.whisper_client = AsyncOpenAI(
            api_key=settings.WHISPER_API_KEY,
            base_url=settings.WHISPER_API_BASE_URL,
        )
        self.gemini_api_key = settings.GEMINI_API_KEY
        self.gemini_model = settings.GEMINI_MODEL

    def has_transcription(self) -> bool:
        return bool(settings.WHISPER_API_BASE_URL)

    def has_generation(self) -> bool:
        return bool(self.gemini_api_key)

    async def transcribe_audio(self, audio_path: str) -> Dict[str, Any]:
        with open(audio_path, "rb") as audio_file:
            response = await self.whisper_client.audio.transcriptions.create(
                model=settings.WHISPER_MODEL,
                file=audio_file,
                response_format="verbose_json",
            )

        content = response.text if hasattr(response, "text") else str(response)
        segments = []
        if hasattr(response, "segments") and response.segments:
            segments = [
                {
                    "start": seg.start,
                    "end": seg.end,
                    "text": seg.text,
                }
                for seg in response.segments
            ]

        return {
            "content": content,
            "segments": json.dumps(segments) if segments else None,
        }

    async def analyze_meeting(self, transcript: str) -> Dict[str, Any]:
        prompt = MEETING_ANALYSIS_PROMPT.format(transcript=transcript)
        response = await self._generate_gemini_content(
            system_prompt=MEETING_ANALYSIS_SYSTEM,
            user_prompt=prompt,
            response_mime_type="application/json",
            temperature=0.3,
        )
        result = json.loads(response)
        return self._normalize_analysis(result)

    async def chat_about_meeting(
        self,
        question: str,
        meeting_context: Dict[str, Any],
    ) -> str:
        action_items_str = json.dumps(meeting_context.get("action_items", []), indent=2)
        transcript = meeting_context.get("transcript", "")[:8000]

        prompt = CHAT_PROMPT.format(
            title=meeting_context.get("title", "Meeting"),
            summary=meeting_context.get("summary", ""),
            overview=meeting_context.get("overview", ""),
            discussion=meeting_context.get("discussion", ""),
            decisions=meeting_context.get("decisions", ""),
            action_items=action_items_str,
            transcript=transcript,
            question=question,
        )

        return await self._generate_gemini_content(
            system_prompt=CHAT_SYSTEM,
            user_prompt=prompt,
            temperature=0.5,
        )

    async def _generate_gemini_content(
        self,
        system_prompt: str,
        user_prompt: str,
        response_mime_type: str = "text/plain",
        temperature: float = 0.4,
    ) -> str:
        if not self.gemini_api_key:
            raise ValueError("Gemini API key is not configured")

        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.gemini_model}:generateContent?key={self.gemini_api_key}"
        )
        payload = {
            "system_instruction": {
                "parts": [{"text": system_prompt}],
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_prompt}],
                }
            ],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": response_mime_type,
            },
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()

        candidates = data.get("candidates", [])
        if not candidates:
            raise ValueError("Gemini returned no candidates")

        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(part.get("text", "") for part in parts).strip()
        if not text:
            raise ValueError("Gemini returned an empty response")
        return text

    def _normalize_analysis(self, result: Dict[str, Any]) -> Dict[str, Any]:
        action_items = result.get("action_items", [])
        normalized_items = []

        for item in action_items:
            due_date = item.get("due_date")
            parsed_date = None
            if due_date and due_date != "null":
                try:
                    parsed_date = datetime.strptime(due_date, "%Y-%m-%d").date()
                except (ValueError, TypeError):
                    parsed_date = None

            normalized_items.append({
                "title": item.get("title", "Untitled task"),
                "owner": item.get("owner") if item.get("owner") != "null" else None,
                "due_date": parsed_date,
                "priority": item.get("priority", "medium"),
                "description": item.get("description"),
            })

        speakers = result.get("speakers", [])
        if isinstance(speakers, list):
            speakers_str = ", ".join(speakers)
        else:
            speakers_str = str(speakers) if speakers else None

        return {
            "title": result.get("title", "Meeting Notes"),
            "summary": result.get("summary", ""),
            "overview": result.get("overview", ""),
            "discussion": result.get("discussion", ""),
            "risks": result.get("risks", ""),
            "decisions": result.get("decisions", ""),
            "follow_ups": result.get("follow_ups", ""),
            "speakers": speakers_str,
            "action_items": normalized_items,
        }

    def generate_mock_analysis(self, filename: str) -> Dict[str, Any]:
        """Fallback when Gemini is not configured."""
        base_name = os.path.splitext(filename)[0].replace("_", " ").replace("-", " ").title()
        return {
            "title": f"{base_name} Meeting",
            "summary": "Team discussed project progress, upcoming milestones, and assigned action items for the next sprint.",
            "overview": "Weekly sync meeting with the product and engineering teams to review progress and plan next steps.",
            "discussion": "• Reviewed Q3 roadmap progress\n• Discussed API integration timeline\n• Addressed blockers in authentication module\n• Planned sprint goals for next iteration",
            "risks": "• API dependency may delay launch by 1 week\n• Resource constraints on frontend team\n• Third-party service SLA concerns",
            "decisions": "• Approved migration to new database schema\n• Agreed to prioritize security audit\n• Decided to postpone feature X to next quarter",
            "follow_ups": "• Schedule follow-up with API vendor\n• Share updated timeline with stakeholders\n• Review security audit results next week",
            "speakers": "Rahul, Priya, Amit, Sarah",
            "action_items": [
                {
                    "title": "Complete API integration documentation",
                    "owner": "Rahul",
                    "due_date": datetime.now().date(),
                    "priority": "high",
                    "description": "Document all endpoints and authentication flow",
                },
                {
                    "title": "Review security audit findings",
                    "owner": "Priya",
                    "due_date": None,
                    "priority": "medium",
                    "description": "Compile report for leadership review",
                },
                {
                    "title": "Update project timeline in Jira",
                    "owner": "Amit",
                    "due_date": None,
                    "priority": "low",
                    "description": "Reflect new milestone dates",
                },
            ],
        }

    def generate_mock_transcript(self, filename: str) -> str:
        return f"""[Meeting Recording: {filename}]

Rahul: Good morning everyone. Let's start with the project status update.

Priya: The authentication module is 80% complete. We should finish by end of week.

Amit: I've been working on the API integration. The vendor promised delivery by Friday.

Sarah: We need to discuss the security audit findings from last week.

Rahul: Agreed. Priya, can you compile a report on the audit findings?

Priya: Sure, I'll have that ready by next Tuesday.

Amit: I'll update the project timeline in Jira to reflect our new milestones.

Rahul: Great. Let's also schedule a follow-up with the API vendor. Any other concerns?

Sarah: The third-party service SLA might be an issue. We should escalate if needed.

Rahul: Noted. Let's reconvene next week. Thanks everyone."""


ai_service = AIService()
