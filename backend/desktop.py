"""Own a local FragForge server for the lifetime of the Windows shell's pipe."""
import subprocess
import sys
import threading
import time
from pathlib import Path

import cli
from sharkyclips import instance


def main():
    stopped = threading.Event()

    def monitor():
        sys.stdin.buffer.read()
        stopped.set()

    threading.Thread(target=monitor, daemon=True).start()
    server = None
    info = instance.running()
    if info:
        port, version = cli._wait_for_running(info)
        if not version:
            raise RuntimeError("Existing FragForge server is not responding")
    else:
        port = next(p for p in range(8000, 8100) if cli._port_free(p))
        server = subprocess.Popen(
            [sys.executable, str(Path(cli.__file__)), "serve", "--no-browser", "--port", str(port)],
            stdin=subprocess.DEVNULL, stdout=sys.stderr, creationflags=subprocess.CREATE_NO_WINDOW,
        )
    try:
        deadline = time.monotonic() + 120
        while not stopped.is_set():
            if server and server.poll() is not None:
                return server.returncode
            if cli._sharkyclips_version_at(port, timeout=1):
                print(f"READY {port}", flush=True)
                while not stopped.wait(0.5):
                    if server and server.poll() is not None:
                        return server.returncode
                break
            if time.monotonic() > deadline:
                raise TimeoutError("FragForge startup timed out")
            stopped.wait(0.3)
    finally:
        if server and server.poll() is None:
            cli._quit_server(port, server)
    return 0


if __name__ == "__main__":
    sys.exit(main())
