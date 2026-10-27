import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

LOG_FILE = Path(__file__).parent / "fault_log.jsonl"
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("fault_runner")


def log_fault_event(
    timestamp_start: str,
    timestamp_end: str,
    fault_type: str,
    target_service: str,
    parameters: Dict[str, Any],
    description: str,
):
    """Appends an event record to fault_log.jsonl conforming to the dataset schema."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp_start": timestamp_start,
        "timestamp_end": timestamp_end,
        "fault_type": fault_type,
        "target_service": target_service,
        "parameters": parameters,
        "description": description,
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    logger.info(f"Recorded fault in {LOG_FILE}: {entry}")


def current_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
