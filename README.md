# 🪐 MasterAI — AI Project Architect

MasterAI is a premium, interactive multi-agent system designer and generator that runs locally and integrates with the **Google Antigravity SDK**. It analyzes project requirements, discovers and downloads skills, creates tailored developer agent graphs, and generates scaffolding automatically.

---

## ✨ Features

- **🧠 Interactive Multi-Agent Architecture Designer**: Design complete multi-agent networks customized for specific stacks (Next.js, FastAPI, Go, Playwright, etc.).
- **🌐 Dynamic Skill Discovery**: Proactively scans installed local skills and searches the online skill registry (`antigravityskills.org`) for specialized capabilities.
- **📚 Best Practices Research**: Searches the web dynamically for coding conventions (PEP8, DRY, SOLID, naming rules) and injects them directly into agent prompts.
- **🧩 Global Agent Templates**: Installs customized agents (Backend, Frontend, Senior AQA, Designer) straight into the project workspace.
- **⚡ WebSocket Streaming & Hook Monitoring**: Real-time streaming of LLM thoughts, content chunks, and background tool execution logs.
- **🎨 Premium Glassmorphism UI**: High-end dark mode interface featuring responsive panels, interactive tabs, and dynamic **Mermaid.js** graph rendering.
- **🛡️ Resilience**: Built-in error insulation handling API limits (429 quota exhaustion) and connection drops gracefully.

---

## 🏗️ Project Architecture

```
MasterAI/
├── app/
│   ├── static/             # Frontend assets (CSS glassmorphism styles, JavaScript Websocket handler)
│   ├── templates/          # HTML Templates (index.html with interactive layout)
│   ├── backend.py          # MasterAIArchitect agent configuration & local/online tools
│   └── main.py             # FastAPI WebSocket router & hook decorators
├── agents/                 # Default configured agents directory
│   └── senior_aqa/         # Pre-configured Playwright & Pytest AQA template
├── pyproject.toml          # Poetry package dependencies (FastAPI, websockets, duckduckgo-search, google-antigravity)
└── README.md
```

---

## 🛠️ Requirements

- **Python 3.11+**
- **Poetry**
- **Google Gemini API Key** (obtained via [Google AI Studio](https://aistudio.google.com/app/api-keys))

---

## 🚀 Setup & Running

1. **Clone the repository** and navigate to the project directory:
   ```bash
   git clone <your-repo-url>
   cd MasterAI
   ```

2. **Install dependencies** using Poetry:
   ```bash
   poetry install
   ```

3. **Configure environment variables**:
   Create a `.env` file from the example:
   ```bash
   cp .env.example .env
   ```
   Open `.env` and fill in your `GEMINI_API_KEY`:
   ```env
   GEMINI_API_KEY=AIzaSy...
   ```

4. **Start the FastAPI server**:
   ```bash
   poetry run uvicorn app.main:app --reload
   ```

5. **Access the application**:
   Open [http://localhost:8000](http://localhost:8000) in your web browser.

---

## 🤖 Integrated Agents & Customization

MasterAI features pre-packaged, production-grade agent templates out of the box:
- **Backend Developer** (FastAPI, clean architecture, PEP8)
- **Frontend Developer** (React, modular layout, state-management)
- **Senior AQA** (Playwright, pytest, strict Arrange-Act-Assert, flaky-free standards)
- **Designer** (CSS tokens, modern typography, glassmorphism templates)

These templates are customized and injected directly into target projects using the `add_agent_to_project` tool.

