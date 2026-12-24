#!/usr/bin/env bash
# Commit the files of one finished job to the study branch. TOKEN is the workflow's own short-lived token.
set -euo pipefail
branch=claude/everyday-danger-repair
test "$GITHUB_REF" = "refs/heads/$branch"
python -m scripts.everyday_danger.worker collect "$OUTPUT_DIR"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git add -- data/exploratory/everyday_danger
git diff --cached --quiet && exit 0
git commit --quiet -m "Record exploratory everyday danger job $LABEL, run $GITHUB_RUN_ID"
remote="https://x-access-token:${TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
for i in 1 2 3 4 5 6; do
  if git pull --quiet --rebase "$remote" "$branch" && git push --quiet "$remote" "HEAD:refs/heads/$branch"; then exit 0; fi
  sleep $((i * 3))
done
exit 1
