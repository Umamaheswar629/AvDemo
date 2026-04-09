# MCP TOOLS LAYER - These functions are called by the AI agent in agent.py (Step 3)
# ==================================================================================
# MCP = Model Context Protocol
# Think of these as the "hands" of the AI agent — they let it interact with the
# real world (or in our case, the simulated AV infrastructure).
#
# Each tool mirrors what a real AV technician would do:
#   1. check_av_status  → Walk into the room and check what's happening
#   2. diagnose_issue   → Figure out WHY something is broken
#   3. fix_issue        → Apply the fix and verify it worked
#
# In Step 3, the Gemini agent will decide WHICH tool to call and in WHAT order.
# ==================================================================================

import json
import os
import time
from datetime import datetime

# ──────────────────────────────────────────────
# HELPER: Load room data from data.json
# ──────────────────────────────────────────────
# We read the JSON file every time a tool is called so we always
# get the freshest data (important when multiple tools run in sequence).

def _load_rooms() -> dict:
    """
    Internal helper — reads data.json and returns the full rooms dictionary.
    The underscore prefix is a Python convention meaning 'private / internal use'.
    """
    data_path = os.path.join(os.path.dirname(__file__), "data.json")
    with open(data_path, "r") as f:
        data = json.load(f)
    return data.get("rooms", {})


# ──────────────────────────────────────────────
# DIAGNOSIS KNOWLEDGE BASE
# ──────────────────────────────────────────────
# This maps every known issue string to its root cause, recommended fix,
# and estimated repair time.  In a production system this could come
# from a database or an AI model — here we hard-code it for clarity.

DIAGNOSIS_MAP = {
    "HDMI cable disconnected": {
        "root_cause": "Physical cable disconnected from port",
        "recommended_fix": "Reconnect HDMI cable to display port",
        "estimated_time": "2 minutes",
    },
    "Audio not working": {
        "root_cause": "Audio driver crashed or muted",
        "recommended_fix": "Restart audio service and unmute system",
        "estimated_time": "3 minutes",
    },
    "Display lag detected": {
        "root_cause": "GPU rendering overload",
        "recommended_fix": "Restart display adapter and clear cache",
        "estimated_time": "5 minutes",
    },
    "Projector offline": {
        "root_cause": "Projector lost network connection",
        "recommended_fix": "Power cycle projector and reconnect to network",
        "estimated_time": "4 minutes",
    },
}

# Maps each issue to the success message returned after a simulated fix
FIX_ACTION_MAP = {
    "HDMI cable disconnected": "HDMI cable reconnected successfully",
    "Audio not working": "Audio service restarted and system unmuted",
    "Display lag detected": "Display adapter restarted and cache cleared",
    "Projector offline": "Projector power-cycled and reconnected to network",
}


# ══════════════════════════════════════════════
# TOOL 1: check_av_status
# ══════════════════════════════════════════════

def check_av_status(room: str) -> dict:
    """
    Check the current AV system status for a specific room.

    This is the FIRST tool the agent typically calls — it gathers
    information before deciding what to do next.

    Args:
        room: The room identifier, e.g. "Room101"

    Returns:
        dict with keys: room, status, issue, severity, last_checked
        OR an error dict if the room is not found.
    """
    print(f"[Tool: check_av_status] >> Looking up AV status for {room}...")

    # Load the latest room data from disk
    rooms = _load_rooms()

    # If the room doesn't exist, return an error
    if room not in rooms:
        print(f"[Tool: check_av_status] !! Room '{room}' not found in data.json")
        return {"error": "Room not found", "room": room}

    # Pull out the room's data
    room_data = rooms[room]

    print(f"[Tool: check_av_status] OK Found {room} -- status: {room_data['status']}")

    # Build and return the result
    return {
        "room": room,
        "status": room_data["status"],
        "issue": room_data["issue"],
        "severity": room_data["severity"],
        "last_checked": room_data["last_checked"],
    }


# ══════════════════════════════════════════════
# TOOL 2: diagnose_issue
# ══════════════════════════════════════════════

def diagnose_issue(room: str) -> dict:
    """
    Diagnose the root cause of an AV issue in a specific room.

    The agent calls this AFTER check_av_status confirms there is a
    problem.  It maps the issue string to a known root cause and
    a recommended fix from our knowledge base.

    Args:
        room: The room identifier, e.g. "Room101"

    Returns:
        dict with keys: room, issue, root_cause, recommended_fix, estimated_time
        OR an error dict if the room is not found or has no issue.
    """
    print(f"[Tool: diagnose_issue] >> Diagnosing AV issue in {room}...")

    # Load the latest room data
    rooms = _load_rooms()

    # Room not found guard
    if room not in rooms:
        print(f"[Tool: diagnose_issue] !! Room '{room}' not found in data.json")
        return {"error": "Room not found", "room": room}

    room_data = rooms[room]
    issue = room_data.get("issue")

    # If the room is healthy (no issue), let the caller know
    if issue is None:
        print(f"[Tool: diagnose_issue] OK {room} is healthy -- no issues to diagnose")
        return {
            "room": room,
            "issue": None,
            "root_cause": "No issue detected",
            "recommended_fix": "No action needed",
            "estimated_time": "0 minutes",
        }

    # Look up the diagnosis from our knowledge base
    diagnosis = DIAGNOSIS_MAP.get(issue)

    if diagnosis is None:
        # Unknown issue type — shouldn't happen with our data, but safety first
        print(f"[Tool: diagnose_issue] ?? Unknown issue type: '{issue}'")
        return {
            "room": room,
            "issue": issue,
            "root_cause": "Unknown — requires manual inspection",
            "recommended_fix": "Dispatch technician for manual review",
            "estimated_time": "Unknown",
        }

    print(f"[Tool: diagnose_issue] >> Issue: {issue}")
    print(f"[Tool: diagnose_issue] >> Root cause: {diagnosis['root_cause']}")
    print(f"[Tool: diagnose_issue] >> Fix: {diagnosis['recommended_fix']}")

    return {
        "room": room,
        "issue": issue,
        "root_cause": diagnosis["root_cause"],
        "recommended_fix": diagnosis["recommended_fix"],
        "estimated_time": diagnosis["estimated_time"],
    }


# ══════════════════════════════════════════════
# TOOL 3: fix_issue
# ══════════════════════════════════════════════

def fix_issue(room: str) -> dict:
    """
    Simulate applying a fix to resolve the AV issue in a room.

    This is the FINAL tool the agent calls after diagnosing the problem.
    It simulates the repair with a short delay (like a real operation),
    then reports the result.

    NOTE: The fix is applied IN MEMORY only — data.json is NOT modified.
    In a real system this would call hardware APIs or run scripts.

    Args:
        room: The room identifier, e.g. "Room101"

    Returns:
        dict with keys: room, action_taken, status_before, status_after,
                        resolved, timestamp
        OR an error dict if the room is not found.
    """
    print(f"[Tool: fix_issue] >> Attempting to fix AV issue in {room}...")

    # Load the latest room data
    rooms = _load_rooms()

    # Room not found guard
    if room not in rooms:
        print(f"[Tool: fix_issue] !! Room '{room}' not found in data.json")
        return {"error": "Room not found", "room": room}

    room_data = rooms[room]
    issue = room_data.get("issue")
    status_before = room_data["status"]

    # If there's no issue, nothing to fix
    if issue is None:
        print(f"[Tool: fix_issue] OK {room} is already healthy -- no fix needed")
        return {
            "room": room,
            "action_taken": "No action needed — room is already online",
            "status_before": status_before,
            "status_after": status_before,
            "resolved": True,
            "timestamp": datetime.now().isoformat(),
        }

    # Look up the fix action description
    action = FIX_ACTION_MAP.get(issue, f"Applied generic fix for: {issue}")

    # ── Simulate real work with a delay ──
    print(f"[Tool: fix_issue] .. Applying fix: {action}")
    print(f"[Tool: fix_issue] .. Please wait -- simulating repair...")
    time.sleep(1.5)  # 1.5 second delay to mimic a real operation

    # ── Simulate updating the room status (in memory, NOT in the file) ──
    # In a production system, this would update a database or call a device API
    print(f"[Tool: fix_issue] OK Fix applied! {room} is now ONLINE")

    return {
        "room": room,
        "action_taken": action,
        "status_before": status_before,
        "status_after": "online",
        "resolved": True,
        "timestamp": datetime.now().isoformat(),
    }


# ══════════════════════════════════════════════
# MCP TOOL REGISTRY
# ══════════════════════════════════════════════
# Step 3 uses this dictionary to call tools by name.
# When Gemini says "call check_av_status with room=Room101",
# the agent loop does:   TOOLS_REGISTRY["check_av_status"]("Room101")
#
# This pattern is called "dynamic dispatch" — the agent picks
# the function at runtime based on the model's output.

TOOLS_REGISTRY = {
    "check_av_status": check_av_status,
    "diagnose_issue": diagnose_issue,
    "fix_issue": fix_issue,
}


# ══════════════════════════════════════════════
# TOOL DESCRIPTIONS (injected into Gemini prompt)
# ══════════════════════════════════════════════

def get_tools_description() -> str:
    """
    Returns a human-readable description of all available tools.

    This exact string gets injected into the Gemini system prompt in Step 3
    so the AI model knows what tools it can call and what each one does.

    Returns:
        A formatted multi-line string listing every tool.
    """
    return """Available tools:
- check_av_status(room): Checks current AV system status for a room. Returns status, issue, severity.
- diagnose_issue(room): Diagnoses the root cause of the AV issue. Returns root_cause and recommended_fix.
- fix_issue(room): Applies the fix to resolve the AV issue. Returns action_taken and resolved status."""


# ══════════════════════════════════════════════
# STANDALONE TEST (run this file directly to test)
# ══════════════════════════════════════════════
# Usage:  python tools.py
# This block only runs when you execute this file directly,
# NOT when it is imported by agent.py in Step 3.

if __name__ == "__main__":
    print("=" * 60)
    print("  MCP Tools — Manual Test Run")
    print("=" * 60)

    print("\n--- Test 1: check_av_status('Room101') ---")
    result1 = check_av_status("Room101")
    print(f"Result: {json.dumps(result1, indent=2)}")

    print("\n--- Test 2: diagnose_issue('Room101') ---")
    result2 = diagnose_issue("Room101")
    print(f"Result: {json.dumps(result2, indent=2)}")

    print("\n--- Test 3: fix_issue('Room101') ---")
    result3 = fix_issue("Room101")
    print(f"Result: {json.dumps(result3, indent=2)}")

    print("\n--- Test 4: check_av_status('Room999') [error case] ---")
    result4 = check_av_status("Room999")
    print(f"Result: {json.dumps(result4, indent=2)}")

    print("\n--- Tool Descriptions ---")
    print(get_tools_description())

    print("\n" + "=" * 60)
    print("  All tests complete!")
    print("=" * 60)
