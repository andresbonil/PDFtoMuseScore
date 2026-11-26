#!/bin/bash
# Reruns the OMR benchmark. Unchanged (item, candidate) pairs come from cache.
#   bench/run.sh                     run everything, compare with saved baseline
#   bench/run.sh --save-baseline     ...and store this run as the new baseline
#   bench/run.sh --candidates homr_raw,audiveris_clean --items maple_leaf   (writes results-partial.*)
#   bench/run.sh --test              run the metric unit tests only
# See bench/harness/run.py --help for all options.
set -euo pipefail
B="$(cd "$(dirname "$0")" && pwd)"
PY="$B/envs/bench/bin/python"
if [ ! -x "$PY" ]; then
  # one-time setup of the bench environment (bundled uv, cache kept under bench/)
  P="$B/.."
  export UV_CACHE_DIR="$B/.uv-cache" UV_NO_CONFIG=1
  UV="$P/build/tools/uv-dl/uv-aarch64-apple-darwin/uv"
  "$UV" venv --python "$(ls -d "$P"/build/tools/python/cpython-3.12.*-macos-aarch64-none | head -1)/bin/python3" "$B/envs/bench"
  "$UV" pip install --python "$PY" -r "$B/requirements.txt"
fi
if [ "${1:-}" = "--test" ]; then
  exec "$PY" -m pytest -q -p no:cacheprovider --basetemp="$B/cache/pytest" "$B/harness/tests"
fi
exec "$PY" "$B/harness/run.py" "$@"
