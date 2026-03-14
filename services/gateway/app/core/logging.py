import logging
import json
import traceback
from contextvars import ContextVar
from datetime import datetime

# Context variable for holding Tenant ID across async executions
tenant_id_var: ContextVar[str] = ContextVar("tenant_id", default="SYSTEM")
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")

class StructuredLogger(logging.Formatter):
    def format(self, record):
        log_obj = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "tenant_id": tenant_id_var.get(),
            "request_id": request_id_var.get()
        }
        
        if record.exc_info:
            log_obj["error"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else "Unknown",
                "message": str(record.exc_info[1]),
                "stacktrace": traceback.format_exception(*record.exc_info)
            }
            
        return json.dumps(log_obj)

def setup_logging():
    logger = logging.getLogger("app")
    logger.setLevel(logging.INFO)
    
    # Clear existing handlers
    if logger.hasHandlers():
        logger.handlers.clear()
        
    handler = logging.StreamHandler()
    handler.setFormatter(StructuredLogger())
    logger.addHandler(handler)
    
    # Avoid duplicate logs if propagated up
    logger.propagate = False
    
    return logger

# Expose a pre-configured logger
logger = setup_logging()
