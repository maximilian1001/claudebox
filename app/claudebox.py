#!/usr/bin/env python3
"""claudebox: start, list and reopen parallel Claude Code sessions from a browser.

Every chat is one tmux session, so closing the browser never ends it. Standard library only.
All settings come from CLAUDEBOX_* environment variables, see README.md.
"""
import glob
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import signal
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

log = logging.getLogger("claudebox")

VERSION = "0.4.0"  # a new number on main becomes a release, with the notes from CHANGELOG.md

MODES = ("default", "acceptEdits", "plan", "auto", "bypassPermissions")
MODELS = ("fable", "opus", "sonnet", "haiku")  # aliases of Claude Code, always the latest of its kind
EFFORTS = ("low", "medium", "high", "xhigh", "max")
MODEL_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@\[\]-]{0,99}")
KEYS = {"Escape", "Tab", "BTab", "Up", "Down", "Left", "Right", "Enter", "C-c", "C-d", "PageUp", "PageDown", "BSpace"}
ID_RE = re.compile(r"[0-9a-f]{8}")
PROJECT_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,63}")
SHORT_REPO_RE = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")
URL_REPO_RE = re.compile(r"(https://|ssh://)[^\s]+|[A-Za-z0-9_.-]+@[A-Za-z0-9.-]+:[^\s]+")
OSC8_RE = re.compile(r"\x1b\]8;[^;\x1b\x07]*;(https?://[^\x1b\x07]+)")
ESCAPE_RE = re.compile(r"\x1b\][^\x1b\x07]*(?:\x1b\\|\x07)|\x1b\[[0-9;:?]*[ -/]*[@-~]|\x1b[()][A-Z0-9]|[\x0e\x0f]")
LINK_RE = re.compile(r"https?://[^\s<>\"'`│]+")
AUTO_NAME_RE = re.compile(r".* \d\d\.\d\d\. \d\d:\d\d")
REMINDER_RE = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
BUSY_RE = re.compile(r"^\s*[\u00b7\u2722\u2733\u2736\u273b\u273d*] \S.*\u2026|esc to interrupt", re.M)  # the line Claude Code shows while it works
# what "git clone --progress" prints: step for the page, where it starts on the bar, how much of the bar it takes
CLONE_STEPS = {"Receiving objects": ("receive", 0, 80), "Resolving deltas": ("resolve", 80, 10), "Updating files": ("files", 90, 10), "Filtering content": ("files", 90, 10)}
CLONE_RE = re.compile(r"(%s):\s+(\d+)%%(?:[^,]*, ([\d.]+ (?:[KMGT]iB|bytes))(?: \| ([\d.]+ (?:[KMGT]iB|bytes)/s))?)?" % "|".join(CLONE_STEPS))
CLONE_TMP = ".cloning-"  # hidden, so an unfinished clone is never offered as a project
REMOVE_TMP = ".removing-"  # a removed project, until all its files are gone
NO_ACCESS_RE = re.compile(r"could not read Username|Authentication failed|Permission denied|not found|returned error: 40[134]", re.I)
MAX_BODY = 256 * 1024
HISTORY_BYTES, HISTORY_ITEMS = 8 * 1024 * 1024, 300
COOKIE = "claudebox"
SIGN_OFF = 6  # seconds; containers get 10 by default to stop
TAKEN, RETRY_FOR = "69", 300  # exit code of Remote Control while its predecessor still counts as connected
CTYPES = {".woff2": "font/woff2", ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
          ".svg": "image/svg+xml", ".png": "image/png", ".webmanifest": "application/manifest+json"}


class UserError(Exception):
    def __init__(self, code, status=400, detail=""):
        super().__init__(code)
        self.code, self.status, self.detail = code, status, detail


def flag(value):
    return str(value).strip().lower() in ("1", "true", "yes", "on")


class Config:
    def __init__(self, env=os.environ):
        home = env.get("HOME") or os.path.expanduser("~")
        self.home = home
        self.host = env.get("CLAUDEBOX_APP_HOST", "127.0.0.1")
        self.port = int(env.get("CLAUDEBOX_APP_PORT", "8081"))
        self.title = env.get("CLAUDEBOX_TITLE", "claudebox")
        self.projects = env.get("CLAUDEBOX_PROJECTS_DIR") or os.path.join(home, "projects")
        self.state = env.get("CLAUDEBOX_STATE_DIR") or os.path.join(home, ".claudebox")
        self.static = env.get("CLAUDEBOX_STATIC_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
        self.claude = env.get("CLAUDEBOX_CLAUDE_BIN", "claude")
        self.claude_config = env.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude")
        self.tmux_conf = env.get("CLAUDEBOX_TMUX_CONF", "/etc/claudebox/tmux.conf")
        self.tmux_socket = env.get("CLAUDEBOX_TMUX_SOCKET", "claudebox")
        self.hook = env.get("CLAUDEBOX_SESSION_HOOK", "claudebox-session-hook")
        self.mode = env.get("CLAUDEBOX_DEFAULT_MODE", "auto")
        self.model = env.get("CLAUDEBOX_DEFAULT_MODEL", "opus").strip()
        self.effort = env.get("CLAUDEBOX_DEFAULT_EFFORT", "medium").strip()
        self.remote = flag(env.get("CLAUDEBOX_DEFAULT_REMOTE_CONTROL", "1"))
        self.font = int(env.get("CLAUDEBOX_FONT_SIZE", "13"))
        self.capacity = int(env.get("CLAUDEBOX_REMOTE_CAPACITY", "8"))
        if self.mode not in MODES:
            raise SystemExit("CLAUDEBOX_DEFAULT_MODE must be one of: " + ", ".join(MODES))
        if self.model and not MODEL_RE.fullmatch(self.model):
            raise SystemExit("CLAUDEBOX_DEFAULT_MODEL is not a model name")
        if self.effort and self.effort not in EFFORTS:
            raise SystemExit("CLAUDEBOX_DEFAULT_EFFORT must be empty or one of: " + ", ".join(EFFORTS))
        self.auth = env.get("CLAUDEBOX_AUTH", "password")
        self.secret = ""
        if self.auth in ("password", "proxy"):
            name = "CLAUDEBOX_PASSWORD" if self.auth == "password" else "CLAUDEBOX_PROXY_SECRET"
            path = env.get(name + "_FILE")
            if path:
                with open(path, encoding="utf-8") as f:
                    self.secret = f.read().strip()
            else:
                self.secret = env.get(name, "").strip()
            if len(self.secret) < 12:
                raise SystemExit("%s (or %s_FILE) must be set and at least 12 characters long" % (name, name))
        elif self.auth != "none":
            raise SystemExit("CLAUDEBOX_AUTH must be password, proxy or none")


class Auth:
    """password: signed cookie. proxy: shared secret header set by a reverse proxy that does the real sign-in."""
    TTL = 30 * 86400

    def __init__(self, cfg):
        self.cfg = cfg
        self.lock = threading.Lock()
        path = os.path.join(cfg.state, "cookie.key")
        if not os.path.exists(path):
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(secrets.token_hex(32))
        with open(path) as f:
            self.key = hmac.new(f.read().strip().encode(), cfg.secret.encode(), hashlib.sha256).digest()

    def _sign(self, exp):
        return hmac.new(self.key, str(exp).encode(), hashlib.sha256).hexdigest()

    def cookie(self):
        exp = int(time.time()) + self.TTL
        return "%d.%s" % (exp, self._sign(exp))

    def login(self, password):
        with self.lock:  # one attempt at a time, failures cost a second: slows down guessing
            ok = hmac.compare_digest(password.encode(), self.cfg.secret.encode())
            if not ok:
                time.sleep(1)
            return ok

    def ok(self, headers):
        if self.cfg.auth == "none":
            return True
        if self.cfg.auth == "proxy":
            return hmac.compare_digest(headers.get("X-Proxy-Secret", "").encode(), self.cfg.secret.encode())
        for part in headers.get("Cookie", "").split(";"):
            name, _, value = part.strip().partition("=")
            if name == COOKIE:
                exp, _, sig = value.partition(".")
                if exp.isdigit() and int(exp) > time.time() and hmac.compare_digest(sig.encode(), self._sign(exp).encode()):
                    return True
        return False


class Deck:
    def __init__(self, cfg):
        self.cfg = cfg
        self.lock = threading.RLock()
        self.clones = {}  # running and failed clones by project name
        self.committed = set()  # projects known to have a commit, so state() does not ask Git every time
        self.taken = {}  # Remote Control servers that wait for their predecessor to time out
        self.sessions = os.path.join(cfg.state, "sessions")
        for d in (cfg.projects, cfg.state, self.sessions):
            os.makedirs(d, exist_ok=True)
        os.chmod(cfg.state, 0o700)
        self.file = os.path.join(cfg.state, "chats.json")
        self.chats = {}
        if os.path.exists(self.file):
            with open(self.file, encoding="utf-8") as f:
                self.chats = {c["id"]: c for c in json.load(f)}
        for c in self.chats.values():  # saved by a version that gave every chat a fixed name
            c.setdefault("named", not AUTO_NAME_RE.fullmatch(c["name"]))

    # --- helpers
    def save(self):
        tmp = self.file + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(list(self.chats.values()), f, indent=1, ensure_ascii=False)
        os.replace(tmp, self.file)

    def tmux(self, *args, stdin=None, check=True):
        cmd = ["tmux", "-L", self.cfg.tmux_socket, "-f", self.cfg.tmux_conf, *args]
        r = subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=20)
        if check and r.returncode:
            raise UserError("tmux_failed", 500, r.stderr.strip()[-300:])
        return r.stdout

    def git(self, cwd, *args, timeout=60):
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, timeout=timeout, env=env)

    def project_dir(self, name):
        if not isinstance(name, str) or not PROJECT_RE.fullmatch(name):
            raise UserError("bad_project")
        path = os.path.join(self.cfg.projects, name)
        if not os.path.isdir(path):
            raise UserError("no_project", 404)
        return path

    def has_commit(self, path):
        try:
            key = (path, os.stat(os.path.join(path, ".git")).st_ino)
        except OSError:
            return False
        if key not in self.committed and self.git(path, "rev-parse", "--verify", "-q", "HEAD").returncode == 0:
            self.committed.add(key)
        return key in self.committed

    def chat(self, cid):
        if not ID_RE.fullmatch(cid) or cid not in self.chats:
            raise UserError("no_chat", 404)
        return self.chats[cid]

    def panes(self):
        out = self.tmux("list-panes", "-a", "-F", "#{session_name}\t#{pane_dead}\t#{window_activity}\t#{pane_title}", check=False)
        res = {}
        for line in out.splitlines():
            name, dead, activity, title = (line.split("\t", 3) + ["", "", ""])[:4]
            # tmux sometimes misses the exit status and keeps a cleanly ended session as dead, so use our own record
            if dead == "1" and self.exit_code(name[2:]) == "0":
                self.tmux("kill-session", "-t", "=" + name, check=False)
                continue
            res[name] = {"dead": dead == "1", "activity": int(activity or 0), "title": title}
        return res

    def exit_code(self, cid):
        try:
            with open(os.path.join(self.sessions, cid + ".exit")) as f:
                return f.read().strip()
        except OSError:
            return ""

    def forget_exit(self, cid):
        try:
            os.remove(os.path.join(self.sessions, cid + ".exit"))
        except OSError:
            pass

    def is_live(self, cid):
        pane = self.panes().get("c-" + cid)
        return bool(pane and not pane["dead"])

    # --- state
    def state(self):
        panes = self.panes()
        with self.lock:
            self.note_titles(panes)
            chats = []
            for c in self.chats.values():
                p = panes.get("c-" + c["id"])
                status = "stopped" if not p else "failed" if p["dead"] else "running"
                if status == "failed" and self.reconnecting(c):
                    status = "starting"
                if status == "running" and c["kind"] == "server":  # asks once before Remote Control starts
                    screen = self.tmux("capture-pane", "-p", "-J", "-t", "=c-%s:" % c["id"], check=False)
                    if screen.rstrip().endswith("(y/n)"):
                        status = "waiting"
                chats.append({**{k: c[k] for k in ("id", "kind", "project", "mode", "remote", "branch", "created")},
                              "name": c["name"] if c["named"] else c.get("title", ""), "status": status,
                              "busy": status == "running" and c["kind"] == "chat" and self.is_busy(c["id"]), "activity": p["activity"] if p else c.get("stopped", 0)})
        chats.sort(key=lambda c: (c["status"] == "stopped", -c["created"]))
        projects = []
        with self.lock:  # both at once, so a clone that just finished is never missing from both lists
            names = sorted(os.listdir(self.cfg.projects), key=str.lower)
            clones = [{k: j[k] for k in ("name", "step", "percent", "size", "speed", "error", "detail")} for j in self.clones.values()]
        for name in names:
            path = os.path.join(self.cfg.projects, name)
            if PROJECT_RE.fullmatch(name) and os.path.isdir(path):
                projects.append({"name": name, "git": self.has_commit(path)})  # working copies need a commit
        return {"title": self.cfg.title, "version": VERSION, "chats": chats, "projects": projects, "clones": clones, "modes": MODES,
                "models": list(dict.fromkeys(MODELS + ((self.cfg.model,) if self.cfg.model else ()))), "efforts": EFFORTS,
                "defaults": {"mode": self.cfg.mode, "model": self.cfg.model, "effort": self.cfg.effort, "remote": self.cfg.remote},
                "font": self.cfg.font, "claude": shutil.which(self.cfg.claude) is not None, "logout": self.cfg.auth == "password"}

    def is_busy(self, cid):
        screen = self.tmux("capture-pane", "-p", "-t", "=c-%s:" % cid, check=False)
        return bool(BUSY_RE.search("\n".join(screen.rstrip().splitlines()[-20:])))

    def note_titles(self, panes):
        """Claude Code names a conversation after its first message. Keep that name for the time the chat is paused."""
        dirty = False
        for c in self.chats.values():
            pane = panes.get("c-" + c["id"])
            title = clean_title(pane["title"]) if pane and c["kind"] == "chat" else ""
            if title and title != c.get("title"):
                c["title"], dirty = title, True
        if dirty:
            self.save()

    # --- chats
    def session(self, c):
        """Session id and transcript file. /clear and /resume switch the id inside a chat; the hook records the current one."""
        sid = c["session"]
        try:
            with open(os.path.join(self.sessions, c["id"])) as f:
                sid = str(uuid.UUID(f.read().strip()))
        except (OSError, ValueError):
            pass
        known = glob.glob(os.path.join(glob.escape(self.cfg.claude_config), "projects", "*", sid + ".jsonl"))
        return sid, known[0] if known else ""

    def last_used(self, path):
        """Model and effort of the last answer, so that a change made inside the chat survives a restart."""
        model = effort = ""
        with open(path, "rb") as f:
            f.seek(max(0, f.seek(0, os.SEEK_END) - HISTORY_BYTES))
            for line in f:
                try:
                    d = json.loads(line)
                    name = d["message"]["model"]
                except (ValueError, KeyError, TypeError):
                    continue
                if isinstance(name, str) and MODEL_RE.fullmatch(name) and not d.get("isSidechain"):
                    model, effort = name, d.get("effort") if d.get("effort") in EFFORTS else ""
        return model, effort

    def history(self, cid):
        """The conversation from the transcript, for reading while the chat is paused."""
        c = self.chat(cid)
        path = self.session(c)[1] if c["kind"] == "chat" else ""
        if not path:
            return {"items": [], "more": False}
        with open(path, "rb") as f:
            size = f.seek(0, os.SEEK_END)
            f.seek(max(0, size - HISTORY_BYTES))
            lines = f.read().split(b"\n")
        if size > HISTORY_BYTES:
            lines = lines[1:]
        items = [item for line in lines for item in transcript_items(line)]
        return {"items": items[-HISTORY_ITEMS:], "more": size > HISTORY_BYTES or len(items) > HISTORY_ITEMS}

    def command(self, c):
        if c["kind"] == "shell":
            return ["bash", "-l"]
        if c["kind"] == "server":
            spawn = "worktree" if self.has_commit(c["cwd"]) else "same-dir"
            return [self.cfg.claude, "remote-control", "--name", c["name"], "--spawn", spawn, "--capacity", str(self.cfg.capacity),
                    "--permission-mode", c["mode"], "--no-create-session-in-dir"]
        sid, known = self.session(c)
        hook = {"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": self.cfg.hook}]}]}}
        cmd = [self.cfg.claude, "--resume" if known else "--session-id", sid, "--permission-mode", c["mode"],
               "--settings", json.dumps(hook)]
        # always explicit: a /model in any chat becomes the default of Claude Code for all new ones
        model, effort = c.get("model", ""), c.get("effort", "")
        if known:
            used, used_effort = self.last_used(known)
            if used and not (model and model.split("[")[0] in used):  # still the chosen one: keep the alias
                model = used
            effort = used_effort or effort
        cmd += (["--model", model] if model else []) + (["--effort", effort] if effort else [])
        if c["remote"]:
            # a name given here is final, without one Claude Code finds a title itself
            cmd += ["--remote-control"] + ([c["name"]] if c["named"] else [])
        return cmd

    def end_servers(self, chats):
        """Ctrl+C lets Remote Control sign off. Without that the folder counts as taken for some minutes."""
        left = [c["id"] for c in chats if c["kind"] == "server" and self.is_live(c["id"])]
        for cid in left:
            self.tmux("send-keys", "-t", "=c-%s:" % cid, "C-c", check=False)
        end = time.monotonic() + SIGN_OFF
        while left and time.monotonic() < end:
            time.sleep(0.2)
            left = [cid for cid in left if self.is_live(cid)]

    def reconnecting(self, c):
        return (c["kind"] == "server" and c.get("wanted") and self.exit_code(c["id"]) == TAKEN
                and time.monotonic() - self.taken.get(c["id"], time.monotonic()) < RETRY_FOR)

    def launch(self, c):
        self.end_servers([c])
        self.tmux("kill-session", "-t", "=c-" + c["id"], check=False)
        if not os.path.isdir(c["cwd"]):
            raise UserError("dir_missing", 409, c["cwd"])
        self.forget_exit(c["id"])
        # tmux runs a multi-argument command directly; the constant sh wrapper only records the exit code
        wrapper = ["sh", "-c", '"$@"; code=$?; echo $code > "$0"; exit $code', os.path.join(self.sessions, c["id"] + ".exit")]
        env = ["-e", "ANTHROPIC_MODEL=" + self.cfg.model] if c["kind"] == "server" and self.cfg.model else []  # it has no option for the model
        self.tmux("new-session", "-d", "-s", "c-" + c["id"], "-x", "100", "-y", "32", "-c", c["cwd"],
                  "-e", "CLAUDEBOX_CHAT_ID=" + c["id"], "-e", "CLAUDEBOX_SESSIONS_DIR=" + self.sessions, *env, "--", *wrapper, *self.command(c))
        c["wanted"] = True

    def create(self, body):
        kind = body.get("kind", "chat")
        if kind not in ("chat", "shell", "server"):
            raise UserError("bad_request")
        mode = body.get("mode") or self.cfg.mode
        if mode not in MODES:
            raise UserError("bad_mode")
        model, effort = body.get("model", self.cfg.model), body.get("effort", self.cfg.effort)
        if not isinstance(model, str) or (model and not MODEL_RE.fullmatch(model)) or (effort and effort not in EFFORTS):
            raise UserError("bad_model")
        project = body.get("project") or ""
        cwd = self.project_dir(project) if project else self.cfg.projects
        if kind == "server" and not project:
            raise UserError("bad_project")
        with self.lock:
            if kind == "server":
                for c in self.chats.values():
                    if c["kind"] == "server" and c["project"] == project:
                        if not self.is_live(c["id"]):
                            self.launch(c)
                            self.save()
                        return {"id": c["id"]}
            cid = secrets.token_hex(4)
            given = clean_name(body.get("name"))
            name = given or (project or "shell") + ("" if kind == "server" else " " + time.strftime("%d.%m. %H:%M"))
            branch = ""
            if kind == "chat" and body.get("worktree"):
                cwd, branch = self.add_worktree(cwd, name, cid)
            c = {"id": cid, "kind": kind, "name": name, "named": bool(given) or kind != "chat", "project": project, "cwd": cwd, "branch": branch, "mode": mode, "model": model, "effort": effort,
                 "remote": kind == "server" or (kind == "chat" and bool(body.get("remote"))),
                 "session": str(uuid.uuid4()), "created": int(time.time()), "wanted": True}
            self.launch(c)
            self.chats[cid] = c
            self.save()
            return {"id": cid}

    def add_worktree(self, repo, name, cid):
        if not os.path.exists(os.path.join(repo, ".git")):
            raise UserError("not_git")
        if self.git(repo, "rev-parse", "--verify", "-q", "HEAD").returncode == 1:
            raise UserError("no_commit", 409)
        slug = (re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:32] or "chat").strip("-") + "-" + cid[:4]
        path, branch = os.path.join(repo, ".claude", "worktrees", slug), "claudebox/" + slug
        r = self.git(repo, "worktree", "add", "-b", branch, path)
        if r.returncode:
            raise UserError("worktree_failed", 409, r.stderr.strip()[-300:])
        exclude = self.git(repo, "rev-parse", "--path-format=absolute", "--git-path", "info/exclude").stdout.strip()
        line = "/.claude/worktrees/"
        try:
            old = ""
            if os.path.exists(exclude):
                with open(exclude, encoding="utf-8") as f:
                    old = f.read()
            if line not in old.splitlines():
                os.makedirs(os.path.dirname(exclude), exist_ok=True)
                with open(exclude, "a", encoding="utf-8") as f:
                    f.write(("" if not old or old.endswith("\n") else "\n") + line + "\n")
        except OSError as e:
            log.warning("info/exclude: %s", e)
        return path, branch

    def stop(self, cid):
        with self.lock:
            c = self.chat(cid)
            self.end_servers([c])
            self.tmux("kill-session", "-t", "=c-" + cid, check=False)
            c["wanted"], c["stopped"] = False, int(time.time())
            self.taken.pop(cid, None)
            self.save()
            return {}

    def restart(self, cid):
        with self.lock:
            self.taken.pop(cid, None)
            self.launch(self.chat(cid))
            self.save()
            return {}

    def remote(self, cid, on):
        with self.lock:
            c = self.chat(cid)
            if c["kind"] != "chat":
                raise UserError("bad_request")
            c["remote"] = on
            if self.is_live(cid):
                if on:  # keeps the running conversation untouched
                    self.type_text(cid, ("/remote-control " + (c["name"] if c["named"] else "")).strip(), True)
                else:
                    self.launch(c)
            self.save()
            return {}

    def rename(self, cid, name):
        with self.lock:
            name = clean_name(name)
            if not name:
                raise UserError("bad_name")
            self.chat(cid).update(name=name, named=True)
            self.save()
            return {}

    def delete(self, cid):
        """Forget a chat. Its worktree goes only if clean; branch and transcript always stay."""
        with self.lock:
            c = self.chat(cid)
            self.tmux("kill-session", "-t", "=c-" + cid, check=False)
            kept = ""
            if c["branch"] and os.path.isdir(c["cwd"]):
                repo = os.path.join(self.cfg.projects, c["project"])
                if self.git(repo, "worktree", "remove", c["cwd"]).returncode:
                    kept = c["cwd"]
            self.forget(cid)
            self.save()
            return {"kept": kept}

    def forget(self, cid):
        del self.chats[cid]
        self.taken.pop(cid, None)
        self.forget_exit(cid)
        try:
            os.remove(os.path.join(self.sessions, cid))
        except OSError:
            pass

    def key(self, cid, key):
        self.chat(cid)
        if key not in KEYS:
            raise UserError("bad_key")
        self.tmux("send-keys", "-t", self.input_target(cid), key)
        return {}

    def input_target(self, cid):
        """Leave the scrollback first: while it is open, tmux takes key presses for itself."""
        target = "=c-%s:" % cid
        if self.tmux("display-message", "-p", "-t", target, "#{pane_in_mode}").strip() not in ("", "0"):
            self.tmux("send-keys", "-X", "-t", target, "cancel", check=False)
        return target

    def type_text(self, cid, text, enter):
        self.chat(cid)
        if not isinstance(text, str) or len(text) > 100000:
            raise UserError("bad_request")
        # drop control characters: they would act as key presses
        text = "".join(ch for ch in text.replace("\r\n", "\n") if ch in "\n\t" or (ord(ch) >= 32 and ord(ch) != 127 and not 128 <= ord(ch) < 160))
        target = self.input_target(cid)
        if text:
            buf = "t-" + secrets.token_hex(4)
            self.tmux("load-buffer", "-b", buf, "-", stdin=text)
            self.tmux("paste-buffer", "-p", "-d", "-b", buf, "-t", target)
        if enter:
            time.sleep(0.3)  # otherwise the Enter is taken as part of the paste
            self.tmux("send-keys", "-t", target, "Enter")
        return {}

    def text(self, cid):
        """Terminal history as plain text plus all links in it, newest first."""
        self.chat(cid)
        target = "=c-%s:" % cid
        if "c-" + cid not in self.panes():
            return {"text": "", "links": []}
        width = int(self.tmux("display-message", "-p", "-t", target, "#{pane_width}").strip() or 0)
        raw = self.tmux("capture-pane", "-p", "-e", "-J", "-S", "-2000", "-t", target)
        plain = "\n".join(line.rstrip() for line in ESCAPE_RE.sub("", raw).splitlines()).strip("\n")
        return {"text": plain, "links": find_links(raw, plain, width)}

    def add_project(self, body):
        repo, name = str(body.get("repo") or "").strip(), str(body.get("name") or "").strip()
        if repo:
            if SHORT_REPO_RE.fullmatch(repo):
                repo = "https://github.com/%s.git" % repo
            if repo.startswith("-") or not URL_REPO_RE.fullmatch(repo):
                raise UserError("bad_repo")
            name = name or re.sub(r"\.git$", "", re.split(r"[/:]", repo.rstrip("/"))[-1])
        if not PROJECT_RE.fullmatch(name):
            raise UserError("bad_project")
        path = os.path.join(self.cfg.projects, name)
        if repo and not body.get("again") and not os.path.exists(path):
            twin = self.project_of(repo)
            if twin:
                raise UserError("repo_exists", 409, twin)
        with self.lock:
            if os.path.exists(path) or not self.clones.get(name, {"error": "x"})["error"]:
                raise UserError("project_exists", 409)
            self.clones.pop(name, None)  # a failed attempt
            if repo:
                self.start_clone(name, repo)
                return {"name": name, "cloning": True}
            r = self.git(self.cfg.projects, "init", "-b", "main", path)
        if r.returncode:
            raise UserError("git_failed", 409, r.stderr.strip()[-300:])
        return {"name": name, "cloning": False}

    def project_of(self, repo):
        """The project that already holds this repository, or is just being cloned from it."""
        with self.lock:
            known = [(j["name"], j["repo"]) for j in self.clones.values() if not j["error"]]
        for name in sorted(os.listdir(self.cfg.projects), key=str.lower):
            path = os.path.join(self.cfg.projects, name)
            if PROJECT_RE.fullmatch(name) and os.path.exists(os.path.join(path, ".git")):
                known.append((name, self.git(path, "config", "--get", "remote.origin.url").stdout.strip()))
        return next((name for name, url in known if url and repo_key(url) == repo_key(repo)), "")

    # --- removing a project
    def loss(self, path):
        """What would be gone for good with this folder: work that is in no commit, or in no remote."""
        res = {"changes": 0, "commits": 0, "stashes": 0, "ignored": [], "unknown": False}
        if os.path.islink(path):  # only the link goes
            return res
        if not os.path.exists(os.path.join(path, ".git")):
            res["unknown"] = bool(os.listdir(path))
            return res

        def git(cwd, *args):
            r = self.git(cwd, *args)
            if r.returncode:
                raise OSError(r.stderr.strip()[-300:])
            return r.stdout
        try:
            heads = []
            for block in git(path, "worktree", "list", "--porcelain").split("\n\n"):
                info = dict(line.partition(" ")[::2] for line in block.splitlines())
                tree = info.get("worktree", "")
                if not tree or "bare" in info or not os.path.isdir(tree):
                    continue
                if info.get("HEAD", "").strip("0"):
                    heads.append(info["HEAD"])
                for line in git(tree, "status", "--porcelain", "--ignored").splitlines():
                    if not line.startswith("!!"):
                        res["changes"] += 1
                    elif not line[3:].startswith(".claude/"):
                        res["ignored"].append(line[3:])
            if heads:
                res["commits"] = int(git(path, "rev-list", "--count", "--branches", "--tags", *heads, "--not", "--remotes"))
            res["stashes"] = len(git(path, "stash", "list").splitlines())
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            log.warning("loss %s: %s", path, e)
            res["unknown"] = True  # cannot tell, so do not call it safe
        res["ignored"] = sorted(set(res["ignored"]))[:50]
        return res

    def check_project(self, name):
        path = self.project_dir(name)
        with self.lock:
            chats = [c for c in self.chats.values() if c["project"] == name]
            live = [c for c in chats if self.is_live(c["id"])]
            return {"loss": self.loss(path), "chats": sum(c["kind"] != "server" for c in chats), "live": len(live), "server": any(c["kind"] == "server" for c in live),
                    "busy": any(c["kind"] == "chat" and self.is_busy(c["id"]) for c in live)}

    def remove_project(self, name, seen):
        """Delete the folder with its working copies and forget its chats. Transcripts stay. "seen" is the loss the user agreed to."""
        path = self.project_dir(name)
        with self.lock:
            if self.loss(path) != seen:
                raise UserError("project_changed", 409)
            chats = [c for c in self.chats.values() if c["project"] == name]
            self.end_sessions(chats)
            gone = os.path.join(self.cfg.projects, "%s%s-%s" % (REMOVE_TMP, name, secrets.token_hex(4)))
            os.rename(path, gone)  # out of the list at once, deleting many files takes a while
            self.committed = {key for key in self.committed if key[0] != path}
            for c in chats:
                self.forget(c["id"])
            self.save()
        log.info("removed project %s", name)
        threading.Thread(target=self.wipe, args=(gone,), daemon=True).start()
        return {}

    def end_sessions(self, chats):
        """End them and wait for their processes, which may still write a last line."""
        self.end_servers(chats)
        names, pids = {"c-" + c["id"] for c in chats}, []
        for line in self.tmux("list-panes", "-a", "-F", "#{session_name} #{pane_pid}", check=False).splitlines():
            name, pid = line.split()
            if name in names:
                pids.append(pid)
                try:
                    with open("/proc/%s/task/%s/children" % (pid, pid)) as f:
                        pids += f.read().split()
                except OSError:
                    pass
        for name in names:
            self.tmux("kill-session", "-t", "=" + name, check=False)
        end = time.monotonic() + SIGN_OFF
        while any(os.path.exists("/proc/" + pid) for pid in pids) and time.monotonic() < end:
            time.sleep(0.1)

    def rename_project(self, name, new):
        """Rename the folder. Claude Code files transcripts by path and Git links working copies by path, so both move along."""
        path, new = self.project_dir(name), str(new or "").strip()
        if not PROJECT_RE.fullmatch(new):
            raise UserError("bad_project")
        target = os.path.join(self.cfg.projects, new)
        with self.lock:
            if os.path.exists(target) or not self.clones.get(new, {"error": "x"})["error"]:
                raise UserError("project_exists", 409)
            chats = [c for c in self.chats.values() if c["project"] == name]
            live = [c for c in chats if self.is_live(c["id"])]

            def moved(p):
                return target + p[len(path):] if p == path or p.startswith(path + os.sep) else p
            trees = [line[9:] for line in self.git(path, "worktree", "list", "--porcelain").stdout.splitlines() if line.startswith("worktree ")]
            self.end_sessions(chats)
            try:
                os.rename(path, target)
            except OSError as e:
                raise UserError("rename_failed", 409, str(e))
            else:
                if len(trees) > 1:
                    r = self.git(target, "worktree", "repair", *[p for p in map(moved, trees[1:]) if os.path.isdir(p)])
                    if r.returncode:
                        log.warning("worktree repair %s: %s", new, r.stderr.strip()[-300:])
                for old in {path, *trees, *(c["cwd"] for c in chats)}:
                    if moved(old) != old:
                        self.move_transcripts(old, moved(old))
                self.committed = {key for key in self.committed if key[0] != path}
                for c in chats:
                    c.update(project=new, cwd=moved(c["cwd"]))
                    if c["kind"] == "server":
                        c["name"] = new
                self.save()
            finally:
                for c in live:
                    try:
                        self.launch(c)
                    except (UserError, OSError, subprocess.SubprocessError) as e:
                        log.warning("could not reopen %s: %s", c["id"], getattr(e, "detail", "") or e)
        return {"name": new}

    def move_transcripts(self, old, new):
        base = os.path.join(self.cfg.claude_config, "projects")
        source, target = (os.path.join(base, re.sub(r"[^A-Za-z0-9]", "-", p)) for p in (old, new))
        try:
            if not os.path.isdir(source) or source == target:
                return
            if not os.path.exists(target):
                return os.rename(source, target)
            for entry in os.listdir(source):  # an earlier project had this name: put them together, overwrite nothing
                if not os.path.exists(os.path.join(target, entry)):
                    os.rename(os.path.join(source, entry), os.path.join(target, entry))
        except OSError as e:
            log.warning("transcripts of %s: %s", old, e)

    def wipe(self, path):
        try:
            if os.path.islink(path):
                os.unlink(path)
            else:
                shutil.rmtree(path)
        except OSError as e:
            log.warning("could not delete %s, next try at the next start: %s", path, e)

    def restore_removals(self):
        for entry in os.listdir(self.cfg.projects):
            m = re.fullmatch(re.escape(REMOVE_TMP) + "(.+)-[0-9a-f]{8}", entry)
            if m and PROJECT_RE.fullmatch(m.group(1)):
                threading.Thread(target=self.wipe, args=(os.path.join(self.cfg.projects, entry),), daemon=True).start()

    # --- clones: in the background, into a hidden folder that gets its real name when it is complete
    def start_clone(self, name, repo):
        job = {"name": name, "repo": repo, "step": "connect", "percent": 0, "size": "", "speed": "", "error": "", "detail": "", "proc": None, "cancelled": False}
        self.clones[name] = job
        threading.Thread(target=self.run_clone, args=(job,), daemon=True).start()

    def run_clone(self, job):
        tmp = os.path.join(self.cfg.projects, "%s%s-%s" % (CLONE_TMP, job["name"], secrets.token_hex(4)))
        error, detail = "", ""
        try:
            # no terminal, so nothing can ask for a password; a stalled HTTP transfer ends after two minutes
            env = dict(os.environ, GIT_TERMINAL_PROMPT="0", LC_ALL="C.UTF-8", LANGUAGE="", GIT_HTTP_LOW_SPEED_LIMIT="1", GIT_HTTP_LOW_SPEED_TIME="120")
            proc = subprocess.Popen(["git", "clone", "--progress", "--", job["repo"], tmp], cwd=self.cfg.projects, env=env, start_new_session=True,
                                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, errors="replace")
            with self.lock:
                job["proc"] = proc
                if job["cancelled"]:
                    self.end_clone(job)
            messages = []
            with proc.stderr:
                for line in proc.stderr:  # text mode also splits at the carriage returns between two progress updates
                    if not self.note_progress(job, line) and line.strip():
                        messages = messages[-9:] + [re.sub(r"//[^/@\s]+@", "//", line.strip())]  # no credentials from the address
            if proc.wait():
                error = "no_access" if NO_ACCESS_RE.search("\n".join(messages)) else "git_failed"
                detail = next((m for m in reversed(messages) if m.startswith(("fatal:", "error:"))), messages[-1] if messages else "")[-300:]
        except Exception as e:
            log.exception("clone %s", job["name"])
            error, detail = "git_failed", str(e)
        with self.lock:
            if not error and not job["cancelled"]:
                path = os.path.join(self.cfg.projects, job["name"])
                try:
                    if os.path.exists(path):
                        error = "project_exists"
                    else:
                        os.rename(tmp, path)
                except OSError as e:
                    error, detail = "git_failed", str(e)
            if job["cancelled"] or not error:
                if self.clones.get(job["name"]) is job:
                    del self.clones[job["name"]]
            else:
                job["error"], job["detail"] = error, detail
                log.warning("clone %s: %s", job["name"], detail or error)
        shutil.rmtree(tmp, ignore_errors=True)

    def note_progress(self, job, line):
        m = CLONE_RE.search(line)
        if m:
            step, start, share = CLONE_STEPS[m.group(1)]
            with self.lock:
                job.update(step=step, percent=max(job["percent"], start + int(m.group(2)) * share // 100), size=m.group(3) or "", speed=m.group(4) or "")
        return m or re.match(r"(remote: )?[A-Z][a-z]+ objects:|Cloning into|remote: Total ", line)

    def end_clone(self, job):
        if job["proc"] and job["proc"].poll() is None:
            try:
                os.killpg(job["proc"].pid, signal.SIGTERM)
            except ProcessLookupError:
                pass

    def clone_action(self, name, action):
        with self.lock:
            job = self.clones.get(name)
            if not job:
                raise UserError("no_project", 404)
            if action == "retry" and job["error"]:
                self.start_clone(name, job["repo"])
            elif action == "cancel":  # also dismisses a failed one
                job["cancelled"] = True
                del self.clones[name]
                self.end_clone(job)
        return {}

    def restore_clones(self):
        """Clones that a container restart cut off start again from the beginning."""
        for entry in sorted(os.listdir(self.cfg.projects)):
            m = re.fullmatch(re.escape(CLONE_TMP) + "(.+)-[0-9a-f]{8}", entry)
            if m and PROJECT_RE.fullmatch(m.group(1)):
                old, name = os.path.join(self.cfg.projects, entry), m.group(1)
                repo = self.git(old, "config", "--file", os.path.join(old, ".git", "config"), "remote.origin.url").stdout.strip()
                threading.Thread(target=shutil.rmtree, args=(old, True), daemon=True).start()
                with self.lock:
                    if repo and name not in self.clones and not os.path.exists(os.path.join(self.cfg.projects, name)):
                        self.start_clone(name, repo)

    def restore(self):
        """After a container restart: reopen everything that was running."""
        self.restore_removals()
        self.restore_clones()
        panes = self.panes()
        for c in list(self.chats.values()):
            if c.get("wanted") and "c-" + c["id"] not in panes:
                try:
                    self.launch(c)
                    log.info("restored %s", c["id"])
                except (UserError, OSError, subprocess.SubprocessError) as e:
                    log.warning("could not restore %s: %s", c["id"], getattr(e, "detail", "") or e)

    def reconnect(self, panes):
        for c in self.chats.values():
            pane = panes.get("c-" + c["id"])
            if pane and pane["dead"] and self.reconnecting(c):
                self.taken.setdefault(c["id"], time.monotonic())
                self.launch(c)
            elif pane and not pane["dead"] and time.monotonic() - self.taken.get(c["id"], time.monotonic()) > RETRY_FOR:
                self.taken.pop(c["id"])

    def watch(self):
        """A session that ended by itself (user typed /exit) must not come back after a restart."""
        while True:
            time.sleep(10)
            try:
                with self.lock:
                    panes, dirty = self.panes(), False
                    for c in self.chats.values():
                        if c.get("wanted") and "c-" + c["id"] not in panes:
                            c["wanted"], c["stopped"], dirty = False, int(time.time()), True
                    self.reconnect(panes)
                    self.note_titles(panes)
                    if dirty:
                        self.save()
            except Exception:
                log.exception("watch")


def repo_key(url):
    """The same for all ways to write the address of one repository."""
    url = re.sub(r"^[a-z+]+://", "", url.strip(), flags=re.I)
    url = re.sub(r"^[^/@]*@", "", url)
    return re.sub(r"(\.git)?/*$", "", re.sub(r"^([^/:]+):(\d+/)?/*", r"\1/", url)).lower()


def clean_title(title):
    """Claude Code puts a symbol in front of its terminal title. Without one the title is not from Claude Code."""
    m = re.fullmatch(r"[^\w\s]\ufe0f?\s+(.+)", title)
    text = clean_name(m.group(1)) if m else ""
    return "" if text.lower() == "claude code" else text


def transcript_items(line):
    try:
        d = json.loads(line)
        role, content = d["type"], d["message"]["content"]
    except (ValueError, KeyError, TypeError):
        return
    if role not in ("user", "assistant") or any(d.get(k) for k in ("isSidechain", "isMeta", "isCompactSummary")):
        return
    for block in [{"type": "text", "text": content}] if isinstance(content, str) else content if isinstance(content, list) else ():
        kind = block.get("type") if isinstance(block, dict) else ""
        if kind == "text":
            text = REMINDER_RE.sub("", str(block.get("text") or "")).strip()
            if text and not text.startswith(("<command-", "<local-command-", "<task-notification")):
                yield {"role": role, "text": text}
        elif kind == "tool_use" and role == "assistant":
            given = block.get("input") if isinstance(block.get("input"), dict) else {}
            about = next((given[k] for k in ("description", "file_path", "command", "pattern", "query", "url") if isinstance(given.get(k), str)), "")
            yield {"role": "tool", "text": (str(block.get("name") or "") + "  " + " ".join(about.split())[:160]).strip()}


def find_links(raw, plain, width):
    """Programs break long links themselves. The hidden terminal link (OSC 8) has the full address; without one,
    a line that fills the whole width is taken to continue on the next line."""
    hidden = OSC8_RE.findall(raw)
    found, lines = [], plain.split("\n")
    for i, line in enumerate(lines):
        for m in LINK_RE.finditer(line):
            link, n = m.group(), i
            while width and m.end() == len(line) and len(lines[n]) == width and n + 1 < len(lines) and re.fullmatch(r"\S+", lines[n + 1]):
                n += 1
                link += lines[n]
            link = link.rstrip(".,;:!?")
            if link.endswith(")") and "(" not in link:
                link = link[:-1]
            if not any(h.startswith(link) for h in hidden):
                found.append(link)
    return list(dict.fromkeys(reversed(found + hidden)))[:20]


def clean_name(value):
    text = "".join(ch for ch in str(value or "") if ch.isprintable()).strip()
    return text.lstrip("-").strip()[:60]


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version = "claudebox", ""
    protocol_version = "HTTP/1.1"
    timeout = 60
    cfg = auth = deck = None

    def log_message(self, fmt, *args):
        log.debug(fmt, *args)

    def send(self, status, body=b"", ctype="application/json", headers=()):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' data:; frame-ancestors 'self'; base-uri 'none'; form-action 'self'")
        for k, v in dict({"Cache-Control": "no-cache"}, **dict(headers)).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.urlsplit(self.path).path
        if path == "/healthz":
            return self.send(200, b"ok", "text/plain")
        if path == "/auth/check":
            return self.send(204 if self.auth.ok(self.headers) else 401)
        if self.cfg.auth == "proxy" and not self.auth.ok(self.headers):
            return self.send(403, {"error": "forbidden"})
        if path == "/api/state":
            if not self.auth.ok(self.headers):
                return self.send(401, {"error": "login"})
            return self.send(200, self.deck.state())
        m = re.fullmatch(r"/api/chats/([0-9a-f]{8})/(text|history)", path)
        if m:
            if not self.auth.ok(self.headers):
                return self.send(401, {"error": "login"})
            try:
                return self.send(200, getattr(self.deck, m.group(2))(m.group(1)))
            except UserError as e:
                return self.send(e.status, {"error": e.code, "detail": e.detail})
        # static files hold no private data, so the login page can use them
        name = "index.html" if path == "/" else path.lstrip("/")
        ext = os.path.splitext(name)[1]
        full = os.path.join(self.cfg.static, name)
        if "/" in name or "\\" in name or ext not in CTYPES or not os.path.isfile(full):
            return self.send(404, {"error": "not_found"})
        with open(full, "rb") as f:
            # fonts are large and carry their version in the file name
            self.send(200, f.read(), CTYPES[ext], {"Cache-Control": "public, max-age=31536000, immutable"} if ext == ".woff2" else ())

    do_HEAD = do_GET

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY:
            self.close_connection = True
            return self.send(413, {"error": "bad_request"})
        raw = self.rfile.read(length)
        path = urllib.parse.urlsplit(self.path).path
        # cross-site requests: the custom header needs a CORS preflight that is never granted, Origin is checked on top
        origin = self.headers.get("Origin")
        if self.headers.get("X-Claudebox") != "1" or (origin and urllib.parse.urlsplit(origin).netloc != self.headers.get("Host")):
            return self.send(403, {"error": "forbidden"})
        try:
            body = json.loads(raw or b"{}")
            if not isinstance(body, dict):
                raise ValueError
        except ValueError:
            return self.send(400, {"error": "bad_request"})
        if path == "/api/login" and self.cfg.auth == "password":
            if not self.auth.login(str(body.get("password") or "")):
                return self.send(401, {"error": "bad_password"})
            secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
            return self.send(200, {}, headers={"Set-Cookie": "%s=%s; Path=/; Max-Age=%d; HttpOnly; SameSite=Strict%s" % (
                COOKIE, self.auth.cookie(), Auth.TTL, secure)})
        if not self.auth.ok(self.headers):
            return self.send(403 if self.cfg.auth == "proxy" else 401, {"error": "login"})
        if path == "/api/logout":
            return self.send(200, {}, headers={"Set-Cookie": COOKIE + "=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict"})
        try:
            self.send(200, self.route(path, body))
        except UserError as e:
            self.send(e.status, {"error": e.code, "detail": e.detail})
        except subprocess.TimeoutExpired:
            self.send(504, {"error": "timeout"})
        except Exception:
            log.exception("POST %s", path)
            self.send(500, {"error": "internal"})

    def route(self, path, body):
        d = self.deck
        if path == "/api/chats":
            return d.create(body)
        if path == "/api/projects":
            return d.add_project(body)
        m = re.fullmatch(r"/api/projects/([^/]+)/(check|remove|rename)", path)
        if m:
            name, action = m.groups()
            if action == "rename":
                return d.rename_project(name, body.get("name"))
            return d.check_project(name) if action == "check" else d.remove_project(name, body.get("seen"))
        m = re.fullmatch(r"/api/clones/([^/]+)/(retry|cancel)", path)
        if m:
            return d.clone_action(*m.groups())
        m = re.fullmatch(r"/api/chats/([0-9a-f]{8})/([a-z]+)", path)
        if m:
            cid, action = m.groups()
            if action == "stop":
                return d.stop(cid)
            if action == "restart":
                return d.restart(cid)
            if action == "delete":
                return d.delete(cid)
            if action == "remote":
                return d.remote(cid, bool(body.get("on")))
            if action == "rename":
                return d.rename(cid, body.get("name"))
            if action == "key":
                return d.key(cid, body.get("key"))
            if action == "text":
                return d.type_text(cid, body.get("text"), bool(body.get("enter")))
        raise UserError("not_found", 404)


def make_server(cfg):
    deck = Deck(cfg)
    handler = type("BoundHandler", (Handler,), {"cfg": cfg, "deck": deck, "auth": Auth(cfg)})
    server = ThreadingHTTPServer((cfg.host, cfg.port), handler)
    server.daemon_threads = True
    return server, deck


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    server, deck = make_server(Config())
    for name in ("CLAUDEBOX_PASSWORD", "CLAUDEBOX_PROXY_SECRET"):  # sessions inherit this environment
        os.environ.pop(name, None)
    deck.restore()

    def shutdown(*_):
        deck.lock.acquire(timeout=2)  # and keep it: the sessions stay marked as wanted for the next start
        deck.end_servers(deck.chats.values())
        os._exit(0)
    signal.signal(signal.SIGTERM, shutdown)
    threading.Thread(target=deck.watch, daemon=True).start()
    log.info("listening on %s:%d, auth=%s", deck.cfg.host, deck.cfg.port, deck.cfg.auth)
    server.serve_forever()


if __name__ == "__main__":
    main()
