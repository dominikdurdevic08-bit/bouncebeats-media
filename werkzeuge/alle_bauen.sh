#!/usr/bin/env bash
# Baut alle Songs aus songs/*.json nach ausgabe/<slug>.mp4 (4 parallel).
# Nutzung:  ./alle_bauen.sh            (alle)
#           ./alle_bauen.sh songs/fuer-elise.json songs/bergkoenig.json   (nur diese)
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p ausgabe
if [ $# -gt 0 ]; then files=("$@"); else files=(songs/*.json); fi
printf '%s\n' "${files[@]}" | xargs -P "${JOBS:-4}" -I{} sh -c \
  'n=$(basename {} .json); python3 bounce_gen.py {} ausgabe/$n.mp4 && echo "fertig: ausgabe/$n.mp4"'
