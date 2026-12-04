#!/usr/bin/env bash
#
# Wrapper for cp1252_to_utf8.py (suitable for a Pentaho Shell job entry).
#
# Usage:
#   run_cp1252_to_utf8.sh <input-file> [extra args passed to the python script]
#
# Examples:
#   run_cp1252_to_utf8.sh data.txt                    # writes data.utf8.txt
#   run_cp1252_to_utf8.sh data.txt --in-place         # overwrites data.txt
#   run_cp1252_to_utf8.sh data.txt -o clean.txt --mode cp1252
#
# Environment overrides (optional):
#   PYTHON_BIN    python interpreter to use (default: python3, then python)
#   CONVERTER_PY  path to cp1252_to_utf8.py (default: same folder as this script)
#
# Exit codes:
#   0  success
#   2  bad usage
#   3  input file not found / not readable
#   4  python interpreter or converter script not found
#   *  anything else is the exit code returned by the python script

set -euo pipefail

log() { printf '%s [cp1252_to_utf8] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"; }
die() { local code=$1; shift; log "ERROR: $*" >&2; exit "$code"; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONVERTER_PY="${CONVERTER_PY:-$SCRIPT_DIR/cp1252_to_utf8.py}"

if [[ $# -lt 1 || "$1" == "-h" || "$1" == "--help" ]]; then
    sed -n '3,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2
    exit 2
fi

INPUT="$1"
shift

# Pick a python interpreter.
if [[ -n "${PYTHON_BIN:-}" ]]; then
    PY="$PYTHON_BIN"
elif command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    die 4 "no python interpreter found (set PYTHON_BIN)"
fi

command -v "$PY" >/dev/null 2>&1 || die 4 "python interpreter not executable: $PY"
[[ -f "$CONVERTER_PY" ]] || die 4 "converter script not found: $CONVERTER_PY"
[[ -f "$INPUT" && -r "$INPUT" ]] || die 3 "input file not found or not readable: $INPUT"

log "start: file='$INPUT' python='$PY' args='$*'"

rc=0
"$PY" "$CONVERTER_PY" "$INPUT" "$@" || rc=$?

if [[ $rc -ne 0 ]]; then
    die "$rc" "python script failed with exit code $rc"
fi

log "done"
