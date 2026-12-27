"""A small local HTTP server that speaks the OpenAI/Groq chat format.

It lets the tests run the REAL CrewAI agents, tools and HTTP client without an
API key or internet. It is not an AI: it builds simple answers from the prompt
and from the tool results that CrewAI sends back.
"""

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _tool_results(messages) -> list:
    results = []
    for message in messages:
        if message["role"] == "tool":
            try:
                results.append(json.loads(message["content"]))
            except (json.JSONDecodeError, TypeError):
                pass
    return results


def _itinerary(prompt: str, places: list[dict]) -> dict:
    slots = json.loads(re.search(r"at the destination: (\{.*?\})\n", prompt).group(1))
    used, days = set(), []
    for day, names in slots.items():
        row = {"day": int(day)}
        for name in names:
            place = next((p for p in places if p["id"] not in used and name in p["fits_slots"]), None)
            if place:
                used.add(place["id"])
                row[name] = place["id"]
        days.append(row)
    return {"days": days, "reason": "Simple test itinerary"}


def answer(messages: list[dict]) -> dict:
    """Return a valid JSON answer for whichever task the prompt describes."""
    prompt = "\n".join(str(m.get("content") or "") for m in messages if m["role"] in ("system", "user"))
    rows = _tool_results(messages)
    records = {r[0]["id"][:3]: r for r in rows if isinstance(r, list) and r}
    if '"trip_focus"' in prompt:
        return {k: "Follow the traveller's request" for k in (
            "trip_focus", "transport_hotel_instructions", "activities_instructions",
            "weather_instructions", "budget_instructions")}
    if '"food_tier"' in prompt:
        return {"route_id": "invented_route", "hotel_id": "invented_hotel", "food_tier": "budget",
                "days": [{"day": 1, "morning": "invented_place"}]}
    if '"route_id"' in prompt:
        return {"route_id": records["rte"][-1]["id"], "hotel_id": records["htl"][-1]["id"], "reason": "Test choice"}
    if '"option_id"' in prompt:
        allowed = json.loads(re.search(r"Allowed cheaper options: (\[.*?\])\n", prompt).group(1))
        return {"option_id": allowed[-1]["id"], "reason": "Test choice"}
    if '"replacements"' in prompt:
        return {"replacements": []}
    if '"packing_list"' in prompt:
        return {"summary": "The estimated weather is cool.", "packing_list": ["Jacket", "Shoes", "Umbrella"],
                "travel_tips": ["Start early"]}
    if '"verdict"' in prompt:
        within = '"within_budget":true' in prompt
        return {"verdict": "within_budget" if within else "over_budget",
                "explanation": "This follows the Python calculation.", "revision_requests": []}
    if '"title"' in prompt:
        return {"title": "AI test trip", "summary": "A short summary written by the fake test model.",
                "travel_tips": ["Confirm timings"]}
    return _itinerary(prompt, records["plc"])


class FakeLLMServer:
    """behaviour: good | bad_json | unknown_ids | first_bad | quota"""

    def __init__(self, behaviour: str = "good"):
        self.behaviour = behaviour
        self.requests: list[dict] = []
        self.tools_called: set[str] = set()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.requests.append(body)
                if outer.behaviour == "quota":
                    self._send(429, {"error": {"message": "Rate limit reached", "code": "rate_limit_exceeded"}})
                else:
                    self._send(200, outer._completion(body))

            def _send(self, status: int, body: dict):
                payload = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *_):
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_port}/v1"
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def _completion(self, body: dict) -> dict:
        messages = body["messages"]
        prompt = "\n".join(str(m.get("content") or "") for m in messages)
        wanted = [t["function"]["name"] for t in body.get("tools") or []
                  if t["function"]["name"] in prompt.split("Trip request", 1)[-1]]
        done = any(m["role"] == "tool" for m in messages)
        if wanted and not done and "Do not call tools" not in prompt:
            self.tools_called.update(wanted)
            origin = re.search(r'"from":\s*"(\w+)"', prompt).group(1)
            destination = re.search(r'"to":\s*"(\w+)"', prompt).group(1)
            calls = [{"id": f"call_{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(
                {"origin": origin, "destination": destination} if "route" in name
                else {"destination_id": destination})}} for i, name in enumerate(wanted)]
            message = {"role": "assistant", "content": None, "tool_calls": calls}
            finish = "tool_calls"
        else:
            message, finish = {"role": "assistant", "content": self._text(messages, prompt)}, "stop"
        return {"id": "test", "object": "chat.completion", "created": 0, "model": body["model"],
                "choices": [{"index": 0, "message": message, "finish_reason": finish}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}

    def _text(self, messages: list[dict], prompt: str) -> str:
        retry = "previous answer was rejected" in prompt
        if self.behaviour == "bad_json" or (self.behaviour == "first_bad" and not retry):
            return "Sorry, here is your plan in words."
        result = answer(messages)
        if self.behaviour == "unknown_ids" and "hotel_id" in result:
            result["hotel_id"] = "htl_invented_palace"
        return f"```json\n{json.dumps(result)}\n```"
