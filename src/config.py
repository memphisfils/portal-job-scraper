import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / '.env')


class Config:
    BASE_URL = "https://www.portaljob-madagascar.com"
    JOBS_LIST_URL = f"{BASE_URL}/emploi/liste"
    
    DRY_RUN = False
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    
    MAX_PAGES = os.getenv('MAX_PAGES')
    if MAX_PAGES:
        MAX_PAGES = int(MAX_PAGES)
    
    MIN_DELAY = int(os.getenv('MIN_DELAY', 2))
    MAX_DELAY = int(os.getenv('MAX_DELAY', 4))
    
    MIN_SCORE = int(os.getenv('MIN_SCORE', 70))
    
    PREFERRED_SECTORS = os.getenv('PREFERRED_SECTORS', 'Informatique;Web').split(';')
    PREFERRED_CONTRACTS = os.getenv('PREFERRED_CONTRACTS', 'CDI;Freelance').split(';')
    
    OUTPUT_DIR = BASE_DIR / os.getenv('OUTPUT_DIR', 'output')
    DATA_DIR = BASE_DIR / os.getenv('DATA_DIR', 'data')
    LOG_DIR = BASE_DIR / os.getenv('LOG_DIR', 'logs')
    TEMPLATES_DIR = BASE_DIR / 'templates'
    
    CANDIDATE_PROFILE_PATH = TEMPLATES_DIR / 'candidate_profile.json'
    CV_TEMPLATE_PATH = TEMPLATES_DIR / 'cv_template.html'
    
    HEADERS = {
        'User-Agent': 'JobApplicationBot/1.0 (Educational Purpose; +paulfilsrasolo@gmail.com)',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
    }
    
    @classmethod
    def ensure_dirs(cls):
        for dir_path in [cls.OUTPUT_DIR, cls.DATA_DIR, cls.LOG_DIR]:
            dir_path.mkdir(parents=True, exist_ok=True)
