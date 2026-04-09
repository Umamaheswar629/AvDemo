"""
AV Monitor Backend - FastAPI Application
=========================================
This is the main entry point for the AV Monitor backend service.
It provides REST API endpoints for analyzing audio/visual issues
in conference rooms.

Built with FastAPI for high performance and automatic API documentation.
"""

# ──────────────────────────────────────────────
# IMPORTS
# ──────────────────────────────────────────────
from fastapi import FastAPI                     # The web framework
from fastapi.middleware.cors import CORSMiddleware  # Allows frontend to call our API
from pydantic import BaseModel, Field           # For request/response validation
from typing import Optional                     # For optional response fields
from datetime import datetime                   # For timestamps
import json                                     # For reading data.json
import os                                       # For environment variables
from dotenv import load_dotenv                  # Loads .env file into environment
from contextlib import asynccontextmanager      # For lifespan events

# Step 3: Import the agentic AI core
from agent import run_agent

# ──────────────────────────────────────────────
# LOAD ENVIRONMENT VARIABLES
# ──────────────────────────────────────────────
# This reads the .env file and makes variables available via os.getenv()
load_dotenv()

GCP_PROJECT_ID = os.getenv("GCP_PROJECT_ID", "av-monitor-project")
GCP_REGION = os.getenv("GCP_REGION", "us-central1")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")

# ──────────────────────────────────────────────
# CREATE THE FASTAPI APPLICATION
# ──────────────────────────────────────────────
# metadata appears in the auto-generated Swagger docs at /docs
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Log configuration details when the server starts."""
    print("=" * 50)
    print("  AV Monitor API — Starting Up")
    print(f"  Project : {GCP_PROJECT_ID}")
    print(f"  Region  : {GCP_REGION}")
    print(f"  Env     : {ENVIRONMENT}")
    print("=" * 50)
    yield

app = FastAPI(
    title="AV Monitor API",
    description="Backend service for monitoring and diagnosing audio/visual issues in conference rooms.",
    version="1.0.0",
    docs_url="/docs",       # Swagger UI lives here
    redoc_url="/redoc",     # Alternative docs page
    lifespan=lifespan,
)

# ──────────────────────────────────────────────
# CORS MIDDLEWARE
# ──────────────────────────────────────────────
# CORS (Cross-Origin Resource Sharing) controls which websites
# can call our API. We allow the Angular dev server (localhost:4200)
# and all origins for production flexibility.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",   # Angular dev server
        "*",                       # Allow all origins for prod/testing
    ],
    allow_credentials=True,        # Allow cookies / auth headers
    allow_methods=["*"],           # Allow GET, POST, PUT, DELETE, etc.
    allow_headers=["*"],           # Allow any HTTP header
)

# ──────────────────────────────────────────────
# PYDANTIC MODELS (Request & Response Schemas)
# ──────────────────────────────────────────────
# Pydantic models validate incoming data automatically.
# If someone sends bad data, FastAPI returns a clear error.


class AnalyzeIssueRequest(BaseModel):
    """
    The shape of the JSON body the client sends to POST /analyze_issue.

    Example:
        {
            "room": "Room101",
            "issue": "AV not working"
        }
    """
    room: str = Field(
        ...,                          # "..." means this field is required
        example="Room101",
        description="The room identifier, e.g. Room101"
    )
    issue: str = Field(
        ...,
        example="AV not working",
        description="A short description of the AV issue"
    )


class AnalyzeIssueResponse(BaseModel):
    """
    The shape of the JSON response returned by POST /analyze_issue.

    Step 3 update: Now includes room, issue, and steps_taken from the agent.

    Example:
        {
            "logs": ["[12:30:45] Agent started...", "[12:30:46] Checking AV status..."],
            "final_status": "resolved",
            "room": "Room101",
            "issue": "AV not working",
            "steps_taken": 4
        }
    """
    logs: list[str] = Field(
        ...,
        description="A list of timestamped log messages from the agent"
    )
    final_status: str = Field(
        ...,
        example="resolved",
        description="Final status: resolved, escalated, or failed"
    )
    room: Optional[str] = Field(
        None,
        example="Room101",
        description="The room that was analyzed"
    )
    issue: Optional[str] = Field(
        None,
        example="AV not working",
        description="The original issue description"
    )
    steps_taken: Optional[int] = Field(
        None,
        example=4,
        description="Number of agent loop iterations"
    )


class HealthResponse(BaseModel):
    """
    The shape of the JSON response returned by GET /health.
    """
    status: str = Field(..., example="ok")
    project: str = Field(..., example="av-monitor-project")

# ──────────────────────────────────────────────
# HELPER: Load Room Data from data.json
# ──────────────────────────────────────────────
# This function reads the room information from our local JSON file.
# In a real production app, this would come from a database.


def load_room_data() -> dict:
    """Read and return the contents of data.json as a Python dictionary."""
    data_path = os.path.join(os.path.dirname(__file__), "data.json")
    with open(data_path, "r") as f:
        return json.load(f)

# ──────────────────────────────────────────────
# ENDPOINT: GET /health
# ──────────────────────────────────────────────
# A health-check endpoint so you (or a load balancer) can verify
# the server is running and correctly configured.


@app.get(
    "/health",
    response_model=HealthResponse,
    summary="Health Check",
    tags=["System"],
)
def health_check():
    """
    Returns the health status of the API and the configured GCP project.
    Use this to verify the server is alive.
    """
    return HealthResponse(
        status="ok",
        project=GCP_PROJECT_ID,
    )

# ──────────────────────────────────────────────
# ENDPOINT: POST /analyze_issue
# ──────────────────────────────────────────────
# This is the main endpoint. The Angular frontend will call this
# when a user reports an AV issue in a room.
#
# Step 3: Now powered by the Gemini agentic AI pipeline.
# The agent calls MCP tools (check -> diagnose -> fix) and
# returns real-time logs of its decision-making process.


@app.post(
    "/analyze_issue",
    response_model=AnalyzeIssueResponse,
    summary="Analyze an AV Issue",
    tags=["Analysis"],
)
def analyze_issue(request: AnalyzeIssueRequest):
    """
    Accepts an AV issue report for a specific room and invokes
    the Gemini-powered agentic AI pipeline.

    The agent will:
    1. Check the room's AV status
    2. Diagnose the root cause
    3. Apply the fix
    4. Return timestamped logs of every step
    """

    # Run the agentic AI pipeline (Step 3 — replaces the old stub)
    result = run_agent(request.room, request.issue)

    # The agent returns a dict that matches our AnalyzeIssueResponse model
    return AnalyzeIssueResponse(
        logs=result["logs"],
        final_status=result["final_status"],
        room=result.get("room"),
        issue=result.get("issue"),
        steps_taken=result.get("steps_taken"),
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
