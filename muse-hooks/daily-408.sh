#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR="${CS408_SKILL_DIR:-$HOME/skills/cs408-muse}"
if [ ! -f "$SKILL_DIR/scripts/cs408.py" ]; then
  echo "[cs408-muse] 未找到 $SKILL_DIR/scripts/cs408.py，请先运行 install.sh" >&2
  exit 1
fi

python3 "$SKILL_DIR/scripts/cs408.py" daily --compact
