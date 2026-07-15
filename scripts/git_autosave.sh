#!/bin/zsh
# ─────────────────────────────────────────────────────────────
# Автосохранение рабочей папки ЭКОГРАД на GitHub.
# Запускается по расписанию через launchd (com.ecograd.gitautosave).
# Рабочая копия, которую реально запускает launchd, лежит здесь:
#   ~/Library/Application Support/ecograd/git_autosave.sh
# Реальные файлы проекта — в ~/Projects/eco (вне защищённого Desktop);
# на Рабочем столе — ярлык eco → ~/Projects/eco. Так launchd не упирается в TCC.
# Логи: ~/Library/Logs/ecograd-autosave.log
# ─────────────────────────────────────────────────────────────
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin:/opt/homebrew/bin"

REPO="/Users/mac/Projects/eco"
LOG="$HOME/Library/Logs/ecograd-autosave.log"
BRANCH="main"
ts() { date '+%F %T'; }

cd "$REPO" 2>/dev/null || {
  echo "$(ts) — ✗ нет доступа к $REPO (нужен Full Disk Access для /bin/zsh)" >> "$LOG"
  exit 1
}

# Проверяем, что git действительно видит репозиторий (а не заблокирован macOS)
STATUS="$(git status --porcelain 2>>"$LOG")"
if [ $? -ne 0 ]; then
  echo "$(ts) — ✗ git не может прочитать репозиторий (нужен Full Disk Access)" >> "$LOG"
  exit 1
fi

if [ -z "$STATUS" ]; then
  echo "$(ts) — нет изменений" >> "$LOG"
  exit 0
fi

git add -A >> "$LOG" 2>&1
git commit -q -m "auto: сохранение $(date '+%F %H:%M')" >> "$LOG" 2>&1
if GIT_TERMINAL_PROMPT=0 git push -q origin "$BRANCH" >> "$LOG" 2>&1; then
  echo "$(ts) — ✓ сохранено на GitHub" >> "$LOG"
else
  echo "$(ts) — ✗ ОШИБКА пуша (сеть или авторизация)" >> "$LOG"
  exit 1
fi
