#!/usr/bin/env bash
# Wait for a render run, then pull its output branches into runs/<name>/.
#   bash tools/fetch-run.sh <run_id> <name> [out|final]
set -u
GH="$HOME/tools/gh/bin/gh.exe"; REPO=Neuroleri/epulse-one-film
ID=$1; NAME=$2; KIND=${3:-out}
cd "$(dirname "$0")/.."
"$GH" run watch "$ID" --repo $REPO --interval 60 >/dev/null 2>&1
"$GH" run view "$ID" --repo $REPO --json conclusion,jobs --jq '.conclusion, (.jobs[] | .name + " " + .conclusion)'
"$GH" run view "$ID" --repo $REPO --log 2>/dev/null | grep -oE "RENDERED frame [0-9]+ in [0-9.]+ s|Traceback.*|Error.*" | sort -u | head -40
mkdir -p "runs/$NAME"
H="credential.helper=!$GH auth git-credential"
for ref in $(git -c credential.helper= -c "$H" ls-remote origin "refs/heads/$KIND/$ID*" | awk '{print $2}'); do
  git -c credential.helper= -c "$H" fetch -q --depth 1 origin "$ref" && git archive FETCH_HEAD | tar -x -C "runs/$NAME"
done
ls -la "runs/$NAME"
