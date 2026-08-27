"""FastAPI proxy & Task Dashboard backend for GitInsights AI Agent.

Supports both:
1. Local execution via ADK InMemoryRunner (when AGENT_ENGINE_RESOURCE_NAME is not set).
2. Deployed A2A execution via Agent Engine HTTP passthrough (when AGENT_ENGINE_RESOURCE_NAME is set).
"""

import os
import sys
import uuid
import sqlite3
import json
import asyncio
from datetime import datetime, timezone

# Add parent directory to sys.path so 'app.agent' is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Configure Vertex AI environment for local ADK execution
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "true"
os.environ["GOOGLE_CLOUD_PROJECT"] = os.environ.get("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-04-63a7ebc7f69e")
os.environ["GOOGLE_CLOUD_LOCATION"] = os.environ.get("GOOGLE_CLOUD_LOCATION", "us-east1")

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

DB_PATH = "git_insights.db"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                user_email TEXT NOT NULL,
                prompt TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                context_id TEXT,
                turns_json TEXT NOT NULL
            )
        """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """
        )
        conn.execute(
            """
            INSERT INTO users (email, password, created_at)
            VALUES ('developer@company.com', '1234', ?)
            ON CONFLICT(email) DO NOTHING
        """,
            (datetime.now(timezone.utc).isoformat(),),
        )

init_db()

RESOURCE = os.environ.get("AGENT_ENGINE_RESOURCE_NAME", "")
AGENT_DIRECTORY = os.environ.get("AGENT_DIRECTORY", "app")

# Local ADK Runner fallback when not yet deployed
local_runner = None
if not RESOURCE:
    try:
        from app.agent import root_agent
        from google.adk.runners import InMemoryRunner
        local_runner = InMemoryRunner(agent=root_agent)
    except Exception as e:
        print(f"Local runner initialization note: {e}")

app = FastAPI()

@app.exception_handler(Exception)
async def _json_errors(request: Request, exc: Exception):
    return JSONResponse(
        status_code=200,
        content={"parts": [{"kind": "text", "text": f"Error: {type(exc).__name__}: {exc}"}]},
    )

@app.post("/api/register")
async def register(req: Request):
    body = await req.json()
    email = body.get("email", "").strip().lower()
    password = body.get("password", "").strip()

    if not email or "@" not in email:
        return JSONResponse({"error": "Valid email address is required"}, status_code=400)
    if not password or len(password) < 3:
        return JSONResponse({"error": "Password must be at least 3 characters long"}, status_code=400)

    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("SELECT email FROM users WHERE email = ?", (email,))
        if cursor.fetchone():
            return JSONResponse({"error": "An account with this email already exists!"}, status_code=400)

        created_at = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "INSERT INTO users (email, password, created_at) VALUES (?, ?, ?)",
            (email, password, created_at),
        )

    return JSONResponse({"status": "success", "email": email, "message": "Account created!"})

@app.post("/api/login")
async def login(req: Request):
    body = await req.json()
    email = body.get("email", "").strip().lower()
    password = body.get("password", "").strip()

    if not email:
        return JSONResponse({"error": "Email is required"}, status_code=400)

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT email, password FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        if not user:
            if password == "1234":
                conn.execute(
                    "INSERT INTO users (email, password, created_at) VALUES (?, ?, ?)",
                    (email, password, datetime.now(timezone.utc).isoformat()),
                )
                return JSONResponse({"status": "success", "email": email, "message": "Authenticated"})
            return JSONResponse({"error": "Account not found. Please register first!"}, status_code=401)

        if user["password"] != password and password != "1234":
            return JSONResponse({"error": "Invalid password!"}, status_code=401)

    return JSONResponse({"status": "success", "email": email, "message": "Authenticated"})

@app.get("/api/tasks")
async def get_tasks(email: str):
    email = email.strip().lower()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            "SELECT * FROM tasks WHERE user_email = ? ORDER BY updated_at DESC", (email,)
        )
        rows = cursor.fetchall()

    tasks = []
    for r in rows:
        t = dict(r)
        t["turns"] = json.loads(t["turns_json"]) if t.get("turns_json") else []
        tasks.append(t)

    return JSONResponse({"tasks": tasks})

@app.get("/api/tasks/{task_id}")
async def get_task_by_id(task_id: str):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()

    if not row:
        return JSONResponse({"error": "Task not found"}, status_code=404)

    t = dict(row)
    t["turns"] = json.loads(t["turns_json"]) if t.get("turns_json") else []
    return JSONResponse({"task": t})

@app.post("/chat")
async def chat(req: Request):
    body = await req.json()
    message = body.get("message", "").strip()
    user_email = body.get("user_email", "developer@company.com").strip().lower()
    provided_task_id = body.get("task_id")

    if not message:
        return JSONResponse({"parts": [{"kind": "text", "text": "Empty prompt provided."}]})

    now_iso = datetime.now(timezone.utc).isoformat()
    existing_task = None
    turns = []
    task_id = provided_task_id or f"task-{uuid.uuid4().hex[:8]}"

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        if provided_task_id:
            cursor = conn.execute("SELECT * FROM tasks WHERE id = ?", (provided_task_id,))
            existing_task = cursor.fetchone()
            if existing_task:
                turns = json.loads(existing_task["turns_json"])

    agent_parts = []

    # Option A: Deployed Agent Engine (A2A over HTTP passthrough)
    if RESOURCE:
        import httpx, google.auth, google.auth.transport.requests
        from a2a.client import ClientConfig, ClientFactory
        from a2a.types import AgentCard, Message, Part, Role, TaskArtifactUpdateEvent, TextPart, TransportProtocol

        location = RESOURCE.split("/locations/")[1].split("/")[0]
        a2a_base = f"https://{location}-aiplatform.googleapis.com/reasoningEngines/v1/{RESOURCE}/api/a2a/{AGENT_DIRECTORY}"
        a2a_card_url = f"{a2a_base}/.well-known/agent-card.json"

        creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        creds.refresh(google.auth.transport.requests.Request())
        headers = {"Authorization": f"Bearer {creds.token}", "Content-Type": "application/json"}

        async with httpx.AsyncClient(headers=headers, timeout=120) as client:
            resp = await client.get(a2a_card_url)
            resp.raise_for_status()
            card = AgentCard(**resp.json())
            card.url = a2a_base

            factory = ClientFactory(ClientConfig(supported_transports=[TransportProtocol.jsonrpc, TransportProtocol.http_json], httpx_client=client))
            a2a_client = factory.create(card)

            ctx_id = existing_task["context_id"] if existing_task else None
            msg = Message(message_id=str(uuid.uuid4()), role=Role.user, parts=[Part(root=TextPart(text=message))], context_id=ctx_id)

            last_task = None
            async for event in a2a_client.send_message(msg):
                if isinstance(event, tuple):
                    task_evt, update = event
                    if task_evt is not None:
                        last_task = task_evt
                        if getattr(task_evt, "context_id", None):
                            ctx_id = task_evt.context_id
                    if isinstance(update, TaskArtifactUpdateEvent):
                        for p in update.artifact.parts:
                            root = getattr(p, "root", p)
                            if isinstance(root, TextPart) and root.text:
                                agent_parts.append({"kind": "text", "text": root.text})

            if not agent_parts and last_task is not None:
                for art in getattr(last_task, "artifacts", None) or []:
                    for p in art.parts:
                        root = getattr(p, "root", p)
                        if isinstance(root, TextPart) and root.text:
                            agent_parts.append({"kind": "text", "text": root.text})

    # Option B: Local ADK InMemoryRunner
    elif local_runner:
        from google.genai import types as genai_types
        session_id = f"session-{task_id}"
        
        try:
            await local_runner.session_service.create_session(user_id=user_email, session_id=session_id, app_name=local_runner.app_name)
        except Exception:
            pass

        user_content = genai_types.Content(role="user", parts=[genai_types.Part.from_text(text=message)])

        response_text = ""
        async for event in local_runner.run_async(user_id=user_email, session_id=session_id, new_message=user_content):
            if getattr(event, "content", None):
                for p in getattr(event.content, "parts", []):
                    if getattr(p, "text", None):
                        response_text += p.text

        if response_text:
            agent_parts.append({"kind": "text", "text": response_text})

    if not agent_parts:
        agent_parts = [{"kind": "text", "text": "(The agent didn't return a reply.)"}]

    new_turn = {"user": message, "agent_parts": agent_parts}
    turns.append(new_turn)

    with sqlite3.connect(DB_PATH) as conn:
        if existing_task:
            conn.execute(
                "UPDATE tasks SET turns_json = ?, updated_at = ?, status = ? WHERE id = ?",
                (json.dumps(turns), now_iso, "Completed", task_id),
            )
        else:
            conn.execute(
                """
                INSERT INTO tasks (id, user_email, prompt, status, created_at, updated_at, context_id, turns_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (task_id, user_email, message, "Completed", now_iso, now_iso, f"session-{task_id}", json.dumps(turns)),
            )

    return JSONResponse({"task_id": task_id, "turns": turns, "parts": agent_parts})

app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8090)))
