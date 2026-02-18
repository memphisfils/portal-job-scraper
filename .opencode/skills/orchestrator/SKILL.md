---
name: orchestrator
description: Main workflow coordinator. Execute the full pipeline from scraping to application submission.
allowed-tools:
  - bash
  - skill
  - read
  - write
  - glob
metadata:
  version: "1.0"
  workflow: "full-pipeline"
---

# Orchestrator Skill

## Objectif
Coordonner l'exécution complète du pipeline de candidature automatisée.

## Pipeline Complet

```
┌─────────────────────────────────────────────────────┐
│ PHASE 1: SCRAPING                                   │
│ python src/scraper.py                               │
│ → data/jobs_raw.json                                │
└────────────────┬────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────┐
│ PHASE 2: ANALYSE                                    │
│ python src/analyzer.py                              │
│ → data/jobs_filtered.json                           │
│ → output/job_*/context.md                           │
└────────────────┬────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────┐
│ PHASE 3: GÉNÉRATION CV/LM                          │
│ python src/cv_generator.py                          │
│ → output/job_*/cv.pdf                               │
│ + OpenCode génère lettre_motivation.md              │
└────────────────┬────────────────────────────────────┘
                 ↓
┌─────────────────────────────────────────────────────┐
│ PHASE 4: POSTULATION                                │
│ python src/portal_apply.py --dry-run                │
│ → Simulation / Application réelle                   │
└─────────────────────────────────────────────────────┘
```

## Utilisation

### Option 1: Pipeline complet

```bash
cd /mnt/c/--03_project_feature/portal-job-scraper

# Phase 1: Scrape
python src/scraper.py

# Phase 2: Analyse
python src/analyzer.py

# Phase 3: Génération CV (pour chaque job)
python src/cv_generator.py

# Phase 4: Postulation (DRY_RUN)
python src/portal_apply.py --dry-run
```

### Option 2: Via OpenCode Skills

```
/skill use scrape-jobs
/skill use analyze-jobs
/skill use generate-applications
```

## Commandes de Vérification

```bash
# Jobs scrapés
cat data/jobs_raw.json | jq '.total_jobs'

# Jobs filtrés
cat data/jobs_filtered.json | jq '.total_filtered'

# Contextes créés
ls output/job_*/context.md | wc -l

# CVs générés
ls output/job_*/cv.pdf | wc -l

# Lettres générées
ls output/job_*/lettre_motivation.md | wc -l
```

## Configuration

Vérifier `.env`:
```bash
DRY_RUN=True          # True = simulation
MIN_SCORE=70          # Seuil de filtrage
MIN_DELAY=2           # Délai min entre requêtes
MAX_DELAY=4           # Délai max entre requêtes
```

## Résumé Statistiques

Après exécution complète:
- Jobs scrapés: ~8000
- Jobs filtrés: ~100-200
- CVs générés: = jobs filtrés
- Lettres générées: = jobs filtrés
- Candidatures: = jobs avec CV+LM

## Notes

- DRY_RUN=True par défaut (sécurité)
- Phase 3 nécessite OpenCode pour les lettres
- Phase 4 peut être exécutée séparément
