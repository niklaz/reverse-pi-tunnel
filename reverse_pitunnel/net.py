from __future__ import annotations

import socket


def check_connection(host: str = "www.google.com", port: int = 80, timeout: float = 2.0) -> bool:
    try:
        resolved = socket.gethostbyname(host)
        with socket.create_connection((resolved, port), timeout=timeout):
            return True
    except Exception:
        return False
