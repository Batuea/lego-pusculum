set -eu
py=${PYTHON:-python3}
if [ -z "${PYTHON:-}" ] && [ -x /opt/homebrew/bin/python3 ]; then py=/opt/homebrew/bin/python3; fi
if [ "${1:-}" = test ]; then
  "$py" -B -m unittest discover -s pipeline
else
  "$py" -B pipeline/build.py
fi
