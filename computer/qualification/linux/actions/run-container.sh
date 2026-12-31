#!/usr/bin/env bash
# Each job builds its own helper before this step. Never import a CI artifact.
set -euo pipefail
[[ $# = 1 && ( $1 == x11 || $1 == wayland ) ]] || exit 2
cd "$(dirname "$0")/../../../.."
test "$RUNNER_ENVIRONMENT" = github-hosted
test "$GITHUB_EVENT_NAME" = workflow_dispatch
test "$GITHUB_REPOSITORY_ID" = 1492908369
test "$GITHUB_ACTOR_ID" = 6157210
test "$GITHUB_TRIGGERING_ACTOR" = wjhuang88
test "$GITHUB_WORKFLOW_REF" = "wjhuang88/talos-plugins/.github/workflows/qualify-computer-semantic.yml@refs/heads/main"
test "$GITHUB_WORKFLOW_SHA" = "$SOURCE"
test "$GITHUB_REF" = refs/heads/main
test "$GITHUB_REF_PROTECTED" = true
test "$GITHUB_SHA" = "$SOURCE"
test "$(git rev-parse HEAD)" = "$SOURCE"
test -z "$(git status --porcelain)"
test "$(uname -m)-unknown-linux-musl" = "$COMPUTER_TARGET"
helper="$PWD/computer/target/$COMPUTER_TARGET/release/talos-computer-helper"
receipt="target/semantic/$COMPUTER_TARGET.json"
check_helper() {
    test -x "$helper" && test ! -L "$helper" || return 1
    jq -e --arg source "$SOURCE" --arg target "$COMPUTER_TARGET" \
      --arg run "$GITHUB_RUN_ID" --arg attempt "$GITHUB_RUN_ATTEMPT" \
      --arg digest "$(sha256sum "$helper" | cut -d ' ' -f 1)" \
      '.feature == "linux-actions" and .source == $source and .target == $target and
       .run == $run and .attempt == $attempt and .helper_sha256 == $digest' "$receipt"
}
check_helper
# Only a private helper and three protocol utilities are mounted.
timeout -k 5 240 docker run --rm --pull=never --network none --read-only \
    --cap-drop ALL --security-opt no-new-privileges --pids-limit 256 \
    --tmpfs /tmp:rw,nosuid,nodev,noexec,mode=1777 \
    --tmpfs /run:rw,nosuid,nodev,noexec,mode=700,uid=65534,gid=65534 \
    -v "$helper:/helper:ro" \
    -v "$PWD/scripts/check_computer_session.py:/scripts/check_computer_session.py:ro" \
    -v "$PWD/scripts/check_computer_notices.py:/scripts/check_computer_notices.py:ro" \
    -v "$PWD/scripts/check_language_set.py:/scripts/check_language_set.py:ro" \
    desktop:local "$1"
check_helper
git diff --exit-code HEAD --
