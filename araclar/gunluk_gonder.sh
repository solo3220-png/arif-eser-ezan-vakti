#!/usr/bin/env bash
# Derleme hata verirse günlüğü "ci-gunluk-<iş>" dalına yazar, böylece hatanın sebebi uzaktan okunabilir.
IS="$1"
D="$RUNNER_TEMP/gunluk_$IS"
rm -rf "$D" && mkdir -p "$D" && cd "$D" || exit 0
git init -q
if [ -f "$RUNNER_TEMP/derleme.log" ]; then tail -c 300000 "$RUNNER_TEMP/derleme.log" > derleme.log; else echo "günlük yok" > derleme.log; fi
git add derleme.log
git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -qm "Derleme günlüğü: $IS"
git push -qf "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" "HEAD:refs/heads/ci-gunluk-$IS" || true
