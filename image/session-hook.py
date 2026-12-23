#!/usr/bin/env python3
"""Claude Code SessionStart hook: remember which session a chat currently shows (it changes with /clear and /resume)."""
import json
import os
import re
import sys
import uuid

chat = os.environ.get("CLAUDEBOX_CHAT_ID", "")
folder = os.environ.get("CLAUDEBOX_SESSIONS_DIR", "")
try:
    session = str(uuid.UUID(json.load(sys.stdin)["session_id"]))
    if re.fullmatch(r"[0-9a-f]{8}", chat) and os.path.isdir(folder):
        tmp = os.path.join(folder, chat + ".tmp")
        with open(tmp, "w") as f:
            f.write(session)
        os.replace(tmp, os.path.join(folder, chat))
except (ValueError, KeyError, TypeError, OSError):
    pass  # never disturb the session
