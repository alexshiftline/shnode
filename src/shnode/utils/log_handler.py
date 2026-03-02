"""
Localized logger configuration for the shnode.
Sets up logging only to the console (stdout).
"""
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

stream_handler = logging.StreamHandler()
formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
stream_handler.setFormatter(formatter)

logger.handlers.clear()  # Remove any existing handlers
logger.addHandler(stream_handler)