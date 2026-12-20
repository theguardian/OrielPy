# Modern, slim Python base. 3.12 is required by the pinned requests/urllib3
# security updates in requirements.txt.
FROM python:3.12-slim

LABEL maintainer="justin.evans@gmail.com"

# git is used by the optional in-app version check / updater. --no-install-
# recommends plus cleaning the apt lists keeps the image small.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /srv/orielpy

# Install dependencies first so this layer is cached unless requirements change.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code from the build context (the reviewed local tree)
# rather than git-cloning a fresh, unaudited copy at build time.
COPY . .

# Run as an unprivileged user. The data directory (config, db, logs) lives
# under the workdir, so it must be writable by that user. If you mount a
# volume over /srv/orielpy/data, make it owned by uid 10001.
RUN useradd --create-home --uid 10001 orielpy \
    && mkdir -p /srv/orielpy/data \
    && chown -R orielpy:orielpy /srv/orielpy
USER orielpy

EXPOSE 5151

# Bind all interfaces inside the container (the container boundary is the
# isolation layer; publish the port with `docker run -p`). The app now
# defaults to 127.0.0.1, which would otherwise be unreachable from outside
# the container.
CMD ["python3", "CherryStrap.py", "--nolaunch", "--host", "0.0.0.0"]
