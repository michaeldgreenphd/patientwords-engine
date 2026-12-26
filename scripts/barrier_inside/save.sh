#!/usr/bin/env bash
# Commit finished files of one barrier_inside job directly to gemini/barrier-inside.
# Uses a shallow blobless fetch so pushing results never pulls the full repo history.
set -euo pipefail
branch=gemini/barrier-inside
test "$GITHUB_REF" = "refs/heads/$branch"
python -m scripts.barrier_inside.worker collect "$OUTPUT_DIR"
export GIT_AUTHOR_NAME="github-actions[bot]" GIT_AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
git add -- data/exploratory/barrier_inside/raw data/exploratory/barrier_inside/status
git diff --cached --quiet && exit 0
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git diff --cached --name-only --no-renames --diff-filter=AM -z | xargs -0 git ls-files --stage -- > "$work/files"
remote=${SAVE_TO:-"https://x-access-token:${TOKEN}@github.com/${GITHUB_REPOSITORY}.git"}
export GIT_INDEX_FILE="$work/index"
for i in 1 2 3 4 5 6; do
  if timeout 60 git fetch --quiet --no-tags --depth=1 --filter=blob:none origin "$branch"; then
    tip=$(git rev-parse FETCH_HEAD)
    rm -f "$GIT_INDEX_FILE"
    git read-tree "$tip"
    git update-index --index-info < "$work/files"
    commit=$(git commit-tree "$(git write-tree --missing-ok)" -p "$tip" -m "Record barrier-inside job $LABEL, run $GITHUB_RUN_ID")
    if timeout 90 git push --quiet --no-thin "$remote" "$commit:refs/heads/$branch"; then exit 0; fi
  fi
  sleep $((i * 3))
done
exit 1
