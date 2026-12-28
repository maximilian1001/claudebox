<div align="center">

<img src="docs/logo.svg" alt="" width="88">

# claudebox

**Claude Code on your own server, in your pocket.**<br>
Run as many sessions in parallel as you like and pick them up from your phone or any browser.

[![build](../../actions/workflows/build.yml/badge.svg)](../../actions/workflows/build.yml)

[Quick start](#quick-start) · [What you can do](#what-you-can-do-with-it) · [How it works](#how-it-works) · [Security](#security) · [Settings](#settings)

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.webp"><img src="docs/hero-light.webp" alt="claudebox in a desktop browser with a chat open, and the chat list on a phone" width="100%"></picture>

</div>

## What is this?

[Claude Code](https://code.claude.com/docs) is a coding agent for the terminal. On a laptop it stops when you close the lid, and typing in a terminal on a phone is no fun.

claudebox puts it into a container on a machine that is always on, with a web page made for thumbs as well as for keyboards. Start a task at your desk, check on it on the train, approve the next step from the sofa. The sessions keep running, whether a browser is open or not.

## What you can do with it

<table>
<tr>
<td width="33%" align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/new-dark.webp"><img src="docs/new-light.webp" alt="Dialog for a new chat with project, name, permissions, Remote Control and own working copy" width="270"></picture></td>
<td width="33%" align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/chat-dark.webp"><img src="docs/chat-light.webp" alt="A chat on a phone with key bar and message box" width="270"></picture></td>
<td width="33%" align="center"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/copy-dark.webp"><img src="docs/copy-light.webp" alt="Copy view with the complete link and selectable text" width="270"></picture></td>
</tr>
<tr>
<td valign="top"><b>Start chats in parallel</b><br>One tap for a new chat. Give it its own Git worktree and branch, so that chats in the same project do not get in each other's way.</td>
<td valign="top"><b>Work from your phone</b><br>The real terminal, plus a message box with autocorrect and the keys a phone lacks: Esc, Tab, arrows, Ctrl+C.</td>
<td valign="top"><b>Get things out</b><br>Text you can really select, and links in one piece, even when the terminal breaks them over two lines.</td>
</tr>
</table>

- 📱 **Claude app, too.** With [Remote Control](https://code.claude.com/docs/en/remote-control), chats show up in the Claude app and on claude.ai/code. Flip the switch of a project to start new chats for it right from the app.
- 📦 **Projects in one step.** Paste a GitHub address and watch the clone progress. The project is ready for chats as soon as it is complete. Rename or remove it later, with a warning before unsaved work gets lost.
- ⏯️ **Pause and resume.** One click frees the memory of a chat you do not need right now. You can still read its history, and one more click continues it.
- 🔁 **Survives restarts.** After a restart of the container, chats come back with their history. If the connection drops, the page reconnects by itself.
- 🐳 **Docker inside.** Sessions can build and run containers in a separate Docker-in-Docker container, without access to the Docker of your host.
- 👀 **Claude can see its work.** Headless Chromium with Playwright is on board, so it can open the page it just built and take a screenshot.
- 🖥️ **At home on the desktop.** Two columns on large screens, a compact view for long lists, light and dark, and states you can tell apart without relying on color.
- 🔒 **Yours.** Your server, your files, your sign-in. Use the built-in password or your own single sign-on in front.

<details>
<summary><b>Tools in the image</b></summary>

| | |
|---|---|
| Languages | Python with uv and ruff, Node.js, Go, C/C++ build tools |
| Git and containers | git, git-lfs, gh, Docker CLI with Buildx and Compose |
| Search and data | ripgrep, fd, jq, yq, SQLite, clients for PostgreSQL, MariaDB and Redis |
| Web and documents | Chromium with Playwright (`playwright screenshot --full-page https://example.com page.png`), ImageMagick, PDF tools |
| Shell and network | shellcheck, shfmt, tmux, ssh, rsync, curl, dig, socat, strace, htop and more |

</details>

## How it works

```mermaid
flowchart LR
  phone["📱 Phone"] & desktop["🖥️ Desktop"] -->|HTTPS| proxy["Your reverse proxy"]
  proxy --> web
  subgraph box["claudebox container"]
    web["Web page"] --> tmux["tmux<br>one session per chat"] --> claude["Claude Code<br>chat 1, chat 2, chat 3 …"]
  end
  claude --> home[("Home volume<br>projects, logins, history")]
  claude -.->|optional| dind["Docker-in-Docker<br>container"]
  claude --> api["Anthropic"]
  api <-->|Remote Control| app["📱 Claude app"]
```

Every chat is a normal Claude Code process in its own tmux session. The page only connects to it, so closing the browser changes nothing. No database and no build step: a small Python server from the standard library, [ttyd](https://github.com/tsl0922/ttyd) and [Caddy](https://caddyserver.com).

## Quick start

```sh
docker build -t claudebox .
docker run -d --name claudebox -p 127.0.0.1:8080:8080 -v claudebox-home:/home/dev \
  -e CLAUDEBOX_PASSWORD='a long random password' claudebox
```

1. Open http://localhost:8080 and sign in.
2. Start a chat. Claude Code asks you to sign in once. Choose the Claude account with subscription: Remote Control does not work with a Console account (API billing).
3. For private repositories, open a plain terminal and run `gh auth login`, then `gh auth setup-git`.

### More setups

| Example | For |
|---|---|
| [`compose.yml`](examples/compose.yml) | Docker Compose with the built-in password |
| [`compose-docker.yml`](examples/compose-docker.yml) | The same, with Docker for the sessions |
| [`traefik-forward-auth.yml`](examples/traefik-forward-auth.yml) | Behind Traefik with your own single sign-on |
| [`swarm-docker.yml`](examples/swarm-docker.yml) | Docker Swarm, with Docker for the sessions |

## Security

> [!IMPORTANT]
> Whoever can open claudebox has a shell with everything the container can reach.

Use HTTPS, and put your own sign-in in front if it is reachable from the internet. The Claude and GitHub logins are stored in the home volume, so treat it and its backups as secret.

| `CLAUDEBOX_AUTH` | Meaning |
|---|---|
| `password` (default) | Built-in sign-in with `CLAUDEBOX_PASSWORD` |
| `proxy` | A reverse proxy does the sign-in and proves itself with the header `X-Proxy-Secret` |
| `none` | No protection. Only for a trusted local machine |

## Settings

Values marked * can also be read from a file with the suffix `_FILE`.

| Variable | Default | Meaning |
|---|---|---|
| `CLAUDEBOX_PASSWORD`* | | Password, at least 12 characters |
| `CLAUDEBOX_PROXY_SECRET`* | | Shared secret for `proxy`, at least 12 characters |
| `CLAUDEBOX_DEFAULT_MODEL` | `opus` | Model chosen for new chats: an alias like `fable`, `opus`, `sonnet` or `haiku`, or a full name. Empty leaves it to Claude Code |
| `CLAUDEBOX_DEFAULT_EFFORT` | `medium` | `low`, `medium`, `high`, `xhigh`, `max`, or empty to leave it to Claude Code |
| `CLAUDEBOX_DEFAULT_MODE` | `auto` | `default`, `acceptEdits`, `plan`, `auto` or `bypassPermissions` |
| `CLAUDEBOX_DEFAULT_REMOTE_CONTROL` | `1` | Preselect Remote Control for new chats |
| `CLAUDEBOX_REMOTE_CAPACITY` | `8` | Parallel chats per project started from the Claude app |
| `CLAUDEBOX_TITLE` | `claudebox` | Title of the page |
| `CLAUDEBOX_FONT_SIZE` | `13` | Terminal font size |
| `CLAUDEBOX_FONT_FAMILY` | JetBrains Mono Nerd Font (bundled) | Terminal font, any CSS font list. Avoid `Courier`, it is very thin on Android |
| `CLAUDEBOX_PROJECTS_DIR` | `~/projects` | Where projects are stored |
| `CLAUDEBOX_CLAUDE_CHANNEL` | `latest` | `latest`, `stable` or a version, for the first installation |
| `CLAUDEBOX_SUDO` | `0` | Passwordless sudo inside the container |
| `PUID`, `PGID` | `1000` | Owner of the files in the home volume |

Own setup steps: mount scripts to `/etc/claudebox/init.d/*.sh` or create `~/.claudebox/init.sh`. They run as the normal user on every start.

## Docker for the sessions

The image contains the Docker CLI, not a daemon. The daemon runs in a second container based on the official `docker:dind` image, so claudebox itself stays unprivileged and never sees the Docker daemon of the host. See [`examples/compose-docker.yml`](examples/compose-docker.yml).

- The dind container is privileged. Whoever controls it can take over the host, so enable it only if you trust the sessions that far.
- The home volume is mounted at the same path in both containers, so bind mounts like `-v "$PWD:/app"` work inside the home directory.
- Published ports are reachable at the host name `docker`, for example `curl http://docker:3000`.
- Swarm services cannot be privileged. `dind-launcher.sh` in the image is a small service that starts the dind container on its node instead, see [`examples/swarm-docker.yml`](examples/swarm-docker.yml).

## Good to know

- Do not set `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`, it disables Remote Control.
- After a container restart, chats continue with their history, but a step that was running is lost. Chats started from the Claude app through the project switch are not reopened.
- Run only one instance per home volume.

## Development

Every change that reaches users gets a new version: raise `VERSION` in `app/claudebox.py` and describe the change in [`CHANGELOG.md`](CHANGELOG.md). Once that is on `main` and the tests pass, GitHub Actions publishes the image, the tag and the [release](https://github.com/maximilian1001/claudebox/releases). The middle number goes up for new features, the last one for fixes.

`python3 -m unittest discover tests` needs Linux with tmux and git. A fake `claude` is used, so no account is needed.

The pictures on this page show made-up projects and a scripted session, not real output of Claude Code. After a change of the design, `tools/screenshots/run.sh` makes them again.

## Third-party

The terminal uses JetBrains Mono, patched by [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts) 3.5.1, under the SIL Open Font License (`app/static/jetbrains-mono-nerd-OFL.txt`). Symbols it lacks come from Google's Noto fonts, under the same license (`app/static/claudebox-symbols-OFL.txt`); `tools/build-symbols.py` builds that font.

## License

[MIT](LICENSE). The bundled fonts have their own license, see above.

---

claudebox is an independent project, not affiliated with or endorsed by Anthropic. Claude Code is not part of the image. It is downloaded from Anthropic on first start.
