import json
import logging
import os
import sys
from datetime import datetime, timezone

# Student info is read from environment variables so it shows up in every log line
STUDENT_NAME = os.getenv("STUDENT_NAME", "unknown")
STUDENT_ID = os.getenv("STUDENT_ID", "unknown")


class JsonFormatter(logging.Formatter):
    """Writes each log record as one JSON line (easy to parse in Loki)."""

    def format(self, record: logging.LogRecord) -> str:
        log = {
            "time": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            "student": f"{STUDENT_NAME} ({STUDENT_ID})",
        }
        # extra fields passed with logger.info("...", extra={"extra": {...}})
        extra = getattr(record, "extra", None)
        if isinstance(extra, dict):
            log.update(extra)
        if record.exc_info:
            log["exception"] = self.formatException(record.exc_info)
        return json.dumps(log)


def setup_logging() -> logging.Logger:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    logger = logging.getLogger("todo-api")
    logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))
    logger.handlers = [handler]
    logger.propagate = False
    return logger
