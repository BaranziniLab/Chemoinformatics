"""Command-line entry point for ChemoinformaticsAgent."""

import logging
import os

from chemoinformaticsagent.server import main as server_main

logger = logging.getLogger("ChemoinformaticsAgent")


def main() -> None:
    log_level = os.getenv("CHEMOINFORMATICS_LOG_LEVEL", "INFO")
    logging.basicConfig(level=getattr(logging, log_level.upper(), logging.INFO))
    logger.info("Starting ChemoinformaticsAgent")
    server_main(log_level=log_level)


if __name__ == "__main__":
    main()
