"""Response handling for the Open Notebook API."""

import json


def final_ask_answer(body: str) -> str:
    """Extract the final answer from Open Notebook's single-line SSE events."""
    answer = None
    for line in body.split("\n"):
        if not line.startswith("data:"):
            continue
        event = json.loads(line[5:])
        if not isinstance(event, dict):
            raise ValueError("Invalid ask event")
        match event.get("type"):
            case "error":
                raise ValueError("Ask failed")
            case "final_answer":
                answer = event.get("content")
            case "complete":
                answer = event.get("final_answer") or answer
    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("Missing final answer")
    return answer
