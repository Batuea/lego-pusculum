#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
py=${PYTHON:-python3}
if [ -z "${PYTHON:-}" ] && [ -x /opt/homebrew/bin/python3 ]; then
  py=/opt/homebrew/bin/python3
fi

case "${1:-build}" in
  build) exec "$py" -B pipeline/build.py ;;
  test) exec "$py" -B -m unittest discover -s pipeline ;;
  publish) exec "$py" -B ../../publish.py ;;
  preview) exec "$py" -B ../../publish.py --preview ;;
  *) echo "Unknown pipeline command: $1" >&2; exit 2 ;;
esac
