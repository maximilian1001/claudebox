# claudebox

Run several [Claude Code](https://code.claude.com/docs) sessions in one container and use them from a phone or any browser.

- Start parallel chats with one tap. Closing the browser does not stop them.
- Full terminal, plus a message box and a key bar (Esc, Tab, arrows, Ctrl+C) for phones
- Copy view with selectable text and complete links, even when the terminal breaks them
- [Remote Control](https://code.claude.com/docs/en/remote-control) per chat, or per project so that you can start new chats from the Claude app
- Optional Git worktree per chat, so parallel chats do not collide
- Chats are resumed after a container restart
- Works on phones and as a two-column view on desktop screens
- Optional Docker for the sessions, through a separate Docker-in-Docker container
- Tools included: git, gh, the Docker CLI with Buildx and Compose, Python with uv and ruff, Node.js, Go, build tools, ripgrep, jq, yq, shellcheck, ImageMagick, PDF tools, clients for SQLite, PostgreSQL, MariaDB and Redis, and more
- A headless Chromium with Playwright, for example `playwright screenshot --full-page https://example.com page.png`

claudebox is an independent project, not affiliated with or endorsed by Anthropic. Claude Code is not part of the image. It is downloaded from Anthropic on first start.

## Quick start

```sh
docker build -t claudebox .
docker run -d --name claudebox -p 127.0.0.1:8080:8080 -v claudebox-home:/home/dev \
  -e CLAUDEBOX_PASSWORD='a long random password' claudebox
```

1. Open http://localhost:8080 and sign in.
2. Start a chat. Claude Code asks you to sign in once. Choose the Claude account with subscription: Remote Control does not work with a Console account (API billing).
3. For private repositories, open a plain terminal and run `gh auth login`, then `gh auth setup-git`.

More setups are in [`examples/`](examples).

## Security

Whoever can open claudebox has a shell with everything the container can reach. Use HTTPS, and put your own sign-in in front if it is reachable from the internet. The Claude and GitHub logins are stored in the home volume, so treat it and its backups as secret.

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

`python3 -m unittest discover tests` needs Linux with tmux and git. A fake `claude` is used, so no account is needed.

## Third-party

The terminal uses JetBrains Mono, patched by [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts) 3.5.1, under the SIL Open Font License (`app/static/jetbrains-mono-nerd-OFL.txt`). Symbols it lacks come from Google's Noto fonts, under the same license (`app/static/claudebox-symbols-OFL.txt`); `tools/build-symbols.py` builds that font.
