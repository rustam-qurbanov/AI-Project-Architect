# MasterAI - AI Project Architect

MasterAI is an interactive multi-agent system designer and generator that runs locally and integrates with the Google Antigravity SDK.

## Requirements
- Python 3.11+
- Poetry
- Google Gemini API Key

## Setup & Running
1. Clone the project.
2. Install dependencies:
   ```bash
   poetry install
   ```
3. Copy `.env.example` to `.env` and fill in your `GEMINI_API_KEY`:
   ```bash
   cp .env.example .env
   ```
4. Run the FastAPI development server:
   ```bash
   poetry run uvicorn app.main:app --reload
   ```
5. Open your browser and navigate to `http://localhost:8000`.
