#!/usr/bin/env bash
# Commit the files of one finished job to the study branch. TOKEN is the workflow's own short-lived token.
# The checkout holds one commit without its history. `git pull` would bring the whole history of the branch when the branch has moved on (over a
# gigabyte, six minutes in two jobs), so only the newest commit is fetched and the job's files go on top of it. A job only adds files.
set -euo pipefail
branch=claude/project-thread-ibj45x
test "$GITHUB_REF" = "refs/heads/$branch"
python -m scripts.barrier_next_step.worker collect "$OUTPUT_DIR"
export GIT_AUTHOR_NAME="github-actions[bot]" GIT_AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
git add -- data/exploratory/barrier_next_step
git diff --cached --quiet && exit 0
work=$(mktemp -d)
git diff --cached --name-only --no-renames --diff-filter=AM -z | xargs -0 git ls-files --stage -- > "$work/files"
remote=${SAVE_TO:-"https://x-access-token:${TOKEN}@github.com/${GITHUB_REPOSITORY}.git"}
export GIT_INDEX_FILE="$work/index"
for i in 1 2 3 4 5 6; do
  if timeout 60 git fetch --quiet --no-tags --depth=1 --filter=blob:none origin "$branch"; then
    tip=$(git rev-parse FETCH_HEAD)
    rm -f "$GIT_INDEX_FILE"
    git read-tree "$tip"
    git update-index --index-info < "$work/files"
    commit=$(git commit-tree "$(git write-tree --missing-ok)" -p "$tip" -m "Record exploratory barrier next step job $LABEL, run $GITHUB_RUN_ID")
    if timeout 90 git push --quiet --no-thin "$remote" "$commit:refs/heads/$branch"; then exit 0; fi
  fi
  sleep $((i * 3))
done
exit 1
