#!/usr/bin/env bash
# Run from the verified release root on a dedicated lab machine.
set -euo pipefail
project=dc25
mode=${1:-check}
if [[ $mode == smoke ]]; then
  [[ ${GITHUB_ACTIONS:-} == true && ${GITHUB_RUN_ID:-} =~ ^[0-9]+$ ]] || exit 2
  project="dc25ci${GITHUB_RUN_ID:?}"
fi
dc() {
  docker compose -p "$project" --env-file .env.production --env-file .env.lab \
    -f compose.production.yml -f compose.https.yml -f compose.aws.yml "$@"
}
case "$mode" in
  stop) dc stop; exit ;;
  start|check|smoke) ;;
  *) exit 2 ;;
esac
dc config --format json | python3 scripts/check_lab25.py
if [[ $mode == smoke ]]; then
  trap 'dc down -v' EXIT
  dc up -d --build --wait --wait-timeout 300
elif [[ $mode == start ]]; then
  dc up -d --no-build --pull never --wait --wait-timeout 300
fi
ca=$(mktemp)
trap 'rm -f "$ca"; if [[ $mode == smoke ]]; then dc down -v; fi' EXIT
dc exec -T gateway cat /data/caddy/pki/authorities/local/root.crt > "$ca"
for endpoint in health ready; do
  curl -4fsS --max-time 10 --cacert "$ca" "https://localhost:8443/$endpoint"
  echo
done
echo 'PASS TC25 HTTPS and readiness'
if [[ $mode == smoke && ${DRILL26:-no} == yes ]]; then
  source scripts/rollback26.sh
fi
