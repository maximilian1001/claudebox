#!/bin/bash
# Makes the pictures in docs/ from a throwaway container with made-up content. Usage: tools/screenshots/run.sh [image]
set -euo pipefail
cd "$(dirname "$0")/../.."
image="${1:-claudebox}" name=claudebox-screenshots
trap 'docker rm -fv $name >/dev/null 2>&1' EXIT
docker run -d --name $name --hostname claudebox --memory 3g -e CLAUDEBOX_AUTH=none -e CLAUDEBOX_CLAUDE_BIN=/opt/demo/claude \
  -v "$PWD/tools/screenshots:/opt/demo:ro" -v "$PWD/app:/usr/lib/claudebox/app:ro" "$image" >/dev/null
docker exec $name bash -c 'export DEBIAN_FRONTEND=noninteractive; apt-get update -q && apt-get install -y -q --no-install-recommends fonts-roboto-unhinted webp' >/dev/null
until docker exec $name curl -fsS http://127.0.0.1:8080/healthz >/dev/null 2>&1; do sleep 1; done
docker exec -u dev -e HOME=/home/dev $name node /opt/demo/shots.js
docker exec -u dev $name bash -c 'cd /tmp/shots; for f in hero chat new copy; do for s in light dark; do cwebp -quiet -q 86 -alpha_q 90 $f-$s.png -o $f-$s.webp; done; done'
mkdir -p docs
for f in hero chat new copy; do for s in light dark; do docker cp -q "$name:/tmp/shots/$f-$s.webp" docs/; done; done
