import json, logging
from datetime import datetime, timezone

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {"timestamp": datetime.now(timezone.utc).isoformat(), "level": record.levelname, "event": record.getMessage()}
        for key in ("run_id", "node", "source", "duration_ms", "signal_count", "error_type"):
            if hasattr(record, key): data[key] = getattr(record, key)
        return json.dumps(data, default=str)

def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(); handler.setFormatter(JsonFormatter())
    root = logging.getLogger(); root.handlers = [handler]; root.setLevel(level)
    # httpx logs complete request URLs at INFO, including API keys carried in
    # query parameters by YouTube and SerpAPI. Keep request URLs out of logs.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
