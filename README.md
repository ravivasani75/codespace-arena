# CodeSpace Arena

**Real-time Collaborative Code Execution & Analysis Platform**

CodeSpace Arena is a platform where multiple developers can write, run, and debug code together in real-time — with AI assistance built right in. Think Google Docs meets an online IDE.

Create a session, share the link, and start coding together. It's that simple.

![CodeSpace Arena](./docs/assets/features.png)

---

## Features

### Real-time Collaboration

Multiple users can edit the same code simultaneously with zero conflicts. You'll see each other's cursors in real-time, with color-coded presence indicators so you always know who's where in the code.

Under the hood, this uses Operational Transformation (OT) to handle concurrent edits — the same approach used by Google Docs. Edits are synced across all connected clients instantly, even when multiple people type at the same time.

![Real-time Collaboration Demo](./docs/assets/collaboration-demo.gif)

**Highlights:**
- Live cursor tracking and user presence
- Conflict-free concurrent editing
- Session sharing via link
- Automatic reconnection on network drops
- Horizontally scaled with HAProxy load balancing across multiple instances

---

### Code Execution

Run your code directly in the browser. Python, JavaScript, and Go are supported out of the box. Each execution runs in an isolated Docker container with resource limits and timeout enforcement, so nothing can break the host system.

After each run, you get execution stats including runtime and memory usage — helpful for quick benchmarking and debugging.

![Code Execution Demo](./docs/assets/execution-demo.gif)

**Highlights:**
- Python, JavaScript, and Go support
- Sandboxed execution in Docker containers
- Execution time and memory usage stats
- Timeout enforcement for runaway code

---

### AI Assistant

An integrated AI assistant that can analyze your code for bugs, suggest improvements, and generate code from plain English descriptions. It sits in a side panel, always available while you code.

Describe what you want in natural language — "write a function that sorts a list of objects by date" — and get working code in your chosen language.

![AI Assistant Demo](./docs/assets/ai-assistant-demo.gif)

**Highlights:**
- Code analysis and bug detection
- Natural language to code generation
- Context-aware suggestions
- Works with all supported languages

---

## Architecture Overview

The project is built as a set of independent microservices, each responsible for one thing. Everything runs in Docker and is orchestrated with Docker Compose.

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Frontend   │────▶│  HAProxy LB  │────▶│  Collab x3  │──▶ Redis
│  React SPA  │     └──────────────┘     └─────────────┘
│  Port 3000  │
│             │────▶ Executor (Port 8000) ──▶ Docker Containers
│             │────▶ AI Service (Port 8002) ──▶ OpenAI API
└─────────────┘
```

| Service | What it does |
|---|---|
| **Web** | React frontend with Monaco Editor |
| **Collaboration** | Real-time sync via WebSockets + OT (3 load-balanced instances) |
| **Executor** | Sandboxed code execution using Docker-in-Docker |
| **AI** | Code generation and analysis via OpenAI |
| **Redis** | Session state, caching, and pub/sub messaging |
| **PostgreSQL** | Persistent data storage |

---

## Tech Stack

**Frontend:** React, Monaco Editor, Tailwind CSS  
**Backend:** Python, FastAPI, WebSockets  
**Infrastructure:** Docker Compose, HAProxy, Redis, PostgreSQL  
**AI:** OpenAI API

---

## Getting Started

### Prerequisites

- Docker & Docker Compose
- An OpenAI API key (for AI features)
- Pull the runtime images for code execution:
  ```bash
  docker pull python:3.11-slim
  docker pull node:18-alpine
  docker pull golang:1.21-alpine
  ```

### Setup

1. Clone the repository:
   ```bash
   git clone <repo-url>
   cd codespace-arena
   ```

2. Create a `.env` file in the project root:
   ```
   OPENAI_API_KEY=your_api_key_here
   ```

3. Start all services:
   ```bash
   docker-compose up --build
   ```

4. Start the frontend (in a separate terminal):
   ```bash
   cd services/web
   npm install
   npm start
   ```

5. Open [http://localhost:3000](http://localhost:3000), enter your name, and start coding.

---

## Project Structure

```
codespace-arena/
├── services/
│   ├── web/              # React frontend
│   ├── executor/         # Code execution service
│   ├── collaboration/    # Real-time collaboration service
│   └── ai/              # AI assistant service
├── infrastructure/       # Docker & Kubernetes configs
├── docker-compose.yml
└── README.md
```

Each backend service follows clean architecture principles with separated domain logic, application handlers, and infrastructure adapters — making it straightforward to swap implementations or add new features without cascading changes.

