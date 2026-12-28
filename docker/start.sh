#!/bin/sh
# Start Apache and, as the container's main process, the launcher of the sessions.
set -e

mkdir -p /home/app/run/logs
# A killed container leaves these behind
rm -f /home/app/run/apache.pid
: > /home/app/run/sessions.txt

apache2 -f /app/docker/apache.conf
exec python -m wslink.launcher /app/docker/launcher.json
