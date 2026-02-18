---
name: generate-applications
description: Generate personalized CVs (HTML→PDF via WeasyPrint) and cover letters for filtered jobs. Reads context.md and outputs cv.pdf + lettre_motivation.md
allowed-tools:
  - bash
  - read
  - write
  - glob
metadata:
  version: "1.0"
  cv_format: "HTML → PDF (WeasyPrint)"
  lm_format: "Markdown"
---

# Generate Applications Skill

## Objectif
Générer des CV personnalisés (PDF) et lettres de motivation pour chaque offre filtrée.

## Workflow

### Étape 1: Lister les jobs

```bash
ls output/job_*/context.md
```

### Étape 2: Lire le contexte

```bash
cat output/job_184832/context.md
```

### Étape 3: Générer CV PDF

```bash
cd /mnt/c/--03_project_feature/portal-job-scraper
python src/cv_generator.py --job-id 184832
```

**Output**: `output/job_184832/cv.pdf`

### Étape 4: Générer Lettre de Motivation

Pour chaque job, créer `output/job_{id}/lettre_motivation.md` en utilisant le contexte.

## Format CV

- **Template**: `templates/cv_template.html` (Jinja2)
- **Conversion**: HTML → PDF via WeasyPrint
- **Style**: Professionnel A4

## Format Lettre de Motivation

- **Format**: Markdown
- **Longueur**: 250-350 mots
- **Contenu**:
  - Accroche personnalisée (entreprise + poste)
  - 3 réalisations quantifiées
  - Call to action

## Commandes

**Générer un CV**:
```bash
python src/cv_generator.py --job-id 184832
```

**Générer tous les CVs**:
```bash
python src/cv_generator.py  # Mode interactif
```

**Vérifier les CVs générés**:
```bash
ls output/job_*/cv.pdf | wc -l
```

## Exemple Lettre de Motivation

```
[Nom Prénom]
[Email] | [Téléphone]
[Localisation]

[Date]

À l'attention de [Entreprise]
Objet : Candidature au poste de [Titre du Poste]

Madame, Monsieur,

[Paragraphe 1 - Accroche]
Je suis particulièrement intéressé par le poste de [Titre] au sein de [Entreprise]...

[Paragraphe 2 - Compétence clé 1]
Ma première réalisation pertinente...

[Paragraphe 3 - Compétence clé 2]
Ma deuxième réalisation...

[Paragraphe 4 - Compétence clé 3]
Ma troisième réalisation...

[Paragraphe 5 - Conclusion]
Je serais ravi de discuter de ma candidature lors d'un entretien.

Cordialement,
[Nom Prénom]
```

## Notes

- CV: Upload PDF sur Portal Job
- LM: Copier-coller le texte dans le textarea du formulaire
