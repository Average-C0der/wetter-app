#!/usr/bin/env bash
# Publishes a folder (plus the website, widget script and evaluation) as the ONLY commit of
# the "live" branch (force push, so the branch never grows). GitHub Pages serves that branch. Usage: scripts/publish_live.sh [folder]
# Needs GITHUB_TOKEN and GITHUB_REPOSITORY (set by GitHub Actions); for tests the
# target can be replaced with PUBLISH_REMOTE.
set -euo pipefail

folder="${1:-live}"
if [ ! -d "$folder" ]; then
  echo "Nothing to publish: folder '$folder' does not exist."
  exit 0
fi

# Put the website, the widget script and the latest evaluation next to the weather files.
# Run from the repository root (GitHub Actions does).
site_dir="${SITE_DIR:-site}"
widget_file="${WIDGET_FILE:-widget/Wetter.js}"
evaluation_file="${EVALUATION_FILE:-data/evaluation/latest.json}"
[ -d "$site_dir" ] && cp -R "$site_dir"/. "$folder"/
[ -f "$widget_file" ] && cp "$widget_file" "$folder/Wetter.js"
[ -f "$evaluation_file" ] && cp "$evaluation_file" "$folder/evaluation.json"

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
