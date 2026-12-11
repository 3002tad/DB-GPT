"""Presence of browser-owned streams in this process; not a background job queue."""

import uuid
from typing import Dict, Optional, Tuple

active: Dict[str, Tuple[str, Optional[str]]] = {}

def register(conv: str, owner: Optional[str]) -> str:
    token = uuid.uuid4().hex
    active[conv] = (token, owner)
    return token

def release(conv: str, token: str) -> None:
    if active.get(conv, (None,))[0] == token:
        active.pop(conv, None)
