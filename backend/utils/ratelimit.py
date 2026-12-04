import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request
_hits = defaultdict(deque)   # per-process; fine for a single backend container

def limit(max_calls: int, seconds: int, name: str):
    def dep(request: Request):
        ip = request.headers.get("x-real-ip") or (request.client.host if request.client else "?")
        q, now = _hits[(name, ip)], time.monotonic()
        while q and now - q[0] > seconds: q.popleft()
        if len(q) >= max_calls:
            raise HTTPException(429, "Too many attempts. Please wait a minute and try again.")
        q.append(now)
    return dep
