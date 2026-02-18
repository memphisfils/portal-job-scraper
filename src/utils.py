import logging
import random
import time
from datetime import datetime
from pathlib import Path


def setup_logging(name: str = __name__) -> logging.Logger:
    from src.config import Config
    
    Config.ensure_dirs()
    
    log_file = Config.LOG_DIR / 'applications.log'
    
    logging.basicConfig(
        level=getattr(logging, Config.LOG_LEVEL),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    
    logger = logging.getLogger(name)
    return logger


def random_delay():
    from src.config import Config
    delay = random.uniform(Config.MIN_DELAY, Config.MAX_DELAY)
    time.sleep(delay)


def format_date(date_str: str, input_format: str = '%d/%m/%Y', output_format: str = '%Y-%m-%d') -> str:
    try:
        dt = datetime.strptime(date_str, input_format)
        return dt.strftime(output_format)
    except:
        return date_str


def sanitize_filename(name: str) -> str:
    return "".join(c for c in name if c.isalnum() or c in (' ', '-', '_')).strip()


def load_json(filepath: Path) -> dict:
    with open(filepath, 'r', encoding='utf-8') as f:
        return eval(f.read())


def save_json(filepath: Path, data: dict):
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        import json
        json.dump(data, f, indent=2, ensure_ascii=False)
