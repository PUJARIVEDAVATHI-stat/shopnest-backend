# Creates shared shopnest logger at INFO level, adds a stream handler with timestamp,
# level, name and message if no handler exists. User and OTP repositories and OTP service
# use it; product repository uses its own module logger. No local functions.

import logging


logger = logging.getLogger("shopnest")

logger.setLevel(logging.INFO)

if not logger.handlers:
    handler = logging.StreamHandler()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    handler.setFormatter(formatter)
    logger.addHandler(handler)