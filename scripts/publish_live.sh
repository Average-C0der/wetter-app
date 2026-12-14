#!/usr/bin/env bash
# Publishes a folder as the ONLY commit of the "live" branch (force push, so the
# branch never grows). Usage: scripts/publish_live.sh [folder]
# Needs GITHUB_TOKEN and GITHUB_REPOSITORY (set by GitHub Actions); for tests the
# target can be replaced with PUBLISH_REMOTE.
set -euo pipefail

folder="${1:-live}"
if [ ! -d "$folder" ]; then
  echo "Nothing to publish: folder '$folder' does not exist."
  exit 0
fi

remote="${PUBLISH_REMOTE:-https://x-access-token:${GITHUB_TOKEN:?}@github.com/${GITHUB_REPOSITORY:?}.git}"

cd "$folder"
rm -rf .git
git init -q -b live
git config user.name "wetter-bot"
git config user.email "wetter-bot@users.noreply.github.com"
git add -A
git commit -q -m "live: $(date -u +'%Y-%m-%d %H:%M') UTC"
git push -q --force "$remote" HEAD:refs/heads/live
echo "Published '$folder' to branch live."
