from __future__ import annotations

import select
import socket
import threading
from typing import Callable

import paramiko


class TunnelError(RuntimeError):
    pass


def _proxy_handler(
    chan: paramiko.Channel,
    local_host: str,
    local_port: int,
    remote_target_port: int,
    logger,
    stop_event: threading.Event,
) -> None:
    sock = socket.socket()
    sock.settimeout(10.0)
    try:
        sock.connect((local_host, local_port))
    except Exception as exc:
        logger.error(
            "Tunneling request %s:%s --> %s:%s --> %s:%s refused: %s",
            chan.origin_addr[0],
            chan.origin_addr[1],
            chan.getpeername()[0],
            remote_target_port,
            local_host,
            local_port,
            exc,
        )
        try:
            chan.close()
        finally:
            sock.close()
        return

    logger.info(
        "Tunneling request %s:%s --> %s:%s --> %s:%s established",
        chan.origin_addr[0],
        chan.origin_addr[1],
        chan.getpeername()[0],
        remote_target_port,
        local_host,
        local_port,
    )

    try:
        while not stop_event.is_set():
            r, _, _ = select.select([sock, chan], [], [], 1.0)
            if sock in r:
                data = sock.recv(4096)
                if not data:
                    break
                chan.sendall(data)
            if chan in r:
                data = chan.recv(4096)
                if not data:
                    break
                sock.sendall(data)
    finally:
        try:
            chan.close()
        finally:
            sock.close()
        logger.info("Tunnel closed from %s:%s", chan.origin_addr[0], chan.origin_addr[1])


def reverse_forward_tunnel(
    remote_target_port: int,
    local_host: str,
    local_port: int,
    transport: paramiko.Transport,
    logger,
    stop_event: threading.Event,
    on_accept: Callable[[], None] | None = None,
) -> None:
    if transport is None or not transport.is_active():
        raise TunnelError("SSH transport is not active")

    transport.request_port_forward("", remote_target_port)
    logger.info("Reverse tunnel listening on remote port %s", remote_target_port)

    while not stop_event.is_set():
        chan = transport.accept(timeout=1.0)
        if chan is None:
            continue
        if on_accept:
            on_accept()
        logger.info("Tunneling request from %s:%s", chan.origin_addr[0], chan.origin_addr[1])
        worker = threading.Thread(
            target=_proxy_handler,
            args=(chan, local_host, local_port, remote_target_port, logger, stop_event),
            daemon=True,
        )
        worker.start()
