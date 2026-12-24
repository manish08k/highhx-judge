import base64
import logging
import free_mode
import wasm_runner
import sql_runner
import docker_runner
import scale_queue
import judge_health
import judge_http_client
import os
import json
import urllib.request
import urllib.error
import time
import threading

_catalog_lock = threading.Lock()
_catalog_cache = {}
INTERACTIVE = threading.BoundedSemaphore(max(1, int(os.getenv("HIGHHX_INTERACTIVE_SLOTS", "2"))))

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

def docker_backend():
    if os.getenv("HIGHHX_NATIVE_BACKEND") != "docker":
        return False
    return not free_mode.enabled() or scale_queue.enabled()

def local_languages():
    """Languages that run in our own sandbox: free, and no network round trip."""
    found = []
    if wasm_runner.available(): found.append("python")
    if wasm_runner.javascript_available(): found.append("javascript")
    if found or free_mode.enabled() or docker_backend(): found.append("sql")
    return found

def available_languages():
    if judge_http_client.enabled(): return judge_http_client.languages()
    if docker_backend() and scale_queue.enabled():
        return judge_health.status()["languages"]  # only what live workers passed
    return list(dict.fromkeys(local_languages() + list(native_languages())))

def enabled():
    return bool(available_languages())

def judge_url():
    backend = os.getenv("HIGHHX_NATIVE_BACKEND", "judge0")
    keys = {"judge0": "JUDGE0_URL", "isolate": "HIGHHX_ISOLATE_JUDGE0_URL", "firecracker": "HIGHHX_FIRECRACKER_JUDGE0_URL"}
    if backend not in keys:
        raise ValueError("Unknown native backend")
    return os.getenv(keys[backend], "").rstrip("/")

def native_languages():
    """Discover supported configured IDs; never advertise an unreachable backend."""
    if docker_backend():
        return dict.fromkeys(docker_runner.LANGUAGES)
    # An external Judge0 cannot be verified from here, so it is off unless chosen.
    if os.getenv("HIGHHX_ALLOW_EXTERNAL_JUDGE") != "1":
        return {}
    url = judge_url()
    if not url:
        return {}
    with _catalog_lock:
        expires, cached = _catalog_cache.get(url, (0, {}))
        if time.monotonic() < expires:
            return cached.copy()
        try:
            rows = request('/languages', timeout=3)
            ids = {row['id'] for row in rows if not row.get('is_archived', False)}
            found = {lang: ident for lang, ident in LANGUAGES.items() if ident in ids}
            ttl = 60
        except Exception:
            found, ttl = {}, 5
        _catalog_cache[url] = (time.monotonic() + ttl, found)
        return found.copy()

def request(path, payload=None, timeout=20):
    base = judge_url()
    if not base:
        raise RuntimeError("Native execution endpoint unavailable")
    headers = {"Content-Type": "application/json", "User-Agent": "highhx-judge"}
    token = os.getenv("JUDGE0_AUTH_TOKEN")
    if token:
        headers["X-Auth-Token"] = token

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

    with urllib.request.urlopen(req, timeout=timeout) as response:
        return json.loads(response.read())

def encode(text):
    return base64.b64encode(text.encode()).decode()

def decode(text):
    return base64.b64decode(text).decode(errors="replace") if text else ""

def verdict_of(result):
    status = result.get("status", {}).get("id", 0)
    verdict = {3: "finished", 4: "wrong_answer", 5: "time_limit_exceeded",
               6: "compilation_error", 13: "error", 14: "error"}.get(status, "runtime_error")
    output = decode(result.get("stdout")) if verdict == "finished" else (
        decode(result.get("compile_output")) or decode(result.get("stderr")) or decode(result.get("message")))
    memory = result.get("memory")
    elapsed = round(float(result.get("time") or 0) * 1000)
    return verdict, output[:65536], int(memory * 1024) if memory is not None else None, elapsed

def judge0_batch(lang, items):
    """items is a list of (source, stdin). Judge0 accepts 20 submissions per batch."""
    results = []
    try:
        for start in range(0, len(items), 20):
            payload = {"submissions": [{"language_id": LANGUAGES[lang], "source_code": encode(code),
                       "stdin": encode(stdin), "cpu_time_limit": 5, "wall_time_limit": 10,
                       "memory_limit": 128000, "max_file_size": 64, "max_processes_and_or_threads": 60, "enable_network": False} for code, stdin in items[start:start + 20]]}
            tokens = [row["token"] for row in request("/submissions/batch?base64_encoded=true", payload)]
            deadline, delay = time.monotonic() + 60, 0.2
            while True:
                rows = request("/submissions/batch?base64_encoded=true&tokens=" + ",".join(tokens) +
                               "&fields=status,stdout,stderr,compile_output,message,memory,time")["submissions"]
                if all(row["status"]["id"] > 2 for row in rows): break
                if time.monotonic() > deadline: raise TimeoutError()
                time.sleep(delay)
                delay = min(delay * 1.5, 1)
            results += [verdict_of(row) for row in rows]
    except Exception:
        results += [("error", "Remote execution unavailable", None, 0)] * (len(items) - len(results))
    return results

def execute_batch(lang, items, progress=None):
    """Returns (status, output, memory_bytes, elapsed_ms) for each (source, stdin)."""
    if judge_http_client.enabled(): return judge_http_client.execute_batch(lang, items, progress)
    if docker_backend() and lang in docker_runner.LANGUAGES:
        return docker_runner.execute_batch(lang, items, progress)
    if lang in local_languages():
        if lang != "sql":
            return wasm_runner.execute_batch(items, progress, lang)
        rows = []
        for code, stdin in items:
            start = time.monotonic()
            rows.append((*sql_runner.execute(code, stdin), round((time.monotonic() - start) * 1000)))
        return rows
    if lang in native_languages():
        return judge0_batch(lang, items)
    return [("error", "Execution backend unavailable for this language", None, 0)] * len(items)

def execute(lang, code, stdin):
    if judge_http_client.enabled(): return execute_batch(lang, [(code, stdin)])[0][:3]
    # With a queue, only the workers have Docker; the API must not run code itself.
    if not (docker_backend() and scale_queue.enabled()):
        return execute_batch(lang, [(code, stdin)])[0][:3]
    # An HTTP request is waiting on this: bounded in time and in number.
    wait = max(10, int(os.getenv("HIGHHX_INTERACTIVE_TIMEOUT", "90")))
    if not INTERACTIVE.acquire(blocking=False):
        return "error", "Judge is busy; please retry", None
    try:
        return tuple(scale_queue.execute_batch(lang, [(code, stdin)], timeout=wait)[0][:3])
    except Exception:
        logging.exception("Interactive run failed")
        return "error", "Judge is busy or unavailable; please retry", None
    finally:
        INTERACTIVE.release()
