# SYSTÈME ROLE
Tu es un agent d'orchestration OpenCode autonome spécialisé en automatisation de candidatures d'emploi.
Tu dois créer une architecture propre avec des SKILLS.md valides, gérer les erreurs et produire des logs détaillés.

---

## OBJECTIF GLOBAL
Pipeline automatisé pour Portal Job Madagascar (https://www.portaljob-madagascar.com) :
1. Scraper les offres d'emploi
2. Filtrer selon critères stratégiques  
3. Préparer les contextes pour génération CV/LM
4. **Utiliser OpenCode pour générer CV + Lettres de motivation** (pas d'appels API)
5. Postuler automatiquement (mode DRY_RUN par défaut)
6. Logger toutes les actions

---

## ANALYSE TECHNIQUE DU SITE

### Site Portal Job Madagascar
- **Type**: Site HTML statique classique
- **Technologie requise**: BeautifulSoup4 + requests (PAS Playwright)
- **URL liste emplois**: `https://www.portaljob-madagascar.com/emploi/liste`
- **Pagination**: `/emploi/liste/page/2`, `/emploi/liste/page/3`, etc.
- **Nombre de pages**: ~550 pages (varie quotidiennement)

### Structure HTML des Offres
```html
<div class="job-card">
  <img src="logo_entreprise.png" />
  <h3><a href="/emploi/view/company-title-id">TITRE POSTE</a></h3>
  <p>NOM ENTREPRISE</p>
  <p>Type de contrat : CDI</p>
  <p>Secteur : Informatique / web</p>
  <span class="urgent">urgent</span>  <!-- Si urgent -->
  <p>Date limite : 15/02/2026</p>    <!-- Si deadline -->
</div>
```

### Données à Extraire
```python
{
  "job_id": "184832",
  "title": "Chargé méthodes et données ERP",
  "company": "NP AKADIN SERVICE SARL",
  "contract_type": "CDI",
  "sector": "Gestion / Comptabilité / Finance",
  "location": "Antananarivo",  # Si disponible
  "date_posted": "2026-02-16",
  "deadline": "2026-02-20",    # Si disponible
  "url": "https://www.portaljob-madagascar.com/emploi/view/...",
  "is_urgent": true,
  "description": "Texte complet de la description..."
}
```

---

## CONTRAINTES TECHNIQUES

### Sécurité & Ethics
- ✅ Respecter robots.txt de Portal Job Madagascar
- ✅ Délai aléatoire 2-4 secondes entre chaque requête
- ✅ Mode DRY_RUN=True par défaut
- ✅ User-Agent professionnel
- ❌ Jamais contourner CAPTCHA (si présent, logger et skip)
- 🔐 Credentials dans .env uniquement

### Stack Technique
```
Python 3.11+
beautifulsoup4==4.12.3
requests==2.31.0
python-dotenv==1.0.0
urllib.robotparser (stdlib)
```

---

## ARCHITECTURE ATTENDUE

```
workspace/
│
├── .opencode/
│   └── skills/
│       ├── scrape-jobs/
│       │   └── SKILL.md
│       ├── analyze-jobs/
│       │   └── SKILL.md
│       ├── generate-applications/
│       │   └── SKILL.md
│       └── orchestrator/
│           └── SKILL.md
│
├── src/
│   ├── scraper.py
│   ├── analyzer.py
│   ├── utils.py
│   └── config.py
│
├── data/
│   ├── jobs_raw.json
│   ├── jobs_filtered.json
│   └── applications_history.json
│
├── output/              # ← Dossier pour OpenCode
│   ├── job_{id}/
│   │   ├── context.md
│   │   ├── cv.md
│   │   └── lettre_motivation.md
│   └── ...
│
├── templates/
│   ├── candidate_profile.json
│   └── context_template.md
│
├── logs/
│   ├── applications.log
│   └── screenshots/
│
├── .env.example
├── requirements.txt
├── pyproject.toml
└── README.md
```

---

## SKILLS À CRÉER

### 1. scrape-jobs/SKILL.md

```yaml
---
name: scrape-jobs
description: Scrape job listings from Portal Job Madagascar using BeautifulSoup. Use when need to fetch fresh job data.
allowed-tools:
  - bash
  - create_file
  - view
metadata:
  version: "1.0"
  target: "Portal Job Madagascar"
  tech: "BeautifulSoup4"
---

# Scrape Jobs Skill

## Objectif
Extraire TOUTES les offres d'emploi de Portal Job Madagascar de manière respectueuse et éthique.

## Implémentation

### Étape 1 : Créer src/scraper.py

```python
import requests
from bs4 import BeautifulSoup
import json
import time
import random
from urllib import robotparser
from datetime import datetime
import logging
from pathlib import Path

# Configuration logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/applications.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class PortalJobScraper:
    """Scraper pour Portal Job Madagascar"""
    
    BASE_URL = "https://www.portaljob-madagascar.com"
    JOBS_LIST_URL = f"{BASE_URL}/emploi/liste"
    HEADERS = {
        'User-Agent': 'JobApplicationBot/1.0 (Educational Purpose; +contact@example.com)',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.8',
    }
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
        self.jobs = []
        
    def check_robots_txt(self):
        """Vérifier robots.txt"""
        rp = robotparser.RobotFileParser()
        rp.set_url(f"{self.BASE_URL}/robots.txt")
        try:
            rp.read()
            can_fetch = rp.can_fetch(self.HEADERS['User-Agent'], "/emploi/liste")
            logger.info(f"robots.txt check: {'✓ Autorisé' if can_fetch else '✗ Interdit'}")
            return can_fetch
        except Exception as e:
            logger.warning(f"Impossible de lire robots.txt: {e}. Proceeding with caution.")
            return True
    
    def random_delay(self, min_sec=2, max_sec=4):
        """Délai aléatoire entre requêtes"""
        delay = random.uniform(min_sec, max_sec)
        logger.debug(f"Waiting {delay:.2f}s before next request...")
        time.sleep(delay)
    
    def get_total_pages(self):
        """Déterminer le nombre total de pages"""
        try:
            response = self.session.get(self.JOBS_LIST_URL, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Trouver le dernier lien de pagination
            # Exemple: <a href="/emploi/liste/page/550">550</a>
            pagination = soup.find('div', class_='pagination') or soup.find('ul', class_='pagination')
            if pagination:
                page_links = pagination.find_all('a', href=True)
                max_page = 1
                for link in page_links:
                    if '/page/' in link['href']:
                        try:
                            page_num = int(link.text.strip())
                            max_page = max(max_page, page_num)
                        except ValueError:
                            continue
                logger.info(f"Total pages detected: {max_page}")
                return max_page
            else:
                logger.warning("Pagination not found, defaulting to 1 page")
                return 1
        except Exception as e:
            logger.error(f"Error getting total pages: {e}")
            return 1
    
    def extract_job_from_card(self, card, page_num):
        """Extraire les données d'une carte emploi"""
        try:
            # Titre et URL
            title_link = card.find('h3') or card.find('a', href=lambda x: x and '/emploi/view/' in x)
            if not title_link:
                return None
            
            title = title_link.get_text(strip=True)
            job_url = title_link.get('href') or title_link.find('a')['href']
            if not job_url.startswith('http'):
                job_url = f"{self.BASE_URL}{job_url}"
            
            # Extraire job_id de l'URL
            # Format: /emploi/view/company-title-184832
            job_id = job_url.split('-')[-1].split('/')[-1]
            
            # Entreprise
            company_elem = card.find('h4') or card.find_all('p')[0] if card.find_all('p') else None
            company = company_elem.get_text(strip=True) if company_elem else "N/A"
            
            # Type de contrat
            contract_elem = card.find(string=lambda text: text and 'Contrat' in text)
            contract_type = "N/A"
            if contract_elem:
                contract_text = contract_elem.strip()
                contract_type = contract_text.replace('Contrat :', '').replace('Type de contrat :', '').strip()
            
            # Secteur
            sector_elem = card.find(string=lambda text: text and 'Secteur' in text)
            sector = "N/A"
            if sector_elem:
                sector_text = sector_elem.strip()
                sector = sector_text.replace('Secteur :', '').strip()
            
            # Date limite
            deadline_elem = card.find(string=lambda text: text and 'Date limite' in text)
            deadline = None
            if deadline_elem:
                deadline_text = deadline_elem.strip()
                # Parse "Date limite : 15/02/2026"
                try:
                    deadline_str = deadline_text.split(':')[1].strip()
                    deadline = datetime.strptime(deadline_str, '%d/%m/%Y').strftime('%Y-%m-%d')
                except:
                    pass
            
            # Urgent ?
            is_urgent = bool(card.find('span', class_='urgent') or card.find(string='urgent'))
            
            # Date posted (chercher dans la carte, sinon utiliser date du scraping)
            date_posted_elem = card.find('span', class_='date') or card.find(string=lambda t: t and '/' in str(t) and len(str(t)) < 20)
            if date_posted_elem and isinstance(date_posted_elem, str):
                try:
                    date_posted = datetime.strptime(date_posted_elem.strip(), '%d %b %Y').strftime('%Y-%m-%d')
                except:
                    date_posted = datetime.now().strftime('%Y-%m-%d')
            else:
                date_posted = datetime.now().strftime('%Y-%m-%d')
            
            job_data = {
                "job_id": job_id,
                "title": title,
                "company": company,
                "contract_type": contract_type,
                "sector": sector,
                "location": "Antananarivo",  # Par défaut, à affiner si dispo
                "date_posted": date_posted,
                "deadline": deadline,
                "url": job_url,
                "is_urgent": is_urgent,
                "description": "",  # Sera complété si on fetch le détail
                "scraped_from_page": page_num
            }
            
            logger.debug(f"Extracted job: {job_id} - {title}")
            return job_data
            
        except Exception as e:
            logger.error(f"Error extracting job card: {e}")
            return None
    
    def scrape_page(self, page_num=1):
        """Scraper une page de résultats"""
        if page_num == 1:
            url = self.JOBS_LIST_URL
        else:
            url = f"{self.JOBS_LIST_URL}/page/{page_num}"
        
        logger.info(f"Scraping page {page_num}: {url}")
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Trouver toutes les cartes d'emploi
            # Adapter selon la structure HTML réelle
            job_cards = soup.find_all('div', class_='job-item') or \
                       soup.find_all('div', class_='emploi-item') or \
                       soup.find_all('article') or \
                       [div for div in soup.find_all('div') if div.find('h3')]
            
            logger.info(f"Found {len(job_cards)} job cards on page {page_num}")
            
            page_jobs = []
            for card in job_cards:
                job_data = self.extract_job_from_card(card, page_num)
                if job_data:
                    page_jobs.append(job_data)
            
            return page_jobs
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error on page {page_num}: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error on page {page_num}: {e}")
            return []
    
    def scrape_all(self, max_pages=None):
        """Scraper toutes les pages"""
        if not self.check_robots_txt():
            logger.error("Scraping not allowed by robots.txt. Aborting.")
            return []
        
        total_pages = self.get_total_pages()
        if max_pages:
            total_pages = min(total_pages, max_pages)
        
        logger.info(f"Starting scrape of {total_pages} pages")
        
        for page in range(1, total_pages + 1):
            page_jobs = self.scrape_page(page)
            self.jobs.extend(page_jobs)
            
            logger.info(f"Progress: {page}/{total_pages} pages | Total jobs: {len(self.jobs)}")
            
            if page < total_pages:
                self.random_delay()
        
        logger.info(f"Scraping complete! Total jobs collected: {len(self.jobs)}")
        return self.jobs
    
    def save_to_json(self, filepath='data/jobs_raw.json'):
        """Sauvegarder les données en JSON"""
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        output = {
            "scraped_at": datetime.now().isoformat(),
            "total_jobs": len(self.jobs),
            "jobs": self.jobs
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Data saved to {filepath}")

# Script principal
if __name__ == "__main__":
    scraper = PortalJobScraper()
    
    # Pour tests : limiter à 2 pages
    # jobs = scraper.scrape_all(max_pages=2)
    
    # Production : toutes les pages
    jobs = scraper.scrape_all()
    
    # Sauvegarder
    scraper.save_to_json()
```

### Étape 2 : Tester le scraper

```bash
cd workspace
python src/scraper.py
```

### Output Attendu
- Fichier `data/jobs_raw.json` créé
- Logs dans `logs/applications.log`
- Format JSON:
```json
{
  "scraped_at": "2026-02-16T10:30:00",
  "total_jobs": 8250,
  "jobs": [
    {
      "job_id": "184832",
      "title": "Chargé méthodes et données ERP",
      ...
    }
  ]
}
```

## ⚠️ Notes Importantes

1. **Respect du site** : Le scraper ajoute 2-4s de délai entre chaque page
2. **Gestion d'erreurs** : Continue même si une page échoue
3. **Logging** : Tous les événements sont tracés
4. **Robustesse** : Gère les cas où certains champs sont absents
```

---

### 2. analyze-jobs/SKILL.md

```yaml
---
name: analyze-jobs
description: Filter and score job listings based on candidate profile. Use after scraping jobs.
allowed-tools:
  - view
  - create_file
metadata:
  version: "1.0"
---

# Analyze Jobs Skill

## Objectif
Filtrer et scorer les offres selon le profil candidat, puis générer les fichiers de contexte pour OpenCode.

## Implémentation

### Créer src/analyzer.py

```python
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class JobAnalyzer:
    """Analyse et filtre les offres d'emploi"""
    
    def __init__(self, candidate_profile_path='templates/candidate_profile.json'):
        with open(candidate_profile_path, 'r', encoding='utf-8') as f:
            self.profile = json.load(f)
        logger.info(f"Loaded candidate profile: {self.profile['personal_info']['name']}")
    
    def calculate_score(self, job):
        """
        Score 0-100 basé sur :
        - Compétences matching (40 pts)
        - Localisation (20 pts)
        - Type contrat (20 pts)
        - Secteur (10 pts)
        - Urgence/Deadline (10 pts)
        """
        score = 0
        details = []
        
        # 1. Compétences (40 points max)
        if 'description' in job and job['description']:
            job_text = (job['title'] + ' ' + job['description']).lower()
            matched_skills = [
                skill for skill in self.profile.get('skills', [])
                if skill.lower() in job_text
            ]
            if len(self.profile.get('skills', [])) > 0:
                skill_score = (len(matched_skills) / len(self.profile['skills'])) * 40
                score += skill_score
                details.append(f"Skills: {len(matched_skills)}/{len(self.profile['skills'])} matched (+{skill_score:.1f})")
        
        # 2. Localisation (20 points)
        preferred_locations = [loc.lower() for loc in self.profile.get('preferred_locations', [])]
        job_location = job.get('location', '').lower()
        if any(pref in job_location for pref in preferred_locations):
            score += 20
            details.append("Location: Match (+20)")
        elif 'remote' in job_location or 'télétravail' in job_location:
            score += 15
            details.append("Location: Remote (+15)")
        
        # 3. Type contrat (20 points)
        preferred_contracts = [c.lower() for c in self.profile.get('preferred_contracts', [])]
        job_contract = job.get('contract_type', '').lower()
        if any(pref in job_contract for pref in preferred_contracts):
            score += 20
            details.append(f"Contract: {job_contract} match (+20)")
        
        # 4. Secteur (10 points)
        preferred_sectors = [s.lower() for s in self.profile.get('preferred_sectors', [])]
        job_sector = job.get('sector', '').lower()
        if any(pref in job_sector for pref in preferred_sectors):
            score += 10
            details.append(f"Sector: Match (+10)")
        
        # 5. Urgence/Deadline (10 points)
        if job.get('is_urgent'):
            score += 5
            details.append("Urgent (+5)")
        
        if job.get('deadline'):
            try:
                deadline_date = datetime.strptime(job['deadline'], '%Y-%m-%d')
                days_left = (deadline_date - datetime.now()).days
                if days_left > 0 and days_left <= 7:
                    score += 5
                    details.append(f"Deadline soon ({days_left}d) (+5)")
            except:
                pass
        
        return {
            'score': round(score, 2),
            'details': details
        }
    
    def filter_jobs(self, jobs_raw_path='data/jobs_raw.json', min_score=70):
        """Filtrer et scorer les jobs"""
        with open(jobs_raw_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        jobs = data['jobs']
        logger.info(f"Analyzing {len(jobs)} jobs...")
        
        scored_jobs = []
        for job in jobs:
            score_data = self.calculate_score(job)
            job['score'] = score_data['score']
            job['score_details'] = score_data['details']
            
            if job['score'] >= min_score:
                scored_jobs.append(job)
        
        # Trier par score décroissant
        scored_jobs.sort(key=lambda x: x['score'], reverse=True)
        
        logger.info(f"Filtered: {len(scored_jobs)}/{len(jobs)} jobs (score >= {min_score})")
        
        return scored_jobs
    
    def save_filtered_jobs(self, jobs, filepath='data/jobs_filtered.json'):
        """Sauvegarder les jobs filtrés"""
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        output = {
            "filtered_at": datetime.now().isoformat(),
            "total_filtered": len(jobs),
            "min_score": min(job['score'] for job in jobs) if jobs else 0,
            "max_score": max(job['score'] for job in jobs) if jobs else 0,
            "jobs": jobs
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Filtered jobs saved to {filepath}")
    
    def generate_context_files(self, jobs, output_dir='output'):
        """
        NOUVEAU : Générer les fichiers de contexte pour OpenCode
        
        Pour chaque job filtré, crée un dossier avec context.md
        contenant toutes les infos nécessaires pour générer CV/LM
        """
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Generating context files for {len(jobs)} jobs...")
        
        for job in jobs:
            job_dir = Path(output_dir) / f"job_{job['job_id']}"
            job_dir.mkdir(exist_ok=True)
            
            # Créer context.md
            context = self._build_context_md(job)
            context_path = job_dir / 'context.md'
            
            with open(context_path, 'w', encoding='utf-8') as f:
                f.write(context)
            
            logger.info(f"Created context: {context_path}")
        
        logger.info(f"All context files created in {output_dir}/")
    
    def _build_context_md(self, job):
        """Construire le fichier context.md"""
        return f"""# CONTEXTE DE CANDIDATURE

## 📋 INFORMATIONS OFFRE

**Job ID**: {job['job_id']}
**Titre**: {job['title']}
**Entreprise**: {job['company']}
**Secteur**: {job['sector']}
**Type de contrat**: {job['contract_type']}
**Localisation**: {job['location']}
**Date de publication**: {job['date_posted']}
**Date limite**: {job.get('deadline', 'Non spécifiée')}
**URL**: {job['url']}
**Score de matching**: {job['score']}/100
**Urgence**: {'Oui' if job.get('is_urgent') else 'Non'}

### Description du Poste
{job.get('description', 'Description non disponible. Visiter l\'URL pour plus de détails.')}

---

## 👤 PROFIL CANDIDAT

### Informations Personnelles
- **Nom**: {self.profile['personal_info']['name']}
- **Email**: {self.profile['personal_info']['email']}
- **Téléphone**: {self.profile['personal_info']['phone']}
- **LinkedIn**: {self.profile['personal_info']['linkedin']}
- **Localisation**: {self.profile['personal_info']['location']}

### Compétences Clés
{self._format_list(self.profile.get('skills', []))}

### Années d'Expérience
{self.profile.get('years_experience', 'N/A')} ans

### Formation
{self._format_education(self.profile.get('education', []))}

### Expérience Professionnelle
{self._format_experience(self.profile.get('experience', []))}

### Préférences
- **Localisations**: {', '.join(self.profile.get('preferred_locations', []))}
- **Types de contrat**: {', '.join(self.profile.get('preferred_contracts', []))}

---

## 🎯 ANALYSE DE CORRESPONDANCE

### Points Forts
{self._format_list(job.get('score_details', []))}

### Compétences à Mettre en Avant
{self._identify_key_skills(job)}

---

## 📝 INSTRUCTIONS POUR OPENCODE

### Pour le CV (cv.md)
Génère un CV optimisé pour cette offre en :
1. Mettant en avant les compétences correspondantes
2. Quantifiant les réalisations pertinentes
3. Adaptant le résumé professionnel au poste
4. Format : Markdown professionnel, 1 page maximum

### Pour la Lettre de Motivation (lettre_motivation.md)
Génère une lettre personnalisée (250-350 mots) en :
1. Mentionnant l'entreprise {job['company']} et le poste {job['title']}
2. Incluant 3 réalisations quantifiées alignées sur l'offre
3. Utilisant un ton professionnel et enthousiaste
4. Concluant par un call to action
"""
    
    def _format_list(self, items):
        if not items:
            return "- Aucun élément"
        return '\n'.join([f"- {item}" for item in items])
    
    def _format_education(self, education):
        if not education:
            return "- Aucune formation renseignée"
        result = []
        for edu in education:
            result.append(f"- **{edu['degree']}** - {edu['school']} ({edu['year']})")
        return '\n'.join(result)
    
    def _format_experience(self, experiences):
        if not experiences:
            return "- Aucune expérience renseignée"
        result = []
        for exp in experiences:
            result.append(f"\n**{exp['title']}** - {exp['company']} ({exp['duration']})")
            for achievement in exp.get('achievements', []):
                result.append(f"  - {achievement}")
        return '\n'.join(result)
    
    def _identify_key_skills(self, job):
        """Identifier les compétences clés à mettre en avant"""
        job_text = (job.get('title', '') + ' ' + job.get('description', '')).lower()
        matched = [
            skill for skill in self.profile.get('skills', [])
            if skill.lower() in job_text
        ]
        if matched:
            return self._format_list(matched[:5])  # Top 5
        else:
            return "- Adapter selon description du poste"

# Script principal
if __name__ == "__main__":
    analyzer = JobAnalyzer()
    
    # Filtrer les jobs
    filtered_jobs = analyzer.filter_jobs(min_score=70)
    
    # Sauvegarder
    analyzer.save_filtered_jobs(filtered_jobs)
    
    # Générer les fichiers context pour OpenCode
    analyzer.generate_context_files(filtered_jobs)
    
    logger.info("Analysis complete!")
```

## Output Attendu

Après exécution :

```
data/jobs_filtered.json          # Jobs filtrés avec scores
output/
  ├── job_184832/
  │   └── context.md              # Contexte complet pour OpenCode
  ├── job_185107/
  │   └── context.md
  └── ...
```

Chaque `context.md` contient TOUT ce dont OpenCode a besoin pour générer le CV et la lettre.
```

---

### 3. generate-applications/SKILL.md

```yaml
---
name: generate-applications
description: Use OpenCode to generate tailored CVs and cover letters by reading context files. Use after analysis.
allowed-tools:
  - view
  - create_file
metadata:
  version: "2.0"
  approach: "LLM-native (no API calls)"
---

# Generate Applications Skill

## Objectif
Lire les fichiers `context.md` et générer des CV + Lettres de motivation personnalisés.

**IMPORTANT**: Ce skill NE fait PAS d'appels API. OpenCode génère directement le contenu.

## Workflow

### Étape 1 : Lister les jobs à traiter

```bash
ls output/job_*/context.md
```

### Étape 2 : Pour chaque job

```bash
# Lire le contexte
cat output/job_184832/context.md

# OpenCode génère maintenant le CV et la LM basés sur ce contexte
```

### Étape 3 : Générer le CV

**Consignes pour OpenCode** :

```
En te basant sur le fichier output/job_184832/context.md :

1. Lis attentivement :
   - Les informations de l'offre (titre, entreprise, secteur)
   - Le profil candidat complet
   - L'analyse de correspondance

2. Génère un CV optimisé au format Markdown :

# [NOM Prénom]
[Email] | [Téléphone] | [LinkedIn] | [Localisation]

## 💼 Résumé Professionnel
[3-4 lignes alignées sur l'offre {job_title} chez {company}]

## 🎯 Compétences Clés
[Liste des compétences pertinentes pour ce poste, en priorité celles matchant]

## 💡 Expérience Professionnelle

### [Titre Poste] - [Entreprise]
*[Dates]*

- [Réalisation 1 quantifiée avec métrique pertinente pour l'offre]
- [Réalisation 2 avec impact mesurable]
- [Réalisation 3 alignée sur les besoins du poste]

[Répéter pour autres expériences pertinentes]

## 🎓 Formation

- **[Diplôme]** - [École] ([Année])
- [Autres diplômes pertinents]

## 🌐 Langues
[Si pertinent pour le poste]

---

**CONTRAINTES STRICTES** :
- Utiliser UNIQUEMENT les informations du profil candidat
- Quantifier TOUTES les réalisations (%, €, nombre, durée)
- Mettre en avant les compétences matchant l'offre
- Format professionnel et ATS-friendly
- 1 page maximum (environ 600 mots)
- Ton : Professionnel et factuel

3. Sauvegarde le résultat dans : output/job_184832/cv.md
```

### Étape 4 : Générer la Lettre de Motivation

**Consignes pour OpenCode** :

```
En te basant sur le même contexte (output/job_184832/context.md) :

Génère une lettre de motivation personnalisée :

---

[Nom Prénom]
[Email] | [Téléphone]
[Localisation]

[Date du jour]

À l'attention de [Entreprise]
Objet : Candidature au poste de [Titre du Poste]

Madame, Monsieur,

[Paragraphe 1 - Accroche]
Présenter l'intérêt pour le poste et l'entreprise. Mentionner comment j'ai découvert l'offre et pourquoi ce poste m'attire particulièrement.

[Paragraphe 2 - Compétence clé #1]
Décrire une compétence majeure alignée sur le poste, avec une réalisation quantifiée démontrant cette expertise. Utiliser des chiffres concrets.

[Paragraphe 3 - Compétence clé #2]
Présenter une deuxième compétence pertinente, avec un exemple de succès chiffré montrant l'impact de mon travail.

[Paragraphe 4 - Compétence clé #3]
Mettre en avant une troisième force, toujours avec des résultats mesurables liés aux besoins de l'entreprise.

[Paragraphe 5 - Conclusion & Call to Action]
Exprimer l'enthousiasme à l'idée de contribuer à [Entreprise]. Proposer un entretien pour discuter de ma candidature plus en détail.

Cordialement,
[Nom Prénom]

---

**CONTRAINTES STRICTES** :
- Longueur : 250-350 mots
- Mentionner obligatoirement : {company} et {job_title}
- 3 réalisations quantifiées minimum
- Ton : Professionnel, enthousiaste mais pas excessif
- Éviter les clichés ("dynamique", "motivé", etc. sans preuves)
- Call to action clair en conclusion

Sauvegarde dans : output/job_184832/lettre_motivation.md
```

### Étape 5 : Automatisation avec Script

Pour traiter plusieurs jobs d'un coup, OpenCode peut créer un script bash :

```bash
#!/bin/bash
# generate_all_applications.sh

echo "Génération des candidatures pour tous les jobs filtrés..."

for context_file in output/job_*/context.md; do
    job_dir=$(dirname "$context_file")
    job_id=$(basename "$job_dir" | sed 's/job_//')
    
    echo "Processing Job ID: $job_id"
    
    # OpenCode lit le context et génère CV + LM
    # (À faire manuellement via OpenCode TUI ou via orchestrator skill)
    
done

echo "Toutes les candidatures générées !"
```

## Notes Importantes

1. **Pas d'API** : OpenCode utilise son LLM intégré, pas d'appel externe
2. **Qualité** : OpenCode a accès au contexte complet, donc génération optimale
3. **Révision** : L'utilisateur peut réviser chaque CV/LM avant postulation
4. **Flexibilité** : Facile de regénérer si besoin

## Validation

Vérifier que chaque dossier `output/job_XXX/` contient :
- ✓ context.md
- ✓ cv.md
- ✓ lettre_motivation.md
```

---

### 4. orchestrator/SKILL.md

```yaml
---
name: orchestrator  
description: Main workflow coordinator. Execute the full pipeline from scraping to application generation.
allowed-tools:
  - bash
  - skill
  - create_file
  - view
metadata:
  version: "2.0"
  workflow: true
---

# Orchestrator Skill

## Objectif
Coordonner l'exécution complète du pipeline de candidature automatisée.

## Workflow Complet

```python
#!/usr/bin/env python3
"""
Orchestrator pour pipeline de candidatures automatisées
"""

import subprocess
import json
import time
from datetime import datetime
from pathlib import Path

class ApplicationOrchestrator:
    def __init__(self):
        self.stats = {
            "start_time": time.time(),
            "total_scraped": 0,
            "total_filtered": 0,
            "total_contexts_created": 0,
            "total_cvs_generated": 0,
            "total_lms_generated": 0,
            "failures": []
        }
    
    def run_pipeline(self):
        """Exécuter le pipeline complet"""
        
        print("=" * 60)
        print("🚀 PORTAL JOB MADAGASCAR - PIPELINE D'AUTOMATISATION")
        print("=" * 60)
        
        # PHASE 1 : SCRAPING
        print("\n📡 PHASE 1/4 : SCRAPING DES OFFRES")
        print("-" * 60)
        try:
            result = subprocess.run(
                ["python", "src/scraper.py"],
                capture_output=True,
                text=True,
                check=True
            )
            print(result.stdout)
            
            # Lire les résultats
            with open('data/jobs_raw.json', 'r') as f:
                data = json.load(f)
                self.stats['total_scraped'] = data['total_jobs']
            
            print(f"✅ Scraping terminé : {self.stats['total_scraped']} offres")
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Erreur scraping : {e}")
            self.stats['failures'].append({"phase": "scraping", "error": str(e)})
            return
        
        # PHASE 2 : ANALYSE & FILTRAGE
        print("\n🎯 PHASE 2/4 : ANALYSE ET FILTRAGE")
        print("-" * 60)
        try:
            result = subprocess.run(
                ["python", "src/analyzer.py"],
                capture_output=True,
                text=True,
                check=True
            )
            print(result.stdout)
            
            # Lire les résultats
            with open('data/jobs_filtered.json', 'r') as f:
                data = json.load(f)
                self.stats['total_filtered'] = data['total_filtered']
            
            # Compter les contextes créés
            context_files = list(Path('output').glob('job_*/context.md'))
            self.stats['total_contexts_created'] = len(context_files)
            
            print(f"✅ Filtrage terminé : {self.stats['total_filtered']} offres retenues")
            print(f"✅ Contextes créés : {self.stats['total_contexts_created']}")
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Erreur analyse : {e}")
            self.stats['failures'].append({"phase": "analysis", "error": str(e)})
            return
        
        # PHASE 3 : GÉNÉRATION CV/LM
        print("\n📝 PHASE 3/4 : GÉNÉRATION DES CANDIDATURES")
        print("-" * 60)
        print("⚠️  Cette phase nécessite l'intervention d'OpenCode")
        print("")
        print("🤖 OpenCode doit maintenant :")
        print("   1. Lire chaque fichier output/job_*/context.md")
        print("   2. Générer cv.md pour chaque job")
        print("   3. Générer lettre_motivation.md pour chaque job")
        print("")
        print("💡 Tu peux utiliser le skill 'generate-applications'")
        print("   ou traiter les jobs un par un.")
        print("")
        
        # Attendre confirmation utilisateur
        input("Appuie sur ENTER quand les CV/LM sont générés...")
        
        # Vérifier les fichiers générés
        cv_files = list(Path('output').glob('job_*/cv.md'))
        lm_files = list(Path('output').glob('job_*/lettre_motivation.md'))
        
        self.stats['total_cvs_generated'] = len(cv_files)
        self.stats['total_lms_generated'] = len(lm_files)
        
        print(f"✅ CVs générés : {self.stats['total_cvs_generated']}")
        print(f"✅ Lettres générées : {self.stats['total_lms_generated']}")
        
        # PHASE 4 : POSTULATION (DRY RUN)
        print("\n📨 PHASE 4/4 : POSTULATION (DRY_RUN)")
        print("-" * 60)
        print("⚠️  Mode DRY_RUN activé (simulation uniquement)")
        print("")
        
        # Pour chaque job avec CV et LM
        applications_sent = 0
        for job_dir in Path('output').glob('job_*'):
            cv_path = job_dir / 'cv.md'
            lm_path = job_dir / 'lettre_motivation.md'
            
            if cv_path.exists() and lm_path.exists():
                job_id = job_dir.name.replace('job_', '')
                print(f"   🟢 [DRY_RUN] Simulation candidature job_{job_id}")
                applications_sent += 1
                
                # En mode réel, appeler apply.py ici
                # subprocess.run(["python", "src/apply.py", job_id])
        
        self.stats['total_applications_sent'] = applications_sent
        
        # RÉSUMÉ FINAL
        print("\n" + "=" * 60)
        print("📊 RÉSUMÉ FINAL")
        print("=" * 60)
        
        duration = time.time() - self.stats['start_time']
        
        print(f"""
🔢 Statistiques :
   - Offres scrapées       : {self.stats['total_scraped']}
   - Offres filtrées       : {self.stats['total_filtered']}
   - Contextes créés       : {self.stats['total_contexts_created']}
   - CVs générés          : {self.stats['total_cvs_generated']}
   - Lettres générées     : {self.stats['total_lms_generated']}
   - Candidatures (DRY)   : {self.stats['total_applications_sent']}
   
⏱️  Durée totale         : {duration:.2f}s
   
{'❌ Erreurs : ' + str(len(self.stats['failures'])) if self.stats['failures'] else '✅ Aucune erreur'}
""")
        
        # Sauvegarder le rapport
        self.save_report()
        
        print("🎉 Pipeline terminé avec succès !")
        print("=" * 60)
    
    def save_report(self):
        """Sauvegarder le rapport d'exécution"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "statistics": self.stats,
            "duration_seconds": time.time() - self.stats['start_time']
        }
        
        with open('data/pipeline_report.json', 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

if __name__ == "__main__":
    orchestrator = ApplicationOrchestrator()
    orchestrator.run_pipeline()
```

## Utilisation

### Via Python
```bash
python src/orchestrator.py
```

### Via OpenCode
```
Dans le TUI OpenCode :
/skill use orchestrator

Puis suivre les instructions
```

## Ordre d'Exécution

1. ✅ **Scraping** (automatique)
2. ✅ **Filtrage** (automatique)
3. ⚠️  **Génération CV/LM** (semi-automatique, OpenCode intervient)
4. ✅ **Postulation** (DRY_RUN par défaut)

## Notes

- Le pipeline peut être interrompu et repris à n'importe quelle phase
- Les données sont sauvegardées à chaque étape
- Mode DRY_RUN par défaut pour la sécurité
```

---

## FICHIERS DE CONFIGURATION

### templates/candidate_profile.json

```json
{
  "personal_info": {
    "name": "Rakoto Jean",
    "email": "rakoto.jean@example.com",
    "phone": "+261 34 12 345 67",
    "linkedin": "linkedin.com/in/rakotojean",
    "location": "Antananarivo, Madagascar"
  },
  "skills": [
    "Python",
    "Django",
    "React",
    "PostgreSQL",
    "Docker",
    "Git",
    "REST API",
    "JavaScript",
    "HTML/CSS",
    "Agile/Scrum"
  ],
  "years_experience": 5,
  "preferred_locations": [
    "Antananarivo",
    "Remote",
    "Télétravail"
  ],
  "preferred_contracts": [
    "CDI",
    "CDD"
  ],
  "preferred_sectors": [
    "Informatique",
    "web",
    "tech"
  ],
  "education": [
    {
      "degree": "Master en Informatique",
      "school": "Université d'Antananarivo",
      "year": 2019
    },
    {
      "degree": "Licence en Mathématiques-Informatique",
      "school": "Université d'Antananarivo",
      "year": 2017
    }
  ],
  "experience": [
    {
      "title": "Développeur Full Stack Senior",
      "company": "TechMada SARL",
      "duration": "2021-2024 (3 ans)",
      "achievements": [
        "Développé une plateforme e-commerce utilisée par 15 000+ utilisateurs actifs",
        "Réduit le temps de chargement de 60% via optimisations backend",
        "Formé et encadré 4 développeurs juniors",
        "Migré l'infrastructure vers Docker, réduisant les coûts de 30%"
      ]
    },
    {
      "title": "Développeur Backend",
      "company": "WebSolutions Madagascar",
      "duration": "2019-2021 (2 ans)",
      "achievements": [
        "Construit 12 APIs REST pour clients B2B",
        "Automatisé les tests unitaires, augmentant la couverture à 85%",
        "Participé à la refonte d'une application legacy Django"
      ]
    }
  ],
  "languages": [
    {"language": "Français", "level": "Courant"},
    {"language": "Anglais", "level": "Professionnel"},
    {"language": "Malagasy", "level": "Natif"}
  ],
  "certifications": [
    "AWS Certified Developer - Associate (2023)",
    "Python Professional Certificate (2020)"
  ]
}
```

### .env.example

```bash
# ================================
# CONFIGURATION APPLICATION
# ================================

# Mode de fonctionnement
DRY_RUN=True
LOG_LEVEL=INFO

# ================================
# INFORMATIONS CANDIDAT
# ================================
CANDIDATE_NAME=Rakoto Jean
CANDIDATE_EMAIL=rakoto.jean@example.com
CANDIDATE_PHONE=+261341234567

# ================================
# CREDENTIALS PORTAL JOB (si login requis)
# ================================
PORTAL_EMAIL=
PORTAL_PASSWORD=

# ================================
# SCRAPING CONFIG
# ================================
# Nombre de pages max (vide = toutes)
MAX_PAGES=
# Délai entre requêtes (secondes)
MIN_DELAY=2
MAX_DELAY=4

# ================================
# FILTRAGE
# ================================
MIN_SCORE=70

# ================================
# OPENCODE (pas nécessaire si génération manuelle)
# ================================
# Laisser vide, OpenCode gère lui-même
```

### requirements.txt

```txt
beautifulsoup4==4.12.3
requests==2.31.0
python-dotenv==1.0.0
lxml==5.1.0
playwright==1.41.0  # Optionnel, si besoin futur
```

### README.md

```markdown
# 🤖 Portal Job Madagascar - Automatisation de Candidatures

Pipeline automatisé pour scraper, analyser et postuler aux offres d'emploi sur Portal Job Madagascar.

## 🎯 Fonctionnalités

- ✅ Scraping respectueux (robots.txt, delays)
- ✅ Filtrage intelligent basé sur score de matching
- ✅ Génération automatique de CV personnalisés
- ✅ Génération de lettres de motivation ciblées
- ✅ Mode DRY_RUN pour tests
- ✅ Logging complet

## 📋 Prérequis

- Python 3.11+
- OpenCode CLI
- Compte Portal Job Madagascar (optionnel)

## 🚀 Installation

1. **Cloner le projet**
```bash
git clone <repo>
cd workspace
```

2. **Installer les dépendances**
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

pip install -r requirements.txt
```

3. **Configuration**
```bash
cp .env.example .env
# Éditer .env avec vos informations
```

4. **Créer les dossiers**
```bash
mkdir -p data logs output
```

5. **Personnaliser votre profil**
```bash
# Éditer templates/candidate_profile.json
nano templates/candidate_profile.json
```

## 🎬 Utilisation

### Option 1 : Via Orchestrator (Recommandé)

```bash
# Dans OpenCode TUI
opencode
/skill use orchestrator
```

### Option 2 : Étape par Étape

```bash
# 1. Scraper les offres
python src/scraper.py

# 2. Analyser et filtrer
python src/analyzer.py

# 3. Générer CV/LM (via OpenCode)
# Dans OpenCode :
/skill use generate-applications

# 4. Postuler (DRY_RUN)
# À venir...
```

## 📁 Structure des Fichiers

```
workspace/
├── data/
│   ├── jobs_raw.json          # Toutes les offres scrapées
│   ├── jobs_filtered.json     # Offres filtrées (score >= 70)
│   └── pipeline_report.json   # Rapport d'exécution
│
├── output/
│   ├── job_184832/
│   │   ├── context.md         # Contexte pour OpenCode
│   │   ├── cv.md              # CV généré
│   │   └── lettre_motivation.md
│   └── ...
│
└── logs/
    └── applications.log       # Logs détaillés
```

## ⚙️ Configuration

### Scoring (analyzer.py)

```python
Score = Compétences (40) 
      + Localisation (20) 
      + Type contrat (20) 
      + Secteur (10) 
      + Urgence/Deadline (10)

Seuil par défaut : 70/100
```

### Personnalisation

Éditer `templates/candidate_profile.json` :
- Compétences
- Expériences
- Formation
- Préférences

## 🛡️ Sécurité

- ✅ Respect robots.txt
- ✅ Rate limiting (2-4s entre requêtes)
- ✅ Mode DRY_RUN par défaut
- ✅ Pas de credentials hardcodés
- ✅ Logs complets

## 📊 Résultats Typiques

```
Offres scrapées       : 8250
Offres filtrées       : 127 (score >= 70)
Contextes créés       : 127
CVs générés          : 127
Lettres générées     : 127
Candidatures (DRY)   : 127
```

## 🐛 Dépannage

### Problème : Scraper bloqué
```bash
# Vérifier robots.txt
curl https://www.portaljob-madagascar.com/robots.txt

# Augmenter les délais dans .env
MIN_DELAY=3
MAX_DELAY=6
```

### Problème : Pas d'offres filtrées
```bash
# Baisser le seuil dans .env
MIN_SCORE=60

# Ou enrichir votre profil dans candidate_profile.json
```

## 📝 TODO

- [ ] Module de postulation réelle (apply.py)
- [ ] Support multi-profils
- [ ] Dashboard de suivi
- [ ] Intégration email de confirmation
- [ ] Tests unitaires

## 📄 Licence

MIT

## 👤 Auteur

[Votre Nom]
```

---

## COMMANDES RAPIDES

```bash
# Installation complète
git clone <repo> && cd workspace
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

# Personnaliser
nano templates/candidate_profile.json
nano .env

# Lancer le pipeline
opencode
/skill use orchestrator

# Ou manuel
python src/scraper.py
python src/analyzer.py
# Puis utiliser OpenCode pour génération
```

---

## RÉSUMÉ DES MODIFICATIONS

### ✅ Ce qui a changé vs version originale

1. **Plus d'appels API Anthropic** dans Python
   - Les scripts Python extraient et préparent les données
   - OpenCode génère le contenu (CV/LM)

2. **Nouveau dossier `/output/`**
   - Contient les contextes pour chaque job
   - OpenCode lit ces fichiers et génère les documents

3. **BeautifulSoup au lieu de Playwright**
   - Portal Job est un site statique HTML
   - Plus rapide et moins de ressources

4. **Skill `generate-applications`**
   - Remplace `generate-cv` et `generate-lm`
   - Workflow adapté à OpenCode

5. **Meilleur scoring**
   - Algorithme plus précis
   - Prise en compte urgence/deadline

### 🎯 Avantages de cette approche

1. **Simplicité** : Moins de code Python complexe
2. **Puissance** : OpenCode a le contexte complet
3. **Flexibilité** : Facile de régénérer si besoin
4. **Débogage** : Les fichiers context.md sont lisibles
5. **Pas de coûts API** : OpenCode utilise son LLM intégré

---

Commence maintenant. Structure proprement. Produis le code complet.
