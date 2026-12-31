#!/usr/bin/env bash
# Each job builds its own helper before this step. Never import a CI artifact.
set -euo pipefail
[[ $# = 1 ]] || exit 2
extra=()
case "$1" in
    x11|wayland)
        workflow=semantic
        profile=linux-actions
        folder=semantic
        ;;
    buttons|refusal)
        test "${APPROVE_LOCAL_BUTTONS:-}" = true
        workflow=visual
        profile=linux-visual
        folder=buttons
        ;;
    full|sway)
        test "${APPROVE_LOCAL_BUTTONS:-}" = true
        test "${APPROVE_LOCAL_ACTIONS:-}" = true
        workflow=visual
        profile=linux-visual
        folder=full
        ;;
    *) exit 2 ;;
esac
cd "$(dirname "$0")/../../../.."
test "$RUNNER_ENVIRONMENT" = github-hosted
test "$GITHUB_EVENT_NAME" = workflow_dispatch
test "$GITHUB_REPOSITORY_ID" = 1492908369
test "$GITHUB_ACTOR_ID" = 6157210
test "$GITHUB_TRIGGERING_ACTOR" = wjhuang88
test "$GITHUB_WORKFLOW_REF" = "wjhuang88/talos-plugins/.github/workflows/qualify-computer-$workflow.yml@refs/heads/main"
test "$GITHUB_WORKFLOW_SHA" = "$SOURCE"
test "$GITHUB_REF" = refs/heads/main
test "$GITHUB_REF_PROTECTED" = true
test "$GITHUB_SHA" = "$SOURCE"
test "$(git rev-parse HEAD)" = "$SOURCE"
status=$(git status --porcelain)
test -z "$status"
test "$(uname -m)-unknown-linux-musl" = "$COMPUTER_TARGET"
helper="$PWD/computer/target/$COMPUTER_TARGET/release/talos-computer-helper"
receipt="target/$folder/$COMPUTER_TARGET.json"
if [[ $1 == buttons || $folder == full ]]; then
    for script in qualify_computer_actions qualify_computer_buttons test_computer_fixture; do
        extra+=(-v "$PWD/scripts/$script.py:/scripts/$script.py:ro")
    done
fi
check_helper() {
    local digest
    test -x "$helper" && test ! -L "$helper" || return 1
    digest=$(sha256sum "$helper" | cut -d ' ' -f 1)
    [[ $digest =~ ^[0-9a-f]{64}$ ]]
    jq -e --arg source "$SOURCE" --arg target "$COMPUTER_TARGET" \
      --arg run "$GITHUB_RUN_ID" --arg attempt "$GITHUB_RUN_ATTEMPT" \
      --arg digest "$digest" --arg profile "$profile" \
      '.feature == $profile and .source == $source and .target == $target and
       .run == $run and .attempt == $attempt and .helper_sha256 == $digest' "$receipt"
}
check_helper
# Mount only the locally built helper and the required checking scripts.
scratch=$(mktemp -d)
cleanup() {
    local status=$? id
    # The client may time out before --rm takes effect on the daemon.
    if [[ $status != 0 && -f "$scratch/cid" ]]; then
        id=$(<"$scratch/cid")
        if [[ $id =~ ^[0-9a-f]{64}$ ]]; then
            timeout -k 2 10 docker rm -f "$id" >/dev/null 2>&1 || true
        fi
    fi
    rm -f -- "$scratch/cid"
    rmdir -- "$scratch"
}
trap cleanup EXIT
timeout -k 5 240 docker run --cidfile "$scratch/cid" --rm --pull=never --network none --read-only \
    --cap-drop ALL --security-opt no-new-privileges --pids-limit 256 --ulimit core=0 \
    --tmpfs /tmp:rw,nosuid,nodev,noexec,mode=1777 \
    --tmpfs /run:rw,nosuid,nodev,noexec,mode=1777 \
    -v "$helper:/helper:ro" \
    -v "$PWD/scripts/check_computer_session.py:/scripts/check_computer_session.py:ro" \
    -v "$PWD/scripts/check_computer_notices.py:/scripts/check_computer_notices.py:ro" \
    -v "$PWD/scripts/check_language_set.py:/scripts/check_language_set.py:ro" \
    "${extra[@]}" desktop:local "$1"
check_helper
git diff --exit-code HEAD --
