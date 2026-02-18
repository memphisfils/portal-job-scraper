import requests
from bs4 import BeautifulSoup
import json
import time
import random
from urllib import robotparser
from datetime import datetime
import logging
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.config import Config
from src.utils import setup_logging, random_delay


class PortalJobScraper:
    def __init__(self):
        self.logger = setup_logging(__name__)
        self.session = requests.Session()
        self.session.headers.update(Config.HEADERS)
        self.jobs = []
    
    def check_robots_txt(self):
        rp = robotparser.RobotFileParser()
        rp.set_url(f"{Config.BASE_URL}/robots.txt")
        try:
            rp.read()
            can_fetch = rp.can_fetch(Config.HEADERS['User-Agent'], "/emploi/liste")
            self.logger.info(f"robots.txt check: {'✓ Autorisé' if can_fetch else '✗ Interdit'}")
            return can_fetch
        except Exception as e:
            self.logger.warning(f"Impossible de lire robots.txt: {e}. Proceeding with caution.")
            return True
    
    def get_total_pages(self):
        try:
            response = self.session.get(Config.JOBS_LIST_URL, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            pagination = soup.find('div', class_='pagination') or soup.find('ul', class_='pagination')
            if pagination:
                page_links = pagination.find_all('a', href=True)
                max_page = 1
                for link in page_links:
                    if '/page/' in link.get('href', ''):
                        try:
                            page_num = int(link.text.strip())
                            max_page = max(max_page, page_num)
                        except ValueError:
                            continue
                self.logger.info(f"Total pages detected: {max_page}")
                return max_page
            else:
                self.logger.warning("Pagination not found, defaulting to 1 page")
                return 1
        except Exception as e:
            self.logger.error(f"Error getting total pages: {e}")
            return 1
    
    def extract_job_from_card(self, card, page_num):
        try:
            import re
            
            link = card.find('a', href=lambda x: x and 'emploi/view' in str(x))
            if not link:
                return None
            
            job_url = link.get('href')
            if not job_url:
                return None
            
            if not job_url.startswith('http'):
                job_url = f"{Config.BASE_URL}{job_url}"
            
            job_id_match = re.search(r'(\d{5,6})$', job_url)
            job_id = job_id_match.group(1) if job_id_match else job_url.split('/')[-1]
            
            title_elem = card.find('h3')
            title = title_elem.get_text(strip=True) if title_elem else "N/A"
            
            company = "N/A"
            sector = "N/A"
            contract_type = "N/A"
            
            for p in card.find_all('p'):
                text = p.get_text(strip=True)
                if 'Type de contrat' in text:
                    contract_type = text.replace('Type de contrat :', '').strip()
                elif 'Secteur' in text:
                    sector = text.replace('Secteur :', '').strip()
                elif 'fa fa-building' in str(p):
                    company = text.replace('fa fa-building', '').strip()
            
            is_urgent = 'urgent' in str(card).lower()
            
            date_posted = datetime.now().strftime('%Y-%m-%d')
            
            job_data = {
                "job_id": job_id,
                "title": title,
                "company": company,
                "contract_type": contract_type,
                "sector": sector,
                "location": "Antananarivo",
                "date_posted": date_posted,
                "deadline": None,
                "url": job_url,
                "is_urgent": is_urgent,
                "description": "",
                "scraped_from_page": page_num
            }
            
            self.logger.debug(f"Extracted job: {job_id} - {title}")
            return job_data
            
        except Exception as e:
            self.logger.error(f"Error extracting job card: {e}")
            return None
    
    def scrape_page(self, page_num=1):
        if page_num == 1:
            url = Config.JOBS_LIST_URL
        else:
            url = f"{Config.JOBS_LIST_URL}/page/{page_num}"
        
        self.logger.info(f"Scraping page {page_num}: {url}")
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            job_cards = soup.find_all(lambda tag: tag.name in ['div', 'article', 'aside'] and tag.find('a', href=lambda x: x and 'emploi/view' in str(x)))
            
            self.logger.info(f"Found {len(job_cards)} job cards on page {page_num}")
            
            page_jobs = []
            for card in job_cards:
                job_data = self.extract_job_from_card(card, page_num)
                if job_data:
                    page_jobs.append(job_data)
            
            return page_jobs
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request error on page {page_num}: {e}")
            return []
        except Exception as e:
            self.logger.error(f"Unexpected error on page {page_num}: {e}")
            return []
    
    def scrape_all(self, max_pages=None):
        if not self.check_robots_txt():
            self.logger.error("Scraping not allowed by robots.txt. Aborting.")
            return []
        
        total_pages = self.get_total_pages()
        if max_pages:
            total_pages = min(total_pages, max_pages)
        elif Config.MAX_PAGES:
            total_pages = min(total_pages, Config.MAX_PAGES)
        
        self.logger.info(f"Starting scrape of {total_pages} pages")
        
        seen_urls = set()
        
        for page in range(1, total_pages + 1):
            page_jobs = self.scrape_page(page)
            
            for job in page_jobs:
                if job['url'] not in seen_urls:
                    seen_urls.add(job['url'])
                    self.jobs.append(job)
            
            self.logger.info(f"Progress: {page}/{total_pages} pages | Total jobs: {len(self.jobs)}")
            
            if page < total_pages:
                random_delay()
        
        self.logger.info(f"Scraping complete! Total jobs collected: {len(self.jobs)}")
        return self.jobs
    
    def save_to_json(self, filepath=None):
        if filepath is None:
            filepath = Config.DATA_DIR / 'jobs_raw.json'
        else:
            filepath = Path(filepath)
        
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        output = {
            "scraped_at": datetime.now().isoformat(),
            "total_jobs": len(self.jobs),
            "jobs": self.jobs
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Data saved to {filepath}")


if __name__ == "__main__":
    scraper = PortalJobScraper()
    jobs = scraper.scrape_all()
    scraper.save_to_json()
