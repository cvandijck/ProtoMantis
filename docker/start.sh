#!/bin/sh
# Start the launcher of the sessions, as the container's main process, and Apache.
set -e

mkdir -p /home/app/run/logs
# A killed container leaves these behind
rm -f /home/app/run/apache.pid
: > /home/app/run/sessions.txt

# The page opens on the splash screen, in the colors that the container's settings ask for
python -m protomantis.app.ui.splash www/index.html /home/app/run/index.html

# Apache waits for the launcher: a page that gets no session stays on the splash screen
(
    until curl --silent --output /dev/null http://127.0.0.1:9000; do sleep 0.1; done
    exec apache2 -f /app/docker/apache.conf
) &
exec python /app/docker/launcher.py /app/docker/launcher.json
