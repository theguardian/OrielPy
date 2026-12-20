# Minimal glibc base. Debian "slim" is deliberate: psutil (the only compiled
# dependency) ships prebuilt manylinux wheels for glibc only, so slim needs no
# build toolchain, whereas Alpine/musl would force compiling it from source.
# Python 3.13 is the current, well-supported CPython and satisfies the pinned
# requests/urllib3 security updates (which require Python >= 3.10).
FROM python:3.13-slim-trixie

LABEL maintainer="justin.evans@gmail.com"

WORKDIR /srv/orielpy

# Install dependencies first so this layer is cached unless requirements change.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code from the build context (the reviewed local tree)
# rather than git-cloning a fresh, unaudited copy at build time. No git (or any
# apt package) is needed: the in-app updater only works from a .git checkout,
# which a COPY'd tree is not, so the app reads its version from version.txt.
COPY . .

# Default to UTC so APScheduler/tzlocal start deterministically even though the
# slim image carries no system tz files. The tzdata wheel (in requirements.txt)
# backs zoneinfo, so you can override at runtime, e.g.
# `docker run -e TZ=America/New_York ...`.
ENV TZ=UTC

# Run as an unprivileged user. The data directory (config, db, logs) lives
# under the workdir, so it must be writable by that user. If you mount a
# volume over /srv/orielpy/data, make it owned by uid 10001.
RUN useradd --create-home --uid 10001 orielpy \
    && mkdir -p /srv/orielpy/data \
    && chown -R orielpy:orielpy /srv/orielpy
USER orielpy

EXPOSE 5151

# Bind all interfaces inside the container (the container boundary is the
# isolation layer; publish the port with `docker run -p`). The app defaults
# to 127.0.0.1, which would otherwise be unreachable from outside.
CMD ["python3", "CherryStrap.py", "--nolaunch", "--host", "0.0.0.0"]
