FROM debian:trixie-slim

ARG TARGETARCH=amd64
ARG NODE_VERSION=26.15.1 GO_VERSION=1.27.5 UV_VERSION=0.14.0 TTYD_VERSION=1.7.7 CADDY_VERSION=2.11.9 \
    YQ_VERSION=4.55.1 RUFF_VERSION=0.17.8 PLAYWRIGHT_VERSION=1.66.1

SHELL ["/bin/bash", "-euo", "pipefail", "-c"]
ENV LANG=C.UTF-8 PLAYWRIGHT_BROWSERS_PATH=/opt/playwright NODE_PATH=/usr/local/lib/node_modules PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl \
 && curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg -o /usr/share/keyrings/githubcli.gpg \
 && echo "deb [signed-by=/usr/share/keyrings/githubcli.gpg] https://cli.github.com/packages stable main" > /etc/apt/sources.list.d/github-cli.list \
 && curl -fsSL https://download.docker.com/linux/debian/gpg -o /usr/share/keyrings/docker.asc \
 && echo "deb [signed-by=/usr/share/keyrings/docker.asc] https://download.docker.com/linux/debian trixie stable" > /etc/apt/sources.list.d/docker.list \
 && apt-get update \
 && apt-get install -y --no-install-recommends docker-ce-cli docker-buildx-plugin docker-compose-plugin \
      7zip bash-completion bc bind9-dnsutils build-essential fd-find file gettext-base gh git git-lfs gnupg htop imagemagick iproute2 \
      iputils-ping jq less lsof make man-db mariadb-client nano netcat-openbsd openssh-client patch pkg-config poppler-utils \
      postgresql-client procps psmisc python3 python3-dev python3-pip python3-venv redis-tools ripgrep rsync shellcheck shfmt socat \
      sqlite3 strace sudo tini tmux tree unzip vim-tiny wget xz-utils zip \
 && ln -s /usr/bin/fdfind /usr/local/bin/fd \
 && rm -rf /var/lib/apt/lists/*

RUN case "$TARGETARCH" in \
      amd64) node=x64 uv=x86_64 ttyd=x86_64 \
        node_sum=382e7f8a496c242fcfa2063d23d7904cb5b0629a6cb059e26548f047511e41ae \
        go_sum=174b28eaedab04ef98bf14ee72d24122d14f66fcde618c76028b61d9f88fff91 \
        uv_sum=5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9 \
        ttyd_sum=8a217c968aba172e0dbf3f34447218dc015bc4d5e59bf51db2f2cd12b7be4f55 \
        caddy_sum=5b8cb7faf8726a2028ad96a66e54e6e81e8f361bc6175e5d22bbd997cc5177fb \
        yq_sum=6e92be74575f4a03255b0aff9f7fcba37071a26c955387d4f62ca21ed4e190e9 \
        ruff_sum=eb8f0373b712c82e328f85665d1db98ca3442c7e3a7bf6ba64bc9cbaaf94d5d5 ;; \
      arm64) node=arm64 uv=aarch64 ttyd=aarch64 \
        node_sum=47740c479c839dec174bfffccda8207540211c4d33031759fa168472f2fa6420 \
        go_sum=6646f0fca41f88090aef3ebbfc2b93a80b33c329f16f8a140302809eea0ebbdb \
        uv_sum=8c02faed8eca1fba99194a9ee56c4795ff78d894bb28559cc2898257d7a88fef \
        ttyd_sum=b38acadd89d1d396a0f5649aa52c539edbad07f4bc7348b27b4f4b7219dd4165 \
        caddy_sum=5e377cff994fc9362a6fcf695c53f226cfca3a3ef85bd3a3687cf252d6310165 \
        yq_sum=69d0349df0e6b6bcedc7261d4672c09169505fbbbce277e4a20dcec8ee7580e9 \
        ruff_sum=331d7d3e4a1c2f2faf54336f796c5b77f31befd57fab370b9eeec02b29c46e19 ;; \
      *) echo "unsupported architecture: $TARGETARCH" >&2; exit 1 ;; \
    esac; \
    cd /tmp; \
    get() { curl -fsSL --retry 3 "$1" -o "$2"; echo "$3  $2" | sha256sum -c -; }; \
    get "https://nodejs.org/dist/v$NODE_VERSION/node-v$NODE_VERSION-linux-$node.tar.xz" node.txz "$node_sum"; \
    tar -xJf node.txz -C /usr/local --strip-components=1 --no-same-owner --exclude='*.md' --exclude=LICENSE; \
    get "https://go.dev/dl/go$GO_VERSION.linux-$TARGETARCH.tar.gz" go.tgz "$go_sum"; \
    tar -xzf go.tgz -C /usr/local --no-same-owner; \
    ln -s /usr/local/go/bin/go /usr/local/go/bin/gofmt /usr/local/bin/; \
    get "https://github.com/astral-sh/uv/releases/download/$UV_VERSION/uv-$uv-unknown-linux-gnu.tar.gz" uv.tgz "$uv_sum"; \
    tar -xzf uv.tgz -C /usr/local/bin --strip-components=1 --no-same-owner; \
    get "https://github.com/tsl0922/ttyd/releases/download/$TTYD_VERSION/ttyd.$ttyd" /usr/local/bin/ttyd "$ttyd_sum"; \
    get "https://github.com/caddyserver/caddy/releases/download/v$CADDY_VERSION/caddy_${CADDY_VERSION}_linux_$TARGETARCH.tar.gz" caddy.tgz "$caddy_sum"; \
    tar -xzf caddy.tgz -C /usr/local/bin --no-same-owner caddy; \
    get "https://github.com/mikefarah/yq/releases/download/v$YQ_VERSION/yq_linux_$TARGETARCH" /usr/local/bin/yq "$yq_sum"; \
    get "https://github.com/astral-sh/ruff/releases/download/$RUFF_VERSION/ruff-$uv-unknown-linux-gnu.tar.gz" ruff.tgz "$ruff_sum"; \
    tar -xzf ruff.tgz -C /usr/local/bin --strip-components=1 --no-same-owner; \
    chmod 755 /usr/local/bin/ttyd /usr/local/bin/yq; rm -f /tmp/*.t*z

# Network storage often reports another file owner, which git refuses by default. There is only one user here.
RUN useradd -m -u 1000 -s /bin/bash dev && mkdir -p /etc/claudebox/init.d \
 && git config --system --add safe.directory '*'

# A headless browser, with fonts, to look at web pages. The folder is writable: projects may need the browser of another version.
RUN npm install -g --no-fund --no-audit "playwright@$PLAYWRIGHT_VERSION" \
 && playwright install --with-deps --only-shell chromium \
 && chown -R dev:dev /opt/playwright && rm -rf /root/.npm /var/lib/apt/lists/*

COPY image/Caddyfile image/tmux.conf /etc/claudebox/
COPY --chmod=755 image/entrypoint.sh image/run.sh image/attach.sh image/dind-launcher.sh /usr/lib/claudebox/
COPY --chmod=755 image/session-hook.py /usr/local/bin/claudebox-session-hook
COPY app /usr/lib/claudebox/app

VOLUME /home/dev
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=300s --start-interval=3s CMD curl -fsS http://127.0.0.1:8080/healthz
ENTRYPOINT ["tini", "--", "/usr/lib/claudebox/entrypoint.sh"]
