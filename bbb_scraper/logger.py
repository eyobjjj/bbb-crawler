import logging
from colorlog import ColoredFormatter

def setup_logger(name: str = "bbb_scraper") -> logging.Logger:
    """Configures and returns a structured logger with severity colors."""
    logger = logging.getLogger(name)
    
    # Avoid adding multiple handlers if setup is called multiple times
    if logger.hasHandlers():
        return logger

    logger.setLevel(logging.INFO)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)

    log_format = (
        "%(log_color)s%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    color_formatter = ColoredFormatter(
        log_format,
        datefmt="%Y-%m-%d %H:%M:%S",
        log_colors={
            'DEBUG':    'cyan',
            'INFO':     'green',
            'WARNING':  'yellow',
            'ERROR':    'red',
            'CRITICAL': 'bold_red',
        }
    )

    stream_handler.setFormatter(color_formatter)
    logger.addHandler(stream_handler)
    
    # Prevent propagation to the root logger
    logger.propagate = False

    return logger

# Global logger instance
logger = setup_logger()
