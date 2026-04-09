# AGENTIC AI CORE - This is where the Agent decides which MCP tool to call next
# ==============================================================================
# This file implements a ReAct-style agent loop powered by Groq (Llama 3).
#
# ReAct pattern = Reason -> Act -> Observe -> Repeat
#   1. LLM REASONS about the current situation
#   2. LLM ACTS by choosing a tool to call (via "CALL: tool_name(room)")
#   3. We OBSERVE the tool's output and feed it back to LLM
#   4. REPEAT until LLM says "RESOLVED" or we hit the max iteration limit
#
# ==============================================================================

import re
import json
import os
from datetime import datetime
from dotenv import load_dotenv

# Import our MCP tools from Step 2
from tools import TOOLS_REGISTRY, get_tools_description

# We use the Groq SDK for ultra-fast, free-tier inference using Llama 3
try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    print("[Agent] WARNING: groq SDK not installed. Install with: pip install groq")

# ──────────────────────────────────────────────
# LOAD ENVIRONMENT VARIABLES
# ──────────────────────────────────────────────
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# ──────────────────────────────────────────────
# CONSTANTS
# ──────────────────────────────────────────────
MAX_ITERATIONS = 10                  # Safety limit
GROQ_MODEL = "llama-3.3-70b-versatile"       # Fast reasoning model on Groq

# ──────────────────────────────────────────────
# HELPER: Generate a timestamped log entry
# ──────────────────────────────────────────────


def _log(message: str) -> str:
    timestamp = datetime.now().strftime("%H:%M:%S")
    entry = f"[{timestamp}] {message}"
    print(f"[Agent] {entry}")
    return entry


# ──────────────────────────────────────────────
# HELPER: Parse LLM response for tool calls
# ──────────────────────────────────────────────


def _parse_llm_response(response_text: str) -> dict:
    """
    Parse LLM text response to determine the next action.
    """
    parsed = {"raw_text": response_text, "action": "unknown"}

    tool_call_match = re.search(r"CALL:\s*(\w+)\((\w+)\)", response_text)
    if tool_call_match:
        parsed["action"] = "call_tool"
        parsed["tool_name"] = tool_call_match.group(1)
        parsed["room"] = tool_call_match.group(2)
        return parsed

    if "RESOLVED" in response_text.upper():
        parsed["action"] = "resolved"
        return parsed

    if "ESCALATE" in response_text.upper():
        parsed["action"] = "escalate"
        return parsed

    return parsed


# ══════════════════════════════════════════════
# MAIN AGENT FUNCTION
# ══════════════════════════════════════════════


def run_agent(room: str, issue: str) -> dict:
    logs = []
    steps_taken = 0

    logs.append(_log(f"Agent started for {room} -- Issue: {issue}"))

    # ──────────────────────────────────────────
    # STEP 1: Configure Groq SDK
    # ──────────────────────────────────────────
    if not GROQ_AVAILABLE:
        logs.append(_log("ERROR: groq SDK not installed"))
        return {"logs": logs, "final_status": "failed", "room": room, "issue": issue, "steps_taken": 0}

    if not GROQ_API_KEY:
        logs.append(_log("ERROR: GROQ_API_KEY not set in .env"))
        return {"logs": logs, "final_status": "failed", "room": room, "issue": issue, "steps_taken": 0}

    try:
        client = Groq(api_key=GROQ_API_KEY)
        logs.append(_log(f"Groq SDK configured -- Model: {GROQ_MODEL}"))
    except Exception as e:
        logs.append(_log(f"ERROR: Failed to configure Groq SDK -- {str(e)}"))
        return {"logs": logs, "final_status": "failed", "room": room, "issue": issue, "steps_taken": 0}

    # ──────────────────────────────────────────
    # STEP 2: Build the system prompt
    # ──────────────────────────────────────────
    tools_description = get_tools_description()

    system_prompt = f"""You are an expert AV (Audio Visual) support technician agent.
Your job is to diagnose and fix AV issues in meeting rooms systematically.

You have access to these tools:
{tools_description}

STRICT RULES you must follow:
1. Always call check_av_status FIRST to understand the current state
2. Always call diagnose_issue SECOND to find the root cause
3. Always call fix_issue LAST to apply the fix
4. After each tool call, analyze the result before deciding next step
5. When the issue is resolved, respond with exactly: RESOLVED
6. If you cannot fix the issue, respond with exactly: ESCALATE
7. Format every tool call exactly like this: CALL: tool_name(room_name)
8. Never skip steps -- always follow the order: check -> diagnose -> fix

Current issue: {issue} in {room}
Start by checking the AV status."""

    logs.append(_log("System prompt built with tool descriptions"))

    # ──────────────────────────────────────────
    # STEP 3: Initialize conversation history
    # ──────────────────────────────────────────
    # Using the standard OpenAI/Groq array of message dicts
    messages = [
        {"role": "system", "content": system_prompt}
    ]

    logs.append(_log("Chat session started via Groq completions"))
    print("=" * 50)
    print("  AGENT LOOP STARTED")
    print("=" * 50)

    final_status = "failed"
    next_user_content = "Analyze the situation and tell me your first action."

    for iteration in range(1, MAX_ITERATIONS + 1):
        steps_taken = iteration
        logs.append(_log(f"--- Iteration {iteration}/{MAX_ITERATIONS} ---"))

        # Append the next command/observation from the user system
        messages.append({"role": "user", "content": next_user_content})

        # ── Ask Groq ──
        try:
            chat_completion = client.chat.completions.create(
                messages=messages,
                model=GROQ_MODEL,
                temperature=0.0
            )
            response_text = chat_completion.choices[0].message.content.strip()
            
            # Save Assistant's reply
            messages.append({"role": "assistant", "content": response_text})
            logs.append(_log(f"Agent response: {response_text[:200]}"))  

        except Exception as e:
            error_msg = str(e)
            logs.append(_log(f"ERROR: Groq API call failed -- {error_msg}"))
            final_status = "failed"
            break

        # ── Parse what the Agent wants to do ──
        parsed = _parse_llm_response(response_text)

        # ── Handle: Tool Call ──
        if parsed["action"] == "call_tool":
            tool_name = parsed["tool_name"]
            tool_room = parsed["room"]

            logs.append(_log(f"Agent wants to call: {tool_name}({tool_room})"))

            # MCP TOOL EXECUTION
            if tool_name in TOOLS_REGISTRY:
                try:
                    tool_function = TOOLS_REGISTRY[tool_name]
                    tool_result = tool_function(tool_room)
                    tool_result_str = json.dumps(tool_result, indent=2)

                    logs.append(_log(f"Tool '{tool_name}' returned:"))
                    for key, value in tool_result.items():
                        logs.append(_log(f"  {key}: {value}"))

                except Exception as e:
                    tool_result_str = json.dumps({"error": f"Tool execution failed: {str(e)}"})
                    logs.append(_log(f"ERROR: Tool '{tool_name}' crashed -- {str(e)}"))
            else:
                tool_result_str = json.dumps({"error": f"Unknown tool: {tool_name}"})
                logs.append(_log(f"WARNING: Tool '{tool_name}' not found in TOOLS_REGISTRY"))

            next_user_content = (
                f"Tool result for {tool_name}({tool_room}):\n{tool_result_str}\n"
                f"Analyze this result and decide your next step using CALL:, RESOLVED or ESCALATE."
            )

        # ── Handle: Issue Resolved ──
        elif parsed["action"] == "resolved":
            logs.append(_log(f"Issue RESOLVED for {room}"))
            final_status = "resolved"
            break

        # ── Handle: Escalation Needed ──
        elif parsed["action"] == "escalate":
            logs.append(_log(f"Issue ESCALATED for {room} -- requires human intervention"))
            final_status = "escalated"
            break

        # ── Handle: Unknown Response ──
        else:
            logs.append(_log(f"Agent gave an unexpected response, requesting clarification..."))
            next_user_content = (
                "Your response did not follow the expected format. "
                "Please respond with either:\n"
                "- CALL: tool_name(room_name)\n"
                "- RESOLVED\n"
                "- ESCALATE\n"
            )

    else:
        logs.append(_log(f"WARNING: Max iterations ({MAX_ITERATIONS}) reached without resolution"))
        final_status = "failed"

    # ──────────────────────────────────────────
    # STEP 4: Build and return the final result
    # ──────────────────────────────────────────
    logs.append(_log(f"Agent finished -- Status: {final_status} | Steps: {steps_taken}"))

    print("=" * 50)
    print(f"  AGENT LOOP FINISHED -- {final_status.upper()}")
    print("=" * 50)

    return {
        "logs": logs,
        "final_status": final_status,
        "room": room,
        "issue": issue,
        "steps_taken": steps_taken,
    }


if __name__ == "__main__":
    result = run_agent("Room101", "AV not working")
    print(json.dumps(result, indent=2))
