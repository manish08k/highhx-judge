#!/bin/bash
set -e
cd "$(dirname "$0")"
export API_PORT=${UI_PORT:-13027}
if [[ "${1:-}" == '--trusted-local' ]]; then export HIGHHX_TRUSTED_LOCAL=1; fi
python3 - <<'PY'
import os,socket,sys
s=socket.socket()
try:s.bind(('127.0.0.1',int(os.environ['API_PORT'])))
except OSError:sys.exit('Port occupied. Try UI_PORT=13027 bash start.sh')
finally:s.close()
PY
if [[ ! -f frontend/public-build/index.html ]]; then
    echo "Build the frontend first: cd frontend && npm ci --include=dev && npm run build"
    exit 1
fi
echo "Practice: http://127.0.0.1:$API_PORT/"
echo "Developer: http://127.0.0.1:$API_PORT/developer/"
exec python3 server.py
