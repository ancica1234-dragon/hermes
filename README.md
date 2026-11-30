# Hermes - AI Email Organizer

Named after the Greek messenger god, **Hermes** is an AI-powered email organizer that connects to your Microsoft Outlook account, automatically categorizes your emails into folders, and lets you search and analyze your inbox using natural language and semantic search.

---

## Features

- **Outlook Integration** - Fetches emails from Microsoft Outlook via the Microsoft Graph API
- **AI Analysis** - Uses a local Ollama LLM to analyze and categorize emails
- **Auto Folder Rules** - Automatically organizes emails into folders based on sender and subject rules
- **Semantic Search** - Vector-based search powered by ChromaDB so you can find emails by meaning, not just keywords
- **Auto Sync** - Automatically syncs the last 7 days of emails on startup
- **Authentication** - Secure login system to protect your inbox

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI (Python) |
| Frontend | React + Vite |
| Database | SQLite via SQLAlchemy |
| Vector DB | ChromaDB (Docker) |
| LLM | Ollama (local) |
| Email Source | Microsoft Graph API / HxStore |

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- Docker and Docker Compose
- Ollama installed and running locally (https://ollama.ai)

### 1. Clone the repo

    git clone https://github.com/ancica1234-dragon/hermes.git
    cd hermes

### 2. Set up environment variables

    cp env.example .env

Edit .env and fill in your Microsoft Graph API credentials and other settings.

### 3. Start ChromaDB (Docker)

    docker-compose up -d

### 4. Install backend dependencies

    python -m venv venv
    source venv/bin/activate
    pip install -r backend/requirements.txt

### 5. Install frontend dependencies

    cd frontend
    npm install

### 6. Start the app

    ./start.sh

Or stop it with:

    ./stop.sh

The app will be available at:
- Frontend:    http://localhost:5173
- Backend API: http://localhost:8000
- API Docs:    http://localhost:8000/docs
- ChromaDB:    http://localhost:8001

---

## Project Structure

    hermes/
    ├── backend/
    │   ├── main.py              # FastAPI app entry point
    │   ├── database.py          # SQLAlchemy DB setup
    │   ├── email_fetcher.py     # Fetches emails from Outlook
    │   ├── hxstore_importer.py  # HxStore email importer
    │   ├── folder_rules.py      # Auto folder categorization rules
    │   ├── llm_pipeline.py      # Ollama LLM integration
    │   ├── organizer.py         # Email organization logic
    │   ├── semantic_search.py   # ChromaDB vector search
    │   └── routers/             # API route handlers
    ├── frontend/                # React + Vite frontend
    ├── database/                # SQL schema
    ├── docker-compose.yml       # ChromaDB service
    ├── start.sh                 # Start script
    └── stop.sh                  # Stop script

---

## Environment Variables

See env.example for all required variables. Key ones include:

| Variable | Description |
|---|---|
| MICROSOFT_CLIENT_ID | Azure app client ID for Graph API |
| MICROSOFT_CLIENT_SECRET | Azure app client secret |
| MICROSOFT_TENANT_ID | Azure tenant ID |
| SECRET_KEY | JWT secret key for auth |

---

## License

MIT License
