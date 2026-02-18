# 🚀 GUIDE DE DÉMARRAGE RAPIDE

## ⏱️ Installation en 5 Minutes

### Étape 1 : Préparer l'Environnement
```bash
# Créer le dossier workspace
mkdir -p portal-job-automation
cd portal-job-automation

# Créer les sous-dossiers
mkdir -p .opencode/skills/{scrape-jobs,analyze-jobs,generate-applications,orchestrator}
mkdir -p src data output templates logs
```

### Étape 2 : Créer les Fichiers de Base

**requirements.txt**
```bash
cat > requirements.txt << 'EOF'
beautifulsoup4==4.12.3
requests==2.31.0
python-dotenv==1.0.0
lxml==5.1.0
EOF
```

**.env**
```bash
cat > .env << 'EOF'
DRY_RUN=True
LOG_LEVEL=INFO
CANDIDATE_NAME=Votre Nom
CANDIDATE_EMAIL=votre.email@example.com
CANDIDATE_PHONE=+261341234567
MIN_DELAY=2
MAX_DELAY=4
MIN_SCORE=70
MAX_PAGES=2
EOF
```

**templates/candidate_profile.json**
```bash
cat > templates/candidate_profile.json << 'EOF'
{
  "personal_info": {
    "name": "Votre Nom",
    "email": "votre.email@example.com",
    "phone": "+261 34 12 34 567",
    "linkedin": "linkedin.com/in/votre-profil",
    "location": "Antananarivo, Madagascar"
  },
  "skills": [
    "Python",
    "JavaScript",
    "React",
    "Django"
  ],
  "years_experience": 3,
  "preferred_locations": [
    "Antananarivo",
    "Remote"
  ],
  "preferred_contracts": [
    "CDI",
    "CDD"
  ],
  "preferred_sectors": [
    "Informatique",
    "web"
  ],
  "education": [
    {
      "degree": "Master en Informatique",
      "school": "Université d'Antananarivo",
      "year": 2021
    }
  ],
  "experience": [
    {
      "title": "Développeur Full Stack",
      "company": "TechMada",
      "duration": "2021-2024",
      "achievements": [
        "Développé 5 applications web utilisées par 10k+ utilisateurs",
        "Réduit les temps de chargement de 40%"
      ]
    }
  ]
}
EOF
```

### Étape 3 : Installer Python
```bash
# Créer environnement virtuel
python3 -m venv venv

# Activer (Linux/Mac)
source venv/bin/activate

# Activer (Windows)
# venv\Scripts\activate

# Installer dépendances
pip install -r requirements.txt
```

### Étape 4 : Copier les Scripts

Utilisez les fichiers `OPENCODE_PROMPT_FINAL.md` pour créer :
- `src/scraper.py` (voir PHASE 1 du document)
- `src/analyzer.py` (voir PHASE 2 du document)

Ou utilisez cette commande pour récupérer un template minimal :

```bash
# Scraper minimal (à adapter)
cat > src/scraper.py << 'EOF'
import requests
from bs4 import BeautifulSoup
import json
import time
import random
from pathlib import Path
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class PortalJobScraper:
    BASE_URL = "https://www.portaljob-madagascar.com"
    JOBS_LIST_URL = f"{BASE_URL}/emploi/liste"
    
    def __init__(self):
        self.session = requests.Session()
        self.jobs = []
    
    def scrape_page(self, page_num=1):
        url = self.JOBS_LIST_URL if page_num == 1 else f"{self.JOBS_LIST_URL}/page/{page_num}"
        logger.info(f"Scraping page {page_num}...")
        
        response = self.session.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # TODO: Adapter les sélecteurs selon structure réelle
        job_cards = soup.find_all('div', class_='job-item')
        logger.info(f"Found {len(job_cards)} jobs")
        
        return job_cards
    
    def save_to_json(self):
        Path('data').mkdir(exist_ok=True)
        output = {"total_jobs": len(self.jobs), "jobs": self.jobs}
        
        with open('data/jobs_raw.json', 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(self.jobs)} jobs to data/jobs_raw.json")

if __name__ == "__main__":
    scraper = PortalJobScraper()
    # TODO: Implémenter la logique complète
    logger.info("Scraper ready!")
EOF
```

### Étape 5 : Premier Test
```bash
# Test rapide (2 pages seulement)
python src/scraper.py

# Vérifier le résultat
cat data/jobs_raw.json | head -20
```

---

## 📋 CHECKLIST DE DÉMARRAGE

### Avant de Lancer
- [ ] ✅ Profil candidat personnalisé dans `templates/candidate_profile.json`
- [ ] ✅ `.env` configuré avec vos informations
- [ ] ✅ Environnement virtuel Python activé
- [ ] ✅ Dépendances installées (`pip list`)
- [ ] ✅ Dossiers créés (data, output, logs)
- [ ] ✅ MAX_PAGES=2 dans .env (pour test)

### Premier Run
- [ ] ✅ Scraping test (2 pages) → `data/jobs_raw.json`
- [ ] ✅ Vérifier les données extraites
- [ ] ✅ Ajuster les sélecteurs HTML si nécessaire
- [ ] ✅ Filtrage test → `data/jobs_filtered.json`
- [ ] ✅ Vérifier les contextes → `output/job_*/context.md`
- [ ] ✅ Tester génération avec OpenCode (1 job)

### Production
- [ ] ✅ Retirer MAX_PAGES de .env (scraping complet)
- [ ] ✅ Lancer scraping complet
- [ ] ✅ Vérifier les logs → `logs/applications.log`
- [ ] ✅ Génération CV/LM via OpenCode
- [ ] ✅ Revue manuelle des documents
- [ ] ✅ Décider si postulation automatique

---

## 🎯 COMMANDES ESSENTIELLES

### Scraping
```bash
# Test (2 pages)
MAX_PAGES=2 python src/scraper.py

# Production (toutes les pages)
python src/scraper.py

# Avec logs détaillés
LOG_LEVEL=DEBUG python src/scraper.py
```

### Analyse
```bash
# Filtrage standard (score >= 70)
python src/analyzer.py

# Avec seuil personnalisé
MIN_SCORE=60 python src/analyzer.py
```

### Vérifications
```bash
# Compter les jobs scrapés
cat data/jobs_raw.json | jq '.total_jobs'

# Compter les jobs filtrés
cat data/jobs_filtered.json | jq '.total_filtered'

# Lister les contextes créés
ls output/job_*/context.md | wc -l

# Voir le meilleur score
cat data/jobs_filtered.json | jq '.jobs[0].score'

# Afficher les top 5 jobs
cat data/jobs_filtered.json | jq '.jobs[:5] | .[] | {title, company, score}'
```

### Logs
```bash
# Suivre les logs en temps réel
tail -f logs/applications.log

# Chercher les erreurs
grep ERROR logs/applications.log

# Statistiques de scraping
grep "Scraping page" logs/applications.log | wc -l
```

---

## 🔧 PERSONNALISATION RAPIDE

### Changer le Seuil de Score
```bash
# Dans .env
MIN_SCORE=60  # Plus permissif
# ou
MIN_SCORE=80  # Plus strict
```

### Limiter les Secteurs
```bash
# Dans templates/candidate_profile.json
"preferred_sectors": [
  "Informatique",
  "web",
  "Marketing"
]
```

### Tester un Secteur Spécifique
```bash
# Modifier temporairement scraper.py pour tester un secteur
# URL: https://www.portaljob-madagascar.com/emploi/liste/secteur/informatique-web
```

---

## 🐛 PROBLÈMES COURANTS

### Problème 1 : "No module named 'bs4'"
```bash
# Solution
pip install beautifulsoup4
```

### Problème 2 : "Permission denied" sur logs/
```bash
# Solution
mkdir -p logs
chmod 755 logs
```

### Problème 3 : Pas de jobs extraits
```bash
# Vérifier la structure HTML
python -c "
import requests
from bs4 import BeautifulSoup
r = requests.get('https://www.portaljob-madagascar.com/emploi/liste')
soup = BeautifulSoup(r.content, 'html.parser')
print(soup.prettify()[:2000])
"
```

### Problème 4 : Rate limited par le site
```bash
# Augmenter les délais dans .env
MIN_DELAY=3
MAX_DELAY=6
```

### Problème 5 : Aucun job filtré
```bash
# Baisser le seuil
MIN_SCORE=50

# Ou vérifier votre profil
cat templates/candidate_profile.json | jq '.skills'
```

---

## 📈 OPTIMISATIONS

### Scraping Plus Rapide (Attention !)
```bash
# Réduire délais (risque de blocage)
MIN_DELAY=1
MAX_DELAY=2
```

### Filtrage Plus Intelligent
```python
# Dans analyzer.py, ajuster les poids :
skill_score = (len(matched_skills) / len(profile['skills'])) * 50  # Au lieu de 40
```

### Contextes Plus Riches
```python
# Dans analyzer.py, ajouter des sections au context.md
# Exemple: analyse de sentiment, mots-clés, etc.
```

---

## 🎓 RESSOURCES

### Documentation Portal Job
- Site: https://www.portaljob-madagascar.com
- Mentions légales: https://www.portaljob-madagascar.com/page/mentions-legales

### Documentation Technique
- BeautifulSoup: https://www.crummy.com/software/BeautifulSoup/bs4/doc/
- Requests: https://docs.python-requests.org/
- OpenCode: (documentation dans vos skills)

### Exemples de Profils
```json
// Développeur Junior
{
  "skills": ["Python", "HTML", "CSS", "JavaScript"],
  "years_experience": 1,
  "preferred_contracts": ["Stage", "CDD", "CDI"]
}

// Commercial Senior
{
  "skills": ["Vente", "Négociation", "CRM", "Prospection"],
  "years_experience": 8,
  "preferred_contracts": ["CDI"],
  "preferred_sectors": ["Commercial"]
}
```

---

## 💡 CONSEILS PRO

### 1. Testez TOUJOURS avec MAX_PAGES=2 d'abord
Évite de scraper 8000 offres pour découvrir un bug ensuite.

### 2. Vérifiez robots.txt manuellement
```bash
curl https://www.portaljob-madagascar.com/robots.txt
```

### 3. Gardez DRY_RUN=True jusqu'à validation complète
Ne postulez jamais sans avoir vérifié les documents.

### 4. Sauvegardez vos données
```bash
# Backup avant chaque run
cp -r data data_backup_$(date +%Y%m%d)
```

### 5. Logs = Votre Meilleur Ami
```bash
# Toujours vérifier les logs après un run
tail -50 logs/applications.log
```

---

## 🎉 VOUS ÊTES PRÊT !

### Commande Ultime (Tout en Un)
```bash
#!/bin/bash
# run_all.sh

echo "🚀 Démarrage du pipeline..."

# 1. Scraping
echo "📡 Phase 1: Scraping..."
python src/scraper.py
if [ $? -ne 0 ]; then
    echo "❌ Erreur scraping"
    exit 1
fi

# 2. Analyse
echo "🎯 Phase 2: Analyse..."
python src/analyzer.py
if [ $? -ne 0 ]; then
    echo "❌ Erreur analyse"
    exit 1
fi

# 3. Stats
echo "📊 Résultats:"
echo "  - Jobs scrapés: $(cat data/jobs_raw.json | jq '.total_jobs')"
echo "  - Jobs filtrés: $(cat data/jobs_filtered.json | jq '.total_filtered')"
echo "  - Contextes créés: $(ls output/job_*/context.md 2>/dev/null | wc -l)"

echo ""
echo "✅ Pipeline terminé !"
echo "👉 Utilisez OpenCode pour générer les CV/LM"
```

Rendez-le exécutable et lancez :
```bash
chmod +x run_all.sh
./run_all.sh
```

---

**C'est parti ! 🎯**

Bon courage avec votre automatisation de candidatures !
