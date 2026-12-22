import os
import json
import urllib.request
import urllib.error
import time

LANGUAGES = {
    "python": 71,
    "javascript": 63,
    "typescript": 74,
    "c": 50,
    "cpp": 54,
    "java": 62,
    "rust": 73,
    "go": 60,
    "shell": 46,
    "sql": 82,
}

def enabled():
    return bool(os.getenv("JUDGE0_URL"))

def request(path, payload=None):
    base = os.environ["JUDGE0_URL"].rstrip("/")
    headers = {"Content-Type": "application/json"}

    key = os.getenv("JUDGE0_API_KEY")
    host = os.getenv("JUDGE0_API_HOST")

    if key:
        headers["X-RapidAPI-Key"] = key
    if host:
        headers["X-RapidAPI-Host"] = host

    req = urllib.request.Request(
        base + path,
        data=json.dumps(payload).encode()
        if payload is not None else None,
        headers=headers,
        method="POST" if payload is not None else "GET",
    )

    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read())

def execute(lang, code, stdin):
    if lang not in LANGUAGES:
        return "error", "Unsupported language", None

    try:
        submission = request(
            "/submissions?base64_encoded=false&wait=false",
            {
                "language_id": LANGUAGES[lang],
                "source_code": code,
                "stdin": stdin,
                "cpu_time_limit": 5,
                "wall_time_limit": 10,
                "memory_limit": 128000,
                "enable_network": False,
            },
        )

        token = submission["token"]
        deadline = time.monotonic() + 45

        while time.monotonic() < deadline:
            result = request(
                f"/submissions/{token}?base64_encoded=false"
            )

            status = result.get("status", {}).get("id", 0)

            if status in (1, 2):
                time.sleep(1)
                continue

            verdict = {
                3: "finished",
                4: "wrong_answer",
                5: "time_limit_exceeded",
                6: "compilation_error",
                13: "error",
                14: "error",
            }.get(status, "runtime_error")

            output = (
                result.get("stdout")
                if verdict == "finished"
                else result.get("compile_output")
                or result.get("stderr")
                or result.get("message")
            ) or ""

            memory = result.get("memory")

            return (
                verdict,
                output[:65536],
                int(memory * 1024)
                if memory is not None else None,
            )

        return "error", "Execution service timeout", None

    except Exception:
        return "error", "Remote execution unavailable", None
