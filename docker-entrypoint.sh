#!/bin/sh
set -e

# The data directory (/srv/orielpy/data) is normally a mounted volume, and its
# ownership is decided by the host/Docker, not by this image -- so depending on
# the Docker version and volume type it may land owned by root and be
# unwritable by the unprivileged app user. If this entrypoint is running as
# root, make the data directory owned by 'orielpy', then drop privileges and
# exec the app as that user. If we are already non-root (e.g. the container was
# started with --user), just run the command as-is.
if [ "$(id -u)" = "0" ]; then
    mkdir -p /srv/orielpy/data
    chown -R orielpy:orielpy /srv/orielpy/data
    exec setpriv --reuid=orielpy --regid=orielpy --init-groups -- "$@"
fi

exec "$@"
