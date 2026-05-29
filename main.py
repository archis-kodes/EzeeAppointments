from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from bot_engine import get_response
from database import init_db
import uuid
import os

# =============================================================
# APP INITIALIZATION
# =============================================================

app = FastAPI(title="EzeeAppointments", version="2.0.0")

# Allow cross-origin requests from the chat UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =============================================================
# DATABASE STARTUP
# =============================================================

@app.on_event("startup")
def startup_event():
    init_db()
    print("✅ Database initialized")


# =============================================================
# REQUEST MODELS
# =============================================================

class ChatRequest(BaseModel):
    message: str
    session_id: str = ""


# =============================================================
# ROUTE: POST /chat
# =============================================================

@app.post("/chat")
def chat(body: ChatRequest):
    """
    Receives a user message and returns the bot's response.
    Called by the frontend every time the user hits Send.
    """
    user_message = body.message.strip()
    session_id   = body.session_id or str(uuid.uuid4())

    if not user_message:
        return JSONResponse({"error": "Empty message"}, status_code=400)

    bot_reply = get_response(user_message, session_id)

    return JSONResponse({
        "reply":      bot_reply,
        "session_id": session_id
    })



# =============================================================
# ROUTE: GET /health
# =============================================================

@app.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok", "bot": "EzeeAppointments v2.0"}


# =============================================================
# START THE SERVER
# =============================================================

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 5000))
    print(f"🚀 EzeeAppointments running at http://localhost:{port}")
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)