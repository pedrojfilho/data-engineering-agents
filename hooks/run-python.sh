#!/bin/sh
# Runs a data-engineering-agents hook script with Python 3.
# Guardrails must never break a session: without Python 3 the hook is skipped (exit 0).
if [ "${OS:-}" = "Windows_NT" ] && command -v py >/dev/null 2>&1; then
  exec py -3 "$@"
fi
for candidate in python3 python; do
  command -v "$candidate" >/dev/null 2>&1 || continue
  # Skips Python 2 and the Windows store aliases that only print an install message.
  "$candidate" -c "import sys; sys.exit(sys.version_info[0] != 3)" >/dev/null 2>&1 || continue
  exec "$candidate" "$@"
done
echo "data-engineering-agents: Python 3 not found, hook skipped" >&2
exit 0
