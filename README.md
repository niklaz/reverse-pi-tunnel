# Reverse Pi Tunnel

Modernized reverse SSH tunnel for exposing a local service via a remote host.
Status: stable for single-host reverse tunnels.

## Requirements

- Python 3.13+
- SSH access to the remote host

## Install

```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

## Usage

```bash
python -m reverse_pitunnel LOCAL_PORT REMOTE_HOST:REMOTE_PORT REMOTE_USER /path/to/key
```

Example:

```bash
python -m reverse_pitunnel 8080 203.0.113.10:2222 ubuntu ~/.ssh/id_ed25519
```

Password example (not recommended):

```bash
python -m reverse_pitunnel 8080 203.0.113.10:2222 ubuntu --password 's3cret'
```

## Options

- `--ssh-port`: SSH port on the remote host (default: 22)
- `--password`: SSH password (discouraged; prefer keys)
- `--local-host`: Local host to connect to (default: 127.0.0.1)
- `--internet-timeout`: Seconds to wait for internet (default: 300)
- `--internet-interval`: Seconds between internet checks (default: 10)
- `--ssh-timeout`: Seconds to wait for SSH (default: 180)
- `--ssh-interval`: Seconds between SSH retries (default: 10)
- `--tunnel-retry-interval`: Seconds between tunnel retries (default: 10)
- `--log-level`: Logging level (default: INFO)
- `--keepalive`: SSH keepalive interval in seconds (default: 30)

## Notes

- The tunnel listens on the remote host at the `REMOTE_PORT` and forwards to the local service.
- Press Ctrl+C to exit cleanly.
