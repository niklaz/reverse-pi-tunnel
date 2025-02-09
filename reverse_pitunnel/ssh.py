from __future__ import annotations

import paramiko
from paramiko.client import SSHClient


def open_ssh_connection(
    host: str,
    port: int,
    username: str,
    key_filename: str | None,
    password: str | None,
    keepalive: int = 30,
) -> SSHClient | None:
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(paramiko.WarningPolicy())
    try:
        client.connect(
            host,
            port=port,
            username=username,
            key_filename=key_filename,
            password=password,
            allow_agent=True,
            look_for_keys=True,
            timeout=10.0,
        )
        transport = client.get_transport()
        if transport is not None:
            transport.set_keepalive(keepalive)
        return client
    except paramiko.SSHException:
        return None
    except Exception:
        return None
