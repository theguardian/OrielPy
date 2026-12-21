# Multi-stage build. On amd64/arm64 every dependency installs from a prebuilt
# wheel, but on 32-bit ARM (linux/arm/v7) psutil has no wheel and must be
# compiled. The builder stage carries the C toolchain to compile whatever
# lacks a wheel; the final stage copies only the installed packages, so the
# runtime image stays slim and compiler-free on every architecture.
#
# Debian "slim" (glibc) is deliberate over Alpine/musl: it has the widest
# prebuilt-wheel coverage. Python 3.13 is the current, well-supported CPython
# and satisfies the pinned requests/urllib3 security updates (Python >= 3.10).

# ---- builder: install (compiling where needed) into an isolated prefix ----
FROM python:3.13-slim-trixie AS builder

RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc python3-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/orielpy
COPY requirements.txt ./
# --prefix so the whole install tree can be copied wholesale into the final
# image, which uses the same python:3.13 base (identical paths under /usr/local).
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- final: slim runtime with no build toolchain ----
FROM python:3.13-slim-trixie

LABEL maintainer="justin.evans@gmail.com"

# Bring in the packages installed/compiled by the builder stage.
COPY --from=builder /install /usr/local

WORKDIR /srv/orielpy

# Copy the application code from the build context (the reviewed local tree)
# rather than git-cloning a fresh, unaudited copy at build time. The app reads
# its version from version.txt (there is no .git in the image).
COPY . .

# Entrypoint fixes the (volume-mounted) data dir ownership, then drops to the
# unprivileged user. Must be executable.
COPY docker-entrypoint.sh /usr/local/bin/docker-entrypoint.sh
RUN chmod +x /usr/local/bin/docker-entrypoint.sh

# Default to UTC so APScheduler/tzlocal start deterministically even though the
# slim image carries no system tz files. The tzdata wheel (in requirements.txt)
# backs zoneinfo, so you can override at runtime, e.g.
# `docker run -e TZ=America/New_York ...`.
ENV TZ=UTC

# Create the unprivileged user the app runs as. The container starts as root
# so the entrypoint can fix the mounted data dir's ownership; the entrypoint
# then drops to this user (uid 10001) to run the app, so the app process is
# never root. A volume mounted over /srv/orielpy/data is re-owned at startup.
RUN useradd --create-home --uid 10001 orielpy \
    && mkdir -p /srv/orielpy/data \
    && chown -R orielpy:orielpy /srv/orielpy

EXPOSE 5151

# Report "healthy"/"unhealthy" to Docker (and Portainer) by asking the web app
# for its /healthz page. The app writes the address it is listening on to this
# file at startup, so a custom port, HTTPS or URL root needs no changes here.
ENV ORIELPY_HEALTH_FILE=/tmp/orielpy-health-url
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD ["python3", "/srv/orielpy/healthcheck.py"]

ENTRYPOINT ["/usr/local/bin/docker-entrypoint.sh"]

# Bind all interfaces inside the container (the container boundary is the
# isolation layer; publish the port with `docker run -p`). The app defaults
# to 127.0.0.1, which would otherwise be unreachable from outside.
CMD ["python3", "CherryStrap.py", "--nolaunch", "--host", "0.0.0.0"]
