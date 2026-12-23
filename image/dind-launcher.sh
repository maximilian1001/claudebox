#!/bin/bash
# Docker Swarm cannot run privileged services. This small service starts a privileged Docker-in-Docker container on
# its node, watches it and stops it again. Needs the Docker socket of the host. Settings: DIND_* below.
set -uo pipefail
name="${DIND_NAME:-claudebox-dind}"
network="${DIND_NETWORK:?attachable overlay network shared with claudebox}"
home="${DIND_HOME:?host path that is mounted as /home/dev in claudebox}"
certs="${DIND_CERTS:?host path for the TLS client certificates, mounted at DOCKER_CERT_PATH in claudebox}"
image="${DIND_IMAGE:-docker:29-dind}"
limit="${DIND_PRUNE_AT_PERCENT:-80}"

docker rm -f "$name" >/dev/null 2>&1
trap 'docker stop -t 20 "$name" >/dev/null; exit 0' TERM INT
# shellcheck disable=SC2086  # DIND_ARGS holds several dockerd arguments
docker run -d --rm --privileged --name "$name" --network "$network" --network-alias docker \
  --memory "${DIND_MEMORY:-3g}" --log-opt max-size=10m --log-opt max-file=3 \
  -v "${DIND_VOLUME:-claudebox-dind}:/var/lib/docker" -v "$home:/home/dev" -v "$certs:/certs/client" \
  "$image" ${DIND_ARGS:-} || exit 1
echo "started $name ($image)"

while [ "$(docker inspect -f '{{.State.Running}}' "$name" 2>/dev/null)" = true ]; do
  used=$(docker exec "$name" df -P /var/lib/docker 2>/dev/null | awk 'NR == 2 { print $5 + 0 }')
  if [ "${used:-0}" -ge "$limit" ]; then
    echo "disk ${used}% full, removing unused images and build cache"
    docker exec "$name" docker system prune -af 2>&1 | tail -n 1
  fi
  sleep 60 & wait $!
done
echo "$name is gone" >&2
exit 1
