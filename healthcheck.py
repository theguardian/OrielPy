"""
Container health probe, run by the HEALTHCHECK in the dockerfile.

Exits 0 when the running web app answers its /healthz page and 1 otherwise,
which Docker (and so Portainer) reports as "healthy" or "unhealthy".

The app records the address it is really listening on in the file named by
ORIELPY_HEALTH_FILE (see webStart.py). Reading that, rather than config.ini,
keeps the probe right when the port, HTTPS or URL root is customised, and when
settings have been saved but the app has not been restarted to use them.
"""

import os, ssl, sys, urllib.request

TIMEOUT = 5

def main():
    try:
        with open(os.environ['ORIELPY_HEALTH_FILE']) as fp:
            url = fp.read().strip()

        # The probe only ever talks to this container, usually over loopback,
        # where a self-signed or public-hostname certificate can't be
        # verified. Any configured proxy is bypassed for the same reason.
        opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
        with opener.open(url, timeout=TIMEOUT) as response:
            body = response.read(16).strip()
    except Exception as e:
        print("unhealthy: %s" % e)
        return 1

    if body != b'ok':
        print("unhealthy: unexpected reply from %s" % url)
        return 1

    print("healthy: %s" % url)
    return 0

if __name__ == "__main__":
    sys.exit(main())
