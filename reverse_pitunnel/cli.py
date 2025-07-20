from __future__ import annotations

import argparse
import signal
import sys
import threading
import time

from .log import setup_logging
from .net import check_connection
from .ssh import open_ssh_connection
from .tunnel import TunnelError, reverse_forward_tunnel


class GracefulShutdown:
    def __init__(self) -> None:
        self.stop_event = threading.Event()

    def install(self, logger) -> None:
        def _handler(signum, frame):
            logger.info("Received signal %s, shutting down", signum)
            self.stop_event.set()

        signal.signal(signal.SIGINT, _handler)
        signal.signal(signal.SIGTERM, _handler)


def _parse_remote_target(value: str) -> tuple[str, int]:
    if ":" not in value:
        raise argparse.ArgumentTypeError("Remote target must be host:port")
    host, port_str = value.rsplit(":", 1)
    try:
        port = int(port_str)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Remote target port must be an integer") from exc
    return host, port


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Reverse SSH tunnel utility")
    parser.add_argument("local_port", type=int, help="Local service port to expose")
    parser.add_argument("remote_target", type=_parse_remote_target, help="Remote host:port to bind")
    parser.add_argument("remote_user", help="Remote SSH username")
    parser.add_argument("identity_file", nargs="?", default=None, help="SSH private key path")
    parser.add_argument("--ssh-port", type=int, default=22, help="Remote SSH port")
    parser.add_argument("--password", default=None, help="SSH password (discouraged)")
    parser.add_argument("--local-host", default="127.0.0.1", help="Local host to connect to")
    parser.add_argument("--log-level", default="INFO", help="Logging level")
    parser.add_argument("--keepalive", type=int, default=30, help="SSH keepalive interval in seconds")
    parser.add_argument("--internet-timeout", type=int, default=300, help="Seconds to wait for internet")
    parser.add_argument("--internet-interval", type=int, default=10, help="Seconds between internet checks")
    parser.add_argument("--ssh-timeout", type=int, default=180, help="Seconds to wait for SSH connection")
    parser.add_argument("--ssh-interval", type=int, default=10, help="Seconds between SSH retries")
    parser.add_argument("--tunnel-retry-interval", type=int, default=10, help="Seconds between tunnel retries")
    return parser


def _wait_for_internet(logger, timeout: int, interval: int) -> bool:
    logger.info("Waiting for internet connection")
    elapsed = 0
    while elapsed <= timeout:
        if check_connection():
            logger.info("Internet connection established")
            return True
        if elapsed >= timeout:
            break
        time.sleep(interval)
        elapsed += interval
    logger.error("Internet connectivity check timed out")
    return False


def _connect_ssh(
    logger,
    host: str,
    port: int,
    user: str,
    key: str | None,
    password: str | None,
    keepalive: int,
    timeout: int,
    interval: int,
):
    logger.info("Connecting to SSH host %s:%s", host, port)
    elapsed = 0
    while elapsed <= timeout:
        client = open_ssh_connection(host, port, user, key, password, keepalive=keepalive)
        if client is not None:
            logger.info("SSH connected")
            return client
        if elapsed >= timeout:
            break
        time.sleep(interval)
        elapsed += interval
        logger.info("Retrying SSH connection")
    logger.error("SSH connection timed out")
    return None


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logger = setup_logging(args.log_level)

    shutdown = GracefulShutdown()
    shutdown.install(logger)

    if not _wait_for_internet(logger, args.internet_timeout, args.internet_interval):
        return 1

    remote_host, remote_target_port = args.remote_target
    client = _connect_ssh(
        logger,
        remote_host,
        args.ssh_port,
        args.remote_user,
        args.identity_file,
        args.password,
        args.keepalive,
        args.ssh_timeout,
        args.ssh_interval,
    )
    if client is None:
        return 1

    logger.info("Starting reverse tunnel")
    retry_counter = 0
    while not shutdown.stop_event.is_set():
        try:
            reverse_forward_tunnel(
                remote_target_port,
                args.local_host,
                args.local_port,
                client.get_transport(),
                logger,
                shutdown.stop_event,
            )
        except TunnelError as exc:
            logger.error("Tunnel error: %s", exc)
        except Exception as exc:
            logger.error("Unexpected tunnel error: %s", exc)

        if shutdown.stop_event.is_set():
            break

        retry_counter += 1
        logger.info("Retrying reverse tunnel (attempt %s)", retry_counter)
        time.sleep(args.tunnel_retry_interval)

    logger.info("Shutdown complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())
