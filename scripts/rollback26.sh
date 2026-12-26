# Sourced by the GitHub-only disposable smoke test after HTTPS succeeds.
set -euo pipefail
[[ $project == "dc25ci$GITHUB_RUN_ID" && $GITHUB_ACTIONS == true ]]
previous=$(git rev-parse HEAD^1)
candidate=$(git rev-parse HEAD)
previous_dir=$(mktemp -d)
git archive "$previous" backend | tar -x -C "$previous_dir"
docker build --target aws -t "dc26:$previous" "$previous_dir/backend"
printf 'services:\n  backend:\n    image: dc26:%s\n' "$previous" > "$previous_dir/blue.yml"
blue() {
  dc -f "$previous_dir/blue.yml" up -d --no-build --pull never --no-deps --wait --wait-timeout 120 backend
}
probe() {
  curl -4sS --max-time 15 --cacert "$ca" -o /dev/null -w '%{http_code}' https://localhost:8443/ready
}
revision() {
  dc exec -T db psql -U docclassify -d docclassify -Atc 'SELECT version_num FROM alembic_version'
}
schema=$(revision)
[[ $schema == 0020 ]]
blue
[[ $(probe) == 200 && $(revision) == "$schema" ]]
dc up -d --no-build --pull never --no-deps --wait backend
[[ $(probe) == 200 ]]
[[ $(docker inspect -f '{{.Config.Image}}' "$(dc ps -q backend)") != "dc26:$previous" ]]
started=$SECONDS
dc stop db
code=$(probe)
[[ $code == 503 ]]
echo "TC26.3 rejected=$candidate readiness=$code promoted=false"
dc up -d --wait db
[[ $(revision) == "$schema" ]]
blue
[[ $(probe) == 200 && $(revision) == "$schema" ]]
[[ $(docker inspect -f '{{.Config.Image}}' "$(dc ps -q backend)") == "dc26:$previous" ]]
echo "PASS TC26.3 rollback=$previous schema=$schema readiness=200 elapsed_s=$((SECONDS-started))"
