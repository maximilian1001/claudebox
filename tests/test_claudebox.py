import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import unittest.mock
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "app"))
import claudebox  # noqa: E402

SECRET = "correct-horse-battery"
for name in [n for n in os.environ if n.startswith("CLAUDEBOX_")]:
    del os.environ[name]  # settings of a surrounding claudebox must not leak in


class Base(unittest.TestCase):
    auth = {"CLAUDEBOX_AUTH": "proxy", "CLAUDEBOX_PROXY_SECRET": SECRET}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)  # a session may still write while it ends
        home = self.tmp.name
        hook = os.path.join(HERE, "..", "image", "session-hook.py")
        self.log = os.path.join(home, "fake.log")
        os.environ.update(HOME=home, FAKE_LOG=self.log, CLAUDEBOX_SESSION_HOOK=hook, GIT_CONFIG_GLOBAL="/dev/null")
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        self.env = dict(os.environ, CLAUDEBOX_APP_PORT="0", CLAUDEBOX_CLAUDE_BIN=os.path.join(HERE, "fake-claude"),
                        CLAUDEBOX_TMUX_CONF=os.path.join(HERE, "..", "image", "tmux.conf"),
                        CLAUDEBOX_TMUX_SOCKET="test-" + uuid.uuid4().hex[:8], **self.auth)
        self.start()

    def start(self):
        self.server, self.deck = claudebox.make_server(claudebox.Config(self.env))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.deck.tmux("kill-server", check=False)
        self.tmp.cleanup()

    def req(self, method, path, body=None, **headers):
        h = {"X-Proxy-Secret": SECRET, "X-Claudebox": "1"}
        h.update({k.replace("_", "-"): v for k, v in headers.items()})
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        c.request(method, path, json.dumps(body) if body is not None else None, {k: v for k, v in h.items() if v})
        r = c.getresponse()
        data = r.read()
        c.close()
        self.headers = r.headers
        return r.status, json.loads(data) if data[:1] in (b"{", b"[") else data

    def post(self, path, body=None):
        status, data = self.req("POST", path, body or {})
        self.assertEqual(status, 200, data)
        return data

    def wait(self, fn):
        for _ in range(100):
            if fn():
                return
            time.sleep(0.05)
        self.fail("timed out: %r, screens: %r" % (self.deck.panes(), {c: self.screen(c)[-300:] for c in self.deck.chats if "c-" + c in self.deck.panes()}))

    def screen(self, cid):
        return self.deck.tmux("capture-pane", "-p", "-t", "=c-%s:" % cid)

    def calls(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return f.read().splitlines()

    def chat(self, **kw):
        n = len(self.calls())
        cid = self.post("/api/chats", kw)["id"]
        if kw.get("kind") != "shell":
            self.wait(lambda: len(self.calls()) > n and "READY" in self.screen(cid))
        return cid

    def status(self, cid):
        return next(c for c in self.req("GET", "/api/state")[1]["chats"] if c["id"] == cid)["status"]

    def git_project(self):
        name = self.post("/api/projects", {"name": "demo"})["name"]
        path = os.path.join(self.tmp.name, "projects", name)
        self.git_commit(path)
        return path

    def git_commit(self, path):
        subprocess.run(["git", "-C", path, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "x"], check=True)


class Chats(Base):
    def test_parallel_input_and_stop(self):
        a, b = self.chat(name="one", remote=True), self.chat(name="two; $(touch x)")
        self.assertIn("--remote-control one", self.calls()[0])
        self.assertIn("--permission-mode auto", self.calls()[0])
        self.assertNotIn("--remote-control", self.calls()[1])
        self.post("/api/chats/%s/text" % a, {"text": "hi `id` $HOME \x1b", "enter": True})
        self.wait(lambda: "GOT:hi `id` $HOME" in self.screen(a))
        self.assertNotIn("GOT", self.screen(b))
        self.post("/api/chats/%s/stop" % a)
        self.assertEqual((self.status(a), self.status(b)), ("stopped", "running"))

    def test_restore_resumes_only_running(self):
        a, b = self.chat(name="a"), self.chat(name="b")
        self.post("/api/chats/%s/stop" % b)
        # /clear moved the chat to another session
        new = str(uuid.uuid4())
        open(os.path.join(self.tmp.name, ".claude/projects/x", new + ".jsonl"), "w").close()
        with open(os.path.join(self.tmp.name, ".claudebox/sessions", a), "w") as f:
            f.write(new)
        self.deck.tmux("kill-server")
        self.server.shutdown()
        self.server.server_close()
        self.start()
        self.deck.restore()
        self.wait(lambda: len(self.calls()) == 3)
        self.assertIn("--resume " + new, self.calls()[2])
        self.assertEqual((self.status(a), self.status(b)), ("running", "stopped"))

    def test_exit_and_crash(self):
        a, b = self.chat(name="a"), self.chat(name="b")
        self.post("/api/chats/%s/text" % a, {"text": "/exit", "enter": True})
        self.post("/api/chats/%s/text" % b, {"text": "/crash", "enter": True})
        self.wait(lambda: (self.status(a), self.status(b)) == ("stopped", "failed"))

    def test_remote_toggle(self):
        a = self.chat(name="a")
        self.post("/api/chats/%s/remote" % a, {"on": True})
        self.wait(lambda: "GOT:/remote-control a" in self.screen(a))
        self.post("/api/chats/%s/remote" % a, {"on": False})
        self.wait(lambda: len(self.calls()) == 2)
        self.assertIn("--resume", self.calls()[1])
        self.assertNotIn("--remote-control", self.calls()[1])

    def chat_state(self, cid):
        return next(c for c in self.req("GET", "/api/state")[1]["chats"] if c["id"] == cid)

    def test_title_comes_from_claude_unless_named(self):
        a, b = self.chat(remote=True), self.chat(remote=True, name="mine")
        self.assertRegex(self.calls()[0], r"--remote-control$")  # a name here would keep Claude Code from finding a title
        self.assertRegex(self.calls()[1], r"--remote-control mine$")
        self.assertEqual(self.chat_state(a)["name"], "")
        for cid in (a, b):
            self.post("/api/chats/%s/text" % cid, {"text": "/title \u2733 Fix the login", "enter": True})
        self.wait(lambda: self.chat_state(a)["name"] == "Fix the login")
        self.assertEqual(self.chat_state(b)["name"], "mine")
        for title in ("\u2733 Fix the logout", "\u2733 Claude Code"):  # the default title is none
            self.post("/api/chats/%s/text" % a, {"text": "/title " + title, "enter": True})
            self.wait(lambda: "GOT:/title " + title in self.screen(a))
            self.wait(lambda: self.chat_state(a)["name"] == "Fix the logout")
        self.post("/api/chats/%s/stop" % a)
        self.assertEqual(self.chat_state(a)["name"], "Fix the logout")
        self.post("/api/chats/%s/rename" % a, {"name": "own"})
        self.post("/api/chats/%s/restart" % a)
        self.wait(lambda: len(self.calls()) == 3)
        self.assertRegex(self.calls()[2], r"--remote-control own$")

    def test_busy(self):
        a = self.chat(name="a")
        for text, busy in (("\u273b Baked for 1s", False), ("\u273d Architecting\u2026", True), ("ready\u2026", False), ("auto mode on \u00b7 esc to interrupt", True)):
            self.post("/api/chats/%s/text" % a, {"text": "/screen " + text, "enter": True})
            self.wait(lambda: self.screen(a).startswith(text))
            self.assertEqual(self.chat_state(a)["busy"], busy, text)

    def test_old_automatic_names_become_titles(self):
        a, b = self.chat(name="demo 24.12. 11:34"), self.chat(name="mine")
        for c in self.deck.chats.values():
            del c["named"]
        self.deck.save()
        deck = claudebox.Deck(claudebox.Config(self.env))
        self.assertEqual([deck.chats[i]["named"] for i in (a, b)], [False, True])

    def test_history(self):
        a, sh = self.chat(name="a"), self.chat(kind="shell", name="sh")
        rows = [{"type": "mode"}, {"type": "user", "message": {"content": "Hi <b>"}}, {"type": "user", "isMeta": True, "message": {"content": "meta"}},
                {"type": "user", "message": {"content": "<command-name>/clear</command-name>"}}, {"type": "assistant", "isSidechain": True, "message": {"content": "side"}},
                {"type": "assistant", "message": {"content": [{"type": "thinking", "thinking": "x"}, {"type": "text", "text": "Hello"}, {"type": "tool_use", "name": "Bash", "input": {"command": "ls\n -l"}}]}},
                {"type": "user", "message": {"content": [{"type": "tool_result", "content": "secret"}, {"type": "text", "text": "<system-reminder>r</system-reminder> ok"}]}}, {"type": "user", "message": None}]
        with open(os.path.join(self.tmp.name, ".claude/projects/x", self.deck.chats[a]["session"] + ".jsonl"), "w") as f:
            f.write("\n".join(map(json.dumps, rows)) + "\nbroken{")
        n = len(self.calls())
        self.post("/api/chats/%s/stop" % a)
        status, r = self.req("GET", "/api/chats/%s/history" % a)
        self.assertEqual((status, r["more"]), (200, False))
        self.assertEqual([(i["role"], i["text"]) for i in r["items"]], [("user", "Hi <b>"), ("assistant", "Hello"), ("tool", "Bash  ls -l"), ("user", "ok")])
        self.assertEqual((self.status(a), len(self.calls())), ("stopped", n))  # reading starts nothing
        self.assertEqual(self.req("GET", "/api/chats/%s/history" % sh)[1]["items"], [])
        self.assertEqual(self.req("GET", "/api/chats/%s/history" % a, X_Proxy_Secret=None)[0], 403)

    def test_version_has_release_notes(self):
        with open(os.path.join(HERE, "..", "CHANGELOG.md"), encoding="utf-8") as f:
            self.assertIn("\n## %s - " % claudebox.VERSION, f.read())

    def test_worktree(self):
        path = self.git_project()
        a, b = (self.chat(project="demo", name="Fix Ü bug", worktree=True) for _ in range(2))
        dirs = [self.deck.chats[i]["cwd"] for i in (a, b)]
        self.assertNotEqual(*dirs)
        self.assertEqual(subprocess.check_output(["git", "-C", path, "status", "--porcelain"]), b"")
        open(os.path.join(dirs[1], "new"), "w").close()
        self.assertEqual(self.post("/api/chats/%s/delete" % a)["kept"], "")
        self.assertEqual(self.post("/api/chats/%s/delete" % b)["kept"], dirs[1])
        self.assertEqual([os.path.isdir(d) for d in dirs], [False, True])

    def test_worktree_needs_commit(self):
        self.post("/api/projects", {"name": "fresh"})
        status, r = self.req("POST", "/api/chats", {"project": "fresh", "worktree": True})
        self.assertEqual((status, r["error"]), (409, "no_commit"))

    def slow_git(self):
        """A git whose clone reports progress, waits for the file "go" and then clones a real local repository."""
        source, tools = os.path.join(self.tmp.name, "source"), os.path.join(self.tmp.name, "tools")
        real = shutil.which("git")
        subprocess.run([real, "init", "-q", source], check=True)
        subprocess.run([real, "-C", source, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "--allow-empty", "-m", "x"], check=True)
        os.mkdir(tools)
        with open(os.path.join(tools, "git"), "w") as f:
            f.write('''#!/bin/bash
[ "$1" = clone ] || exec %s "$@"
printf 'Cloning into x...\\nReceiving objects:  10%% (1/10)\\rReceiving objects:  50%% (5/10), 1.50 MiB | 2.00 MiB/s\\rReceiving objects:  50%% (5/10), 1.50 MiB | 2.00 MiB/s\\r' >&2
mkdir "${@: -1}"
while [ ! -e "%s/go" ]; do sleep 0.05; done
rmdir "${@: -1}"
exec %s clone "%s" "${@: -1}"
''' % (real, self.tmp.name, real, source))
        os.chmod(os.path.join(tools, "git"), 0o755)
        old = os.environ["PATH"]
        os.environ["PATH"] = tools + ":" + old
        self.addCleanup(os.environ.update, PATH=old)

    def clones(self):
        return self.req("GET", "/api/state")[1]["clones"]

    def test_clone_progress(self):
        self.slow_git()
        self.assertEqual(self.post("/api/projects", {"repo": "someone/thing"}), {"name": "thing", "cloning": True})
        self.wait(lambda: self.clones()[0]["percent"] == 40)
        c = self.clones()[0]
        self.assertEqual((c["step"], c["size"], c["speed"], c["error"]), ("receive", "1.50 MiB", "2.00 MiB/s", ""))
        self.assertEqual(self.req("GET", "/api/state")[1]["projects"], [])
        self.assertEqual(self.req("POST", "/api/chats", {"project": "thing"})[0], 404)
        self.assertEqual(self.req("POST", "/api/projects", {"repo": "someone/thing"})[0], 409)
        lists, listdir = [], os.listdir
        def slow_listdir(path):  # gives the clone time to finish while state() is reading
            names = listdir(path)
            if threading.current_thread() is not threading.main_thread():
                time.sleep(0.3)
            return names
        open(os.path.join(self.tmp.name, "go"), "w").close()
        with unittest.mock.patch.object(claudebox.os, "listdir", slow_listdir):
            while not lists or lists[-1][0]:
                s = self.req("GET", "/api/state")[1]
                lists.append(([c["name"] for c in s["clones"]], [p["name"] for p in s["projects"]]))
        self.assertTrue(all(sorted(c + p) == ["thing"] for c, p in lists), lists)
        self.assertEqual(self.req("GET", "/api/state")[1]["projects"], [{"name": "thing", "git": True}])
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, "projects")), ["thing"])
        self.chat(project="thing", worktree=True)

    def test_clone_cancel(self):
        self.slow_git()
        self.post("/api/projects", {"repo": "someone/thing"})
        self.wait(lambda: self.clones()[0]["percent"] == 40)
        proc = self.deck.clones["thing"]["proc"]
        self.post("/api/clones/thing/cancel")
        self.assertEqual(self.clones(), [])
        self.wait(lambda: proc.poll() is not None and os.listdir(os.path.join(self.tmp.name, "projects")) == [])
        self.assertEqual(self.req("POST", "/api/clones/thing/cancel")[0], 404)

    def test_clone_fails_and_retries(self):
        self.post("/api/projects", {"repo": "https://user:geheim@127.0.0.1:1/thing.git"})
        self.wait(lambda: self.clones()[0]["error"])
        self.assertEqual(self.clones()[0]["error"], "git_failed")
        self.assertIn("127.0.0.1", self.clones()[0]["detail"])
        self.assertNotIn("geheim", json.dumps(self.clones()))
        self.slow_git()
        open(os.path.join(self.tmp.name, "go"), "w").close()
        self.post("/api/clones/thing/retry")
        self.wait(lambda: [p["name"] for p in self.req("GET", "/api/state")[1]["projects"]] == ["thing"])

    def test_clone_restarts_after_container_restart(self):
        self.slow_git()
        old = os.path.join(self.tmp.name, "projects", ".cloning-thing-0123abcd")
        subprocess.run(["git", "init", "-q", old], check=True)
        subprocess.run(["git", "-C", old, "remote", "add", "origin", "https://example.com/thing.git"], check=True)
        open(os.path.join(self.tmp.name, "go"), "w").close()
        self.deck.restore()
        self.wait(lambda: os.listdir(os.path.join(self.tmp.name, "projects")) == ["thing"] and not self.clones())

    def test_same_repository_twice(self):
        path = self.git_project()
        subprocess.run(["git", "-C", path, "remote", "add", "origin", "https://user:secret@github.com/Some/Repo.git"], check=True)
        for repo in ("some/repo", "https://github.com/some/repo", "git@github.com:some/repo.git", "ssh://git@github.com:22/some/repo/"):
            status, r = self.req("POST", "/api/projects", {"repo": repo, "name": "second"})
            self.assertEqual((status, r["error"], r["detail"]), (409, "repo_exists", "demo"), repo)
        self.slow_git()
        self.assertTrue(self.post("/api/projects", {"repo": "some/repo", "name": "second", "again": True})["cloning"])
        self.assertEqual(self.req("POST", "/api/projects", {"repo": "other/repo", "name": "third"})[0], 200)
        self.assertEqual(self.req("POST", "/api/projects", {"repo": "other/repo", "name": "fourth"})[1]["detail"], "third")
        open(os.path.join(self.tmp.name, "go"), "w").close()
        self.wait(lambda: not self.clones())

    def pushed_project(self):
        path, remote = self.git_project(), os.path.join(self.tmp.name, "remote.git")
        subprocess.run(["git", "init", "-q", "--bare", remote], check=True)
        subprocess.run(["git", "-C", path, "remote", "add", "origin", remote], check=True)
        subprocess.run(["git", "-C", path, "push", "-q", "origin", "main"], check=True)
        return path

    def test_loss(self):
        path = self.pushed_project()
        clean = {"changes": 0, "commits": 0, "stashes": 0, "ignored": [], "unknown": False}
        loss = lambda: self.post("/api/projects/demo/check")["loss"]  # noqa: E731
        self.assertEqual(loss(), clean)
        cid = self.chat(project="demo", worktree=True)
        self.assertEqual(loss(), clean)
        tree = self.deck.chats[cid]["cwd"]
        self.git_commit(tree)  # only on the branch of the working copy
        self.assertEqual(loss(), {**clean, "commits": 1})
        with open(os.path.join(tree, "new"), "w") as f:
            f.write("x")
        self.assertEqual(loss(), {**clean, "commits": 1, "changes": 1})
        subprocess.run(["git", "-C", tree, "-c", "user.name=t", "-c", "user.email=t@example.com", "stash", "-q", "-u"], check=True)
        self.assertEqual((loss()["changes"], loss()["stashes"]), (0, 1))
        with open(os.path.join(path, ".git", "info", "exclude"), "a") as f:
            f.write(".env\n")
        open(os.path.join(path, ".env"), "w").close()
        self.assertEqual(loss()["ignored"], [".env"])
        subprocess.run(["git", "-C", tree, "checkout", "-q", "--detach"], check=True)
        self.git_commit(tree)  # on no branch at all
        self.assertEqual(loss()["commits"], 2)
        os.remove(os.path.join(path, ".git", "HEAD"))
        self.assertTrue(loss()["unknown"])
        plain = os.path.join(self.tmp.name, "projects", "plain")
        os.mkdir(plain)
        self.assertFalse(self.post("/api/projects/plain/check")["loss"]["unknown"])
        open(os.path.join(plain, "file"), "w").close()
        self.assertTrue(self.post("/api/projects/plain/check")["loss"]["unknown"])

    def test_remove_project(self):
        path = self.pushed_project()
        self.post("/api/projects", {"name": "other"})
        a, server = self.chat(project="demo", worktree=True), self.chat(project="demo", kind="server")
        b = self.chat(project="other")
        check = self.post("/api/projects/demo/check")
        self.assertEqual((check["chats"], check["server"], check["busy"]), (1, True, False))
        self.assertEqual(check["live"], 2)
        open(os.path.join(path, "late"), "w").close()
        for seen in (check["loss"], None):  # not what was agreed to
            status, r = self.req("POST", "/api/projects/demo/remove", {"seen": seen})
            self.assertEqual((status, r["error"]), (409, "project_changed"))
        self.assertEqual((self.status(a), os.path.isdir(path)), ("running", True))
        self.post("/api/projects/demo/remove", {"seen": self.post("/api/projects/demo/check")["loss"]})
        state = self.req("GET", "/api/state")[1]
        self.assertEqual(([c["id"] for c in state["chats"]], [p["name"] for p in state["projects"]]), ([b], ["other"]))
        self.assertFalse(self.deck.is_live(a) or self.deck.is_live(server))
        projects = os.path.join(self.tmp.name, "projects")
        self.wait(lambda: os.listdir(projects) == ["other"])
        self.assertEqual(self.post("/api/projects", {"name": "demo"})["name"], "demo")
        self.assertFalse(next(p for p in self.req("GET", "/api/state")[1]["projects"] if p["name"] == "demo")["git"])
        for name in ("..", ".hidden", "nope", "%2e%2e"):
            self.assertIn(self.req("POST", "/api/projects/%s/remove" % name, {})[0], (400, 404))

    def test_rename_project(self):
        path = self.pushed_project()
        self.git_project_named("demo-2")
        a, b, server = self.chat(project="demo", worktree=True), self.chat(project="demo"), self.chat(project="demo", kind="server")
        other = self.chat(project="demo-2")
        self.post("/api/chats/%s/stop" % b)
        base, new = os.path.join(self.tmp.name, ".claude", "projects"), os.path.join(self.tmp.name, "projects", "shop")
        slug = lambda p: os.path.join(base, "".join(ch if ch.isalnum() else "-" for ch in p))  # noqa: E731
        tree, sid = self.deck.chats[a]["cwd"], self.deck.session(self.deck.chats[a])[0]
        for p in (path, tree, path + "-2"):
            os.makedirs(slug(p), exist_ok=True)
            open(os.path.join(slug(p), "mark"), "w").close()
        open(os.path.join(slug(tree), sid + ".jsonl"), "w").close()
        os.makedirs(slug(new))  # left over from an earlier project
        for name in ("demo-2", "../x", "", ".x"):
            self.assertIn(self.req("POST", "/api/projects/demo/rename", {"name": name})[0], (400, 409))
        n = len(self.calls())
        self.assertEqual(self.post("/api/projects/demo/rename", {"name": "shop"})["name"], "shop")
        self.wait(lambda: sum("SIGNED-OFF" not in str(c) for c in self.calls()[n:]) == 2 and "READY" in self.screen(a))
        moved = self.deck.chats[a]["cwd"]
        self.assertEqual(moved, tree.replace(path, new))
        self.assertEqual([self.status(i) for i in (a, b, server, other)], ["running", "stopped", "waiting", "running"])
        self.assertTrue(any("--resume" in str(c) and sid in str(c) for c in self.calls()[n:]))
        self.assertEqual(self.deck.chats[other]["project"], "demo-2")
        for p in (moved, new):
            self.assertEqual(subprocess.check_output(["git", "-C", p, "status", "--porcelain"]), b"")
        self.assertNotIn(b"prunable", subprocess.check_output(["git", "-C", new, "worktree", "list", "--porcelain"]))
        self.assertEqual([os.path.exists(os.path.join(slug(p), "mark")) for p in (new, moved, path + "-2", path, tree)], [True, True, True, False, False])
        self.assertEqual(self.post("/api/projects/shop/check")["loss"]["unknown"], False)
        self.chat(project="shop", worktree=True)

    def git_project_named(self, name):
        self.post("/api/projects", {"name": name})
        self.git_commit(os.path.join(self.tmp.name, "projects", name))

    def test_remove_link_keeps_target(self):
        target = os.path.join(self.tmp.name, "elsewhere")
        os.mkdir(target)
        open(os.path.join(target, "file"), "w").close()
        projects = os.path.join(self.tmp.name, "projects")
        os.symlink(target, os.path.join(projects, "link"))
        self.post("/api/projects/link/remove", {"seen": self.post("/api/projects/link/check")["loss"]})
        self.wait(lambda: os.listdir(projects) == [])
        self.assertEqual(os.listdir(target), ["file"])

    def test_removal_continues_after_restart(self):
        projects = os.path.join(self.tmp.name, "projects")
        for name in (".removing-demo-0123abcd", ".removing-mine", "demo"):
            os.makedirs(os.path.join(projects, name, "sub"))
        self.deck.restore()
        self.wait(lambda: sorted(os.listdir(projects)) == [".removing-mine", "demo"])

    def test_model(self):
        a = self.chat()
        self.assertIn("--model opus --effort medium", self.calls()[-1])
        self.chat(model="", effort="")
        self.assertNotIn("--model", self.calls()[-1])
        self.assertNotIn("--effort", self.calls()[-1])
        self.chat(model="sonnet", effort="high")
        self.assertIn("--model sonnet --effort high", self.calls()[-1])
        path = os.path.join(self.tmp.name, ".claude/projects/x", self.deck.chats[a]["session"] + ".jsonl")
        for used, effort, expected in (("claude-opus-5-6", "high", "--model opus --effort high"), ("claude-haiku-5-5", None, "--model claude-haiku-5-5 --effort medium")):
            with open(path, "a") as f:
                f.write(json.dumps({"type": "assistant", "effort": effort, "message": {"model": used}}) + "\n")
                f.write(json.dumps({"type": "assistant", "isSidechain": True, "message": {"model": "claude-sonnet-5-6"}}) + "\n")
                f.write(json.dumps({"type": "assistant", "message": {"model": "<synthetic>"}}) + "\n")
            n = len(self.calls())
            self.post("/api/chats/%s/restart" % a)
            self.wait(lambda: len(self.calls()) > n)
            self.assertIn(expected, self.calls()[-1])
        for bad in ({"model": "-x"}, {"model": "a b"}, {"model": 1}, {"effort": "huge"}):
            self.assertEqual(self.req("POST", "/api/chats", bad)[1]["error"], "bad_model")

    def test_project_without_commit(self):
        self.post("/api/projects", {"name": "fresh"})
        self.assertEqual(self.req("GET", "/api/state")[1]["projects"], [{"name": "fresh", "git": False}])
        a = self.chat(kind="server", project="fresh")
        self.assertIn("--spawn same-dir", self.calls()[-1])
        self.post("/api/chats/%s/stop" % a)
        self.git_commit(os.path.join(self.tmp.name, "projects", "fresh"))
        self.assertEqual(self.req("GET", "/api/state")[1]["projects"], [{"name": "fresh", "git": True}])

    def test_server_once_per_project(self):
        self.git_project()
        a = self.chat(kind="server", project="demo", name="demo")
        self.assertEqual(self.post("/api/chats", {"kind": "server", "project": "demo"})["id"], a)
        self.assertIn("ANTHROPIC_MODEL=opus", self.deck.tmux("show-environment", "-t", "=c-" + a))
        self.assertRegex(self.calls()[0], r"^remote-control --name demo --spawn worktree --capacity 8 --permission-mode auto")

    def test_server_waits_for_confirmation(self):
        self.git_project()
        a = self.chat(kind="server", project="demo", name="demo")
        status = lambda: next(c["status"] for c in self.deck.state()["chats"] if c["id"] == a)
        self.wait(lambda: status() == "waiting")
        self.post("/api/chats/%s/text" % a, {"text": "y", "enter": True})
        self.wait(lambda: status() == "running")

    def test_server_signs_off(self):
        self.git_project()
        a = self.chat(kind="server", project="demo", name="demo")
        self.wait(lambda: "(y/n)" in self.screen(a))
        self.post("/api/chats/%s/stop" % a)
        self.assertIn("SIGNED-OFF", self.calls())

    def test_server_reconnects_when_taken(self):
        self.git_project()
        taken = os.environ["FAKE_LOG"] + ".taken"
        open(taken, "w").close()
        a = self.post("/api/chats", {"kind": "server", "project": "demo"})["id"]
        status = lambda: next(c["status"] for c in self.deck.state()["chats"] if c["id"] == a)
        self.wait(lambda: status() == "starting")
        self.deck.reconnect(self.deck.panes())
        self.wait(lambda: status() == "starting")
        os.remove(taken)
        self.deck.reconnect(self.deck.panes())
        self.wait(lambda: status() == "waiting")
        self.assertEqual(len(self.calls()), 3)

    def test_shell(self):
        a = self.chat(kind="shell", name="sh")
        self.post("/api/chats/%s/text" % a, {"text": "echo $((40+2))x", "enter": True})
        self.wait(lambda: "42x" in self.screen(a))

    def test_input_while_scrolled_back(self):
        a = self.chat(name="a")
        for i, send in enumerate((lambda: self.post("/api/chats/%s/text" % a, {"text": "x0", "enter": True}),
                                  lambda: (self.post("/api/chats/%s/text" % a, {"text": "x1"}),
                                           self.deck.tmux("copy-mode", "-t", "=c-%s:" % a), self.post("/api/chats/%s/key" % a, {"key": "Enter"})))):
            self.deck.tmux("copy-mode", "-t", "=c-%s:" % a)
            send()
            self.wait(lambda: "GOT:x%d" % i in self.screen(a))

    def test_text_and_links(self):
        full = "https://example.com/login?code=" + "a1B2" * 40
        a = self.chat(kind="shell", name="sh")
        script = os.path.join(self.tmp.name, "out.py")
        with open(script, "w") as f:  # hard line breaks like Claude Code; the first link also as a hidden terminal link
            f.write("import os\nw = os.get_terminal_size().columns\nu = %r\n"
                    "p = lambda s: [s[i:i + w] for i in range(0, len(s), w)]\n"
                    "print('\\n'.join('\\x1b]8;;' + u + '\\x1b\\\\' + x + '\\x1b]8;;\\x1b\\\\' for x in p(u)))\n"
                    "print('\\n'.join(p(u.replace('login', 'plain'))))\nprint('\\x1b[31mred\\x1b[0m (see https://example.org/x).')\nprint('DONE')\n" % full)
        self.post("/api/chats/%s/text" % a, {"text": "clear; python3 " + script, "enter": True})
        self.wait(lambda: "\nDONE" in self.screen(a))
        status, r = self.req("GET", "/api/chats/%s/text" % a)
        self.assertEqual(status, 200)
        self.assertEqual(set(r["links"]), {full, full.replace("login", "plain"), "https://example.org/x"})
        self.assertIn("red (see", r["text"])
        self.assertNotIn("\x1b", r["text"])
        self.assertEqual(self.req("GET", "/api/chats/%s/text" % a, X_Proxy_Secret=None)[0], 403)
        self.assertEqual(self.req("GET", "/api/chats/deadbeef/text")[0], 404)

    def test_tmux_menus_and_prefix_are_off(self):
        self.chat(name="a")
        keys = self.deck.tmux("list-keys")
        self.assertFalse([k[:60] for k in keys.splitlines() if "display-menu" in k or "-T prefix" in k])
        self.assertEqual(self.deck.tmux("show-options", "-gv", "prefix").strip().lower(), "none")

    def test_bad_input(self):
        a = self.chat(name="a")
        for path, body, want in [
            ("/api/chats", {"project": "../x"}, 400), ("/api/chats", {"project": "nope"}, 404), ("/api/chats", {"mode": "x"}, 400),
            ("/api/chats", {"kind": "server"}, 400), ("/api/chats/%s/key" % a, {"key": "C-b"}, 400),
            ("/api/chats/deadbeef/stop", {}, 404), ("/api/chats/..%2f/stop", {}, 404), ("/api/chats/ABCDEF12/stop", {}, 404),
            ("/api/projects", {"repo": "--upload-pack=x"}, 400), ("/api/projects", {"repo": "file:///etc"}, 400),
            ("/api/projects", {"repo": "ext::sh -c id"}, 400), ("/api/projects", {"name": ".ssh"}, 400), ("/api/projects", {"name": ""}, 400),
        ]:
            self.assertEqual(self.req("POST", path, body)[0], want, (path, body))
        for path in ("/../claudebox.py", "/..%2fclaudebox.py", "/claudebox.py"):
            self.assertEqual(self.req("GET", path)[0], 404)


class ProxyAuth(Base):
    def test_header_required(self):
        for path in ("/", "/app.js", "/api/state"):
            self.assertEqual(self.req("GET", path, X_Proxy_Secret=None)[0], 403)
            self.assertEqual(self.req("GET", path, X_Proxy_Secret="wrong")[0], 403)
            self.assertEqual(self.req("GET", path)[0], 200)
        self.assertEqual(self.req("GET", "/auth/check")[0], 204)
        self.assertEqual(self.req("GET", "/auth/check", X_Proxy_Secret=None)[0], 401)
        self.assertEqual(self.req("GET", "/healthz", X_Proxy_Secret=None)[0], 200)
        self.assertEqual(self.req("POST", "/api/chats", {}, X_Proxy_Secret=None)[0], 403)

    def test_cross_site(self):
        self.assertEqual(self.req("POST", "/api/chats", {}, X_Claudebox=None)[0], 403)
        self.assertEqual(self.req("POST", "/api/chats", {}, Origin="https://evil.example")[0], 403)
        self.assertEqual(self.req("POST", "/api/chats", {}, Origin="http://127.0.0.1:%d" % self.port)[0], 200)

    def test_config(self):
        for bad in ({"CLAUDEBOX_AUTH": "x"}, {"CLAUDEBOX_PROXY_SECRET": "short"}, {"CLAUDEBOX_DEFAULT_MODE": "x"}, {"CLAUDEBOX_AUTH": "password"}):
            with self.assertRaises(SystemExit):
                claudebox.Config({**self.env, **bad})


class PasswordAuth(Base):
    auth = {"CLAUDEBOX_AUTH": "password", "CLAUDEBOX_PASSWORD": SECRET}

    def test_login(self):
        self.assertEqual(self.req("GET", "/api/state")[0], 401)
        self.assertEqual(self.req("POST", "/api/chats", {})[0], 401)
        self.assertEqual(self.req("GET", "/")[0], 200)
        self.assertEqual(self.req("POST", "/api/login", {"password": "wrong"})[0], 401)
        self.assertEqual(self.req("POST", "/api/login", {"password": SECRET}, X_Forwarded_Proto="https")[0], 200)
        raw = self.headers["Set-Cookie"]
        self.assertIn("HttpOnly; SameSite=Strict; Secure", raw)
        cookie = raw.split(";")[0]
        self.assertEqual(self.req("GET", "/api/state", Cookie=cookie)[0], 200)
        self.assertEqual(self.req("GET", "/auth/check", Cookie=cookie)[0], 204)
        exp, sig = cookie.split("=")[1].split(".")
        self.assertEqual(self.req("GET", "/api/state", Cookie="claudebox=%d.%s" % (int(exp) + 1, sig))[0], 401)


if __name__ == "__main__":
    unittest.main()
