#!/bin/sh
# Start Apache and, as the container's main process, the launcher of the sessions.
set -e

mkdir -p /home/app/run/logs
# A killed container leaves these behind
rm -f /home/app/run/apache.pid
: > /home/app/run/sessions.txt

# The page opens on the splash screen, in the colors that the container's settings ask for
python -m protomantis.app.ui.splash www/index.html /home/app/run/index.html

apache2 -f /app/docker/apache.conf
exec python /app/docker/launcher.py /app/docker/launcher.json
