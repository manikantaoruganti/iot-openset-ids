import logging
import sys

def setup_logging(level: str = "INFO"):
    """
    Configures the root logger with a basic formatter and handler.
    """
    log_level = getattr(logging, level.upper(), logging.INFO)

    logging.basicConfig(
        level=log_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            # Add FileHandler here if you want to log to a file
            # logging.FileHandler("app.log")
        ],
    )
    # Suppress noisy logs from libraries if necessary
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
    logging.getLogger("fastapi").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
