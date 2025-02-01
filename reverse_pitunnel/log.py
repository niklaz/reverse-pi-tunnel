import logging


def setup_logging(level: str = "INFO") -> logging.Logger:
    logging.basicConfig(
        format="%(asctime)s\t[%(levelname)s]\t%(message)s",
        level=getattr(logging, level.upper(), logging.INFO),
    )
    return logging.getLogger("reverse_pitunnel")
