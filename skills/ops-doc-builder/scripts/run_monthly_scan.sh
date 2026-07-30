#!/bin/zsh
# Chay quet So tay van hanh hang thang, ghi log, thong bao khi co viec can lam.
# Duoc goi boi launchd (hoac cron/Task Scheduler tuong duong) — xem references/scan-setup.md.

# Tu nhan dien thu muc cua chinh no, khong hardcode noi cai dat — moi agent (Claude Code,
# Codex, ...) co the dat skill o mot duong dan khac nhau.
SCRIPT_DIR="$(cd "$(dirname "${0:A}")" && pwd)"
SKILL_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

LOG_DIR="${OPS_DOC_LOG_DIR:-$HOME/.ops-doc-builder/logs}"
LOG="$LOG_DIR/scan.log"
JSON_OUT="$LOG_DIR/scan-latest.json"

mkdir -p "$LOG_DIR"

# Nap bien moi truong (CONFLUENCE_BASE_URL, CONFLUENCE_BASIC_AUTH, CONFLUENCE_PAT,
# JIRA_BASE_URL, JIRA_API_TOKEN). launchd khong tu doc shell rc file, nen dung mot trong hai
# cach: (a) dat truc tiep trong khoi EnvironmentVariables cua file .plist (khuyen nghi), hoac
# (b) tro OPS_DOC_ENV_FILE toi mot tep .env local nam ngoai thu muc skill.
if [ -n "$OPS_DOC_ENV_FILE" ] && [ -f "$OPS_DOC_ENV_FILE" ]; then
  source "$OPS_DOC_ENV_FILE" >/dev/null 2>&1
fi

STAMP=$(date "+%Y-%m-%d %H:%M")
echo "" >> "$LOG"
echo "===== Quet luc $STAMP =====" >> "$LOG"

# Chay o che do van ban cho log, va che do JSON cho may doc tiep
/usr/bin/env python3 "$SKILL_DIR/scripts/scan_handbook.py" >> "$LOG" 2>&1
CODE=$?

/usr/bin/env python3 "$SKILL_DIR/scripts/scan_handbook.py" --json > "$JSON_OUT" 2>/dev/null

case $CODE in
  0)
    echo "Ket qua: khong co viec gi can lam." >> "$LOG"
    ;;
  2)
    N=$(/usr/bin/env python3 -c "
import json,sys
try: print(len(json.load(open('$JSON_OUT'))['items']))
except Exception: print('?')
" 2>/dev/null)
    echo "Ket qua: co $N trang can xu ly." >> "$LOG"
    # Thong bao tren man hinh (chi bao khi co viec, tranh gay nhieu). osascript chi co tren macOS;
    # tren he dieu hanh khac, bo qua thong bao va chi dua vao tep log.
    if command -v osascript >/dev/null 2>&1; then
      osascript -e "display notification \"Co $N trang can xu ly. Xem $LOG\" with title \"So tay van hanh - quet hang thang\"" 2>/dev/null
    fi
    ;;
  *)
    echo "Ket qua: script loi (ma $CODE). Thuong la chua bat mang can thiet hoac token het han." >> "$LOG"
    if command -v osascript >/dev/null 2>&1; then
      osascript -e "display notification \"Quet that bai (ma $CODE). Xem $LOG\" with title \"So tay van hanh - quet hang thang\"" 2>/dev/null
    fi
    ;;
esac

exit 0
