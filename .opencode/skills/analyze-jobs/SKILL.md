---
name: analyze-jobs
description: Filter and score job listings based on candidate profile. Applies strict filtering for sector (Informatique/Web) and contract type (CDI/Freelance).
allowed-tools:
  - bash
  - read
  - write
  - glob
metadata:
  version: "1.0"
  filters: "strict (Informatique/Web + CDI/Freelance)"
---

# Analyze Jobs Skill

## Objectif
Filtrer et scorer les offres selon le profil candidat, puis générer les fichiers de contexte pour OpenCode.

## Filtres Stricts

### Secteur
- Informatique
- Web

### Type de contrat
- CDI
- Freelance

## Scoring (0-100)

| Critère | Points |
|---------|--------|
| Compétences matchées | 40 max |
| Localisation | 20 max |
| Type contrat | 20 max |
| Secteur | 10 max |
| Urgence/Deadline | 10 max |

Seuil: **70/100** + match strict secteur/contrat

## Utilisation

```bash
cd /mnt/c/--03_project_feature/portal-job-scraper
python src/analyzer.py
```

## Output

**1. jobs_filtered.json** (offres filtrées)
```json
{
  "filtered_at": "2026-02-16T10:35:00",
  "total_filtered": 127,
  "min_score": 70,
  "max_score": 95,
  "jobs": [...]
}
```

**2. context.md** (pour chaque job)
```
output/
├── job_184832/
│   └── context.md    ← Contexte pour OpenCode
├── job_185107/
│   └── context.md
└── ...
```

## Commandes de vérification

```bash
# Compter les jobs filtrés
cat data/jobs_filtered.json | jq '.total_filtered'

# Voir le meilleur score
cat data/jobs_filtered.json | jq '.max_score'

# Lister les contextes
ls output/job_*/context.md | wc -l
```

## Notes

- Le filtre strict (secteur + contrat) est appliqué AVANT le score
- Seuls les jobs avec score ≥ 70 ET match strict sont retenus
- Chaque context.md contient TOUT le contexte pour générer CV/LM
