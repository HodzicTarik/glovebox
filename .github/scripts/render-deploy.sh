#!/usr/bin/env bash
# Deploy one commit to one service on Render, and wait until it is live.
#
#   render-deploy.sh SERVICE_ID COMMIT
#
# RENDER_API_KEY has to be set. The script never prints it.
set -euo pipefail

SECONDS_BETWEEN_CHECKS=10
# Together 20 minutes.
MAX_CHECKS=120

service_id=${1:?the ID of the service is missing}
commit=${2:?the commit is missing}
: "${RENDER_API_KEY:?is not set}"

deploys_url="https://api.render.com/v1/services/$service_id/deploys"
answer=$(mktemp)
trap 'rm -f "$answer"' EXIT

fail() {
  echo "$1" >&2
  exit 1
}

# Save the answer of Render in the file. After an error such as 401, show it and stop.
call() {
  : >"$answer"
  curl --silent --show-error --fail-with-body --max-time 30 --output "$answer" \
    --header "Authorization: Bearer $RENDER_API_KEY" "$@" ||
    fail "Render's answer: $(cat "$answer")"
}

call --json "{\"commitId\": \"$commit\"}" "$deploys_url"
# Without an ID, Render has only put the deploy in its queue, and nobody can ask for
# its state.
deploy_id=$(jq --raw-output '.id // empty' "$answer") || deploy_id=""
if [[ -z $deploy_id ]]; then
  fail "Another deploy of this service is running. Run this job again when it is finished."
fi
echo "Started the deploy $deploy_id of the commit $commit."

last_state=""
for ((check = 1; check <= MAX_CHECKS; check++)); do
  sleep "$SECONDS_BETWEEN_CHECKS"
  # Asking again does no harm, so a short problem of Render doesn't end the job.
  call --retry 5 --retry-connrefused "$deploys_url/$deploy_id"
  state=$(jq --raw-output '.status' "$answer")
  if [[ $state != "$last_state" ]]; then
    echo "$state"
    last_state=$state
  fi
  case $state in
    live)
      exit 0
      ;;
    build_failed | update_failed | pre_deploy_failed | canceled | deactivated)
      fail "The deploy has failed. The reason is in Render's dashboard."
      ;;
  esac
done
fail "The deploy isn't live after 20 minutes. Its last state is $last_state."
