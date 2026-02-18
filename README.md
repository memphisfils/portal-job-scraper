# Portal Job Madagascar - Automatisation de Candidatures

Pipeline automatisé pour scraper, analyser et postuler aux offres d'emploi sur Portal Job Madagascar.

## Fonctionnalités

- Scraping respectueux (robots.txt, delays)
- Filtrage intelligent (score ≥70 + secteur: Informatique/Web + contrat: CDI/Freelance)
- Génération automatique CV (HTML → PDF via WeasyPrint)
- Génération lettres de motivation personnalisées
- Mode DRY_RUN pour tests
- Logging complet

## Prérequis

- Python 3.11+
- weasyprint (pour PDF)

## Installation

```bash
# Cloner le projet
cd /mnt/c/--03_project_feature/portal-job-scraper

# Créer environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate     # Windows

# Installer dépendances
pip install -r requirements.txt
```

## Configuration

### .env
```bash
DRY_RUN=True          # True = simulation
MIN_SCORE=70          # Seuil de filtrage
MIN_DELAY=2           # Délai min entre requêtes
MAX_DELAY=4           # Délai max entre requêtes
```

### Profil Candidat
Éditer `templates/candidate_profile.json` avec vos informations.

## Utilisation

### Phase 1: Scraping
```bash
python src/scraper.py
# ou pour test (2 pages)
MAX_PAGES=2 python src/scraper.py
```

### Phase 2: Analyse & Filtrage
```bash
python src/analyzer.py
```

### Phase 3: Génération CV
```bash
python src/cv_generator.py --job-id 184832
```

### Phase 4: Postulation
```bash
# DRY_RUN (simulation)
python src/portal_apply.py --dry-run

# Réel (attention!)
python src/portal_apply.py
```

## Structure

```
portal-job-scraper/
├── src/
│   ├── scraper.py         # Extraction jobs
│   ├── analyzer.py        # Scoring & filtrage
│   ├── cv_generator.py   # CV HTML → PDF
│   ├── portal_apply.py    # Soumission
│   ├── config.py         # Configuration
│   └── utils.py          # Helpers
├── data/
│   ├── jobs_raw.json     # Jobs scrapés
│   └── jobs_filtered.json
├── output/
│   └── job_{id}/
│       ├── context.md
│       ├── cv.pdf
│       └── lettre_motivation.md
├── templates/
│   ├── candidate_profile.json
│   └── cv_template.html
├── logs/
│   └── applications.log
├── .env
└── requirements.txt
```

## Filtres

- **Secteur**: Informatique, Web
- **Contrat**: CDI, Freelance
- **Score**: ≥70/100

## Scoring

| Critère | Points |
|---------|--------|
| Compétences | 40 |
| Localisation | 20 |
| Contrat | 20 |
| Secteur | 10 |
| Urgence | 10 |

## Tips

- Tester avec `MAX_PAGES=2` d'abord
- Vérifier les logs: `tail -f logs/applications.log`
- DRY_RUN=True jusqu'à validation complète
