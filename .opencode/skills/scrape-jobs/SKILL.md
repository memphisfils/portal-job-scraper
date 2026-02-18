---
name: scrape-jobs
description: Scrape job listings from Portal Job Madagascar using BeautifulSoup. Extract all jobs from ~550 pages with respect to robots.txt and rate limiting.
allowed-tools:
  - bash
  - read
  - write
  - glob
metadata:
  version: "1.0"
  target: "Portal Job Madagascar"
  tech: "BeautifulSoup4"
---

# Scrape Jobs Skill

## Objectif
Extraire TOUTES les offres d'emploi de Portal Job Madagascar de manière respectueuse et éthique.

## Utilisation

### Commandes disponibles

**Test (2 pages)**:
```bash
cd /mnt/c/--03_project_feature/portal-job-scraper
MAX_PAGES=2 python src/scraper.py
```

**Production (toutes pages)**:
```bash
python src/scraper.py
```

**Vérifier les résultats**:
```bash
cat data/jobs_raw.json | jq '.total_jobs'
```

## Fonctionnalités

- ✅ Respect robots.txt
- ✅ Rate limiting (2-4s entre requêtes)
- ✅ Gestion pagination (~550 pages)
- ✅ Extraction: titre, entreprise, contrat, secteur, localisation, deadline, urgenc
- ✅ Logging complet dans logs/applications.log
- ✅ Mode DRY_RUN via .env

## Output

Fichier: `data/jobs_raw.json`
```json
{
  "scraped_at": "2026-02-16T10:30:00",
  "total_jobs": 8250,
  "jobs": [
    {
      "job_id": "184832",
      "title": "Développeur Python",
      "company": "TechMada",
      "contract_type": "CDI",
      "sector": "Informatique / Web",
      ...
    }
  ]
}
```

## Notes

- Le scraper utilise BeautifulSoup4 (pas Playwright)
- Chaque requête est délayée de 2-4 secondes
- Les erreurs sont journalisées mais ne stoppent pas le scraping
