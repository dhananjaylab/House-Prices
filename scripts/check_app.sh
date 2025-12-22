#!/usr/bin/env bash
set -e

# start app in background
python app.py &
PID=$!
# wait briefly for server to start
sleep 2

HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:5050 || true)

kill $PID 2>/dev/null || true
wait $PID 2>/dev/null || true

echo "HTTP response code for / : $HTTP_CODE"
if [ "$HTTP_CODE" = "200" ]; then
  echo "Success: app responded with 200 OK."
  exit 0
else
  echo "Warning: app did not return 200. Check logs above for errors."
  exit 2
fi
