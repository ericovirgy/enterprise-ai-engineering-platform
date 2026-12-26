from __future__ import annotations

import logging

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("enterprise_platform")
handler = logging.StreamHandler()
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
handler.setFormatter(formatter)
logger.setLevel(logging.INFO)
logger.addHandler(handler)

logger.info("Enterprise AI Platform starting up...")
