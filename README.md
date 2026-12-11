# MeetingMind AI

AI-powered meeting assistant that transcribes audio, generates professional meeting notes, extracts action items, and lets you chat with your meeting data.

## Features

- **Audio Upload** — MP3, WAV, M4A with progress tracking
- **AI Transcription** — Local Whisper-compatible server in Docker
- **Smart Analysis** — Gemini-powered summary, discussion, risks, decisions, follow-ups
- **Action Items** — Checklist with owner, due date, and priority
- **AI Chat** — Ask questions about meeting content
- **Export** — PDF, Markdown, and copy to clipboard
- **Modern UI** — Dark mode SaaS dashboard with animations

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Gemini API key (optional — demo mode works without it)

### Run with one command

```bash
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY (optional)
docker compose up --build
```

Open **http://localhost:3000**

### Demo Login

| Email | Password |
|-------|----------|
| demo@meetingmind.ai | demo123 |
| admin@meetingmind.ai | admin123 |

## Architecture

```
├── frontend/          # Next.js 15 + TypeScript + Tailwind + shadcn/ui
├── backend/           # FastAPI + SQLAlchemy + Alembic
├── docker-compose.yml # PostgreSQL + Backend + Frontend
└── .env.example
```

### AI setup

- **Transcription** runs through a local `whisper-server` container.
- **Summary/chat** run through Gemini when `GEMINI_API_KEY` is set.
- If Gemini is not configured, the app falls back to realistic mock notes so the full product flow still works for demos.

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | Authenticate user |
| POST | `/api/upload` | Upload meeting audio |
| GET | `/api/meetings` | List all meetings |
| GET | `/api/meeting/{id}` | Get meeting details |
| DELETE | `/api/meeting/{id}` | Delete meeting |
| POST | `/api/chat` | Chat about a meeting |
| GET | `/api/dashboard/stats` | Dashboard statistics |

### Database Tables

- `users` — User accounts
- `meetings` — Meeting records and AI-generated notes
- `transcripts` — Full audio transcriptions
- `action_items` — Extracted tasks with metadata
- `chat_history` — AI chat conversation history

## Development

### Backend only

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend only

```bash
cd frontend
npm install
npm run dev
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GEMINI_API_KEY` | Gemini API key for summaries and chat | — |
| `GEMINI_MODEL` | Gemini model name | gemini-2.5-flash |
| `WHISPER_API_BASE_URL` | Whisper-compatible local API base URL | http://whisper:9000/v1 |
| `WHISPER_API_KEY` | Whisper local API key placeholder | local-whisper |
| `WHISPER_MODEL` | Whisper model served by the local container | base |
| `POSTGRES_USER` | Database user | meetingmind |
| `POSTGRES_PASSWORD` | Database password | meetingmind_secret |
| `POSTGRES_DB` | Database name | meetingmind |
| `SECRET_KEY` | JWT signing key | dev key |
| `NEXT_PUBLIC_API_URL` | Backend API URL | http://localhost:8000 |

## Demo Mode

Without a Gemini API key, the app still works in demo mode with mock meeting analysis. If local Whisper is unavailable, transcription also falls back to mock content so you can continue exploring the full UI and workflow.

## License

MIT
