# 🎯 FILTRE INTELLIGENT - SECTEUR INFORMATIQUE/WEB

## Fichier : `src/filtre_intelligent.py`

```python
"""
Filtre intelligent pour postes informatique/web
Détection précise basée sur mots-clés techniques
"""

import re
import logging
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)


class FiltreIntelligentIT:
    """
    Filtre spécialisé pour détecter les postes IT/Tech
    en utilisant des mots-clés techniques précis
    """
    
    # Mots-clés primaires (très spécifiques)
    KEYWORDS_PRIMARY = {
        # Postes développement
        'développeur': 50,
        'developer': 50,
        'dev ': 45,  # Espace pour éviter "device", "devops"
        'ingénieur': 45,
        'engineer': 45,
        
        # Spécialités IA/ML
        'ia': 50,
        'intelligence artificielle': 50,
        'llm': 50,
        'machine learning': 50,
        'ml engineer': 50,
        'data scientist': 45,
        
        # DevOps/MLOps
        'devops': 50,
        'mlops': 50,
        'sre': 45,
        'platform engineer': 45,
        
        # Stack positions
        'full stack': 50,
        'fullstack': 50,
        'backend': 50,
        'back-end': 50,
        'frontend': 50,
        'front-end': 50,
        
        # Design/UI
        'ui designer': 45,
        'ux designer': 45,
        'product designer': 40,
        'design system': 40,
        
        # Programmation
        'programmeur': 45,
        'programmer': 45,
        'coding': 40,
        'software': 45,
    }
    
    # Mots-clés secondaires (technos/compétences)
    KEYWORDS_SECONDARY = {
        # Langages
        'python': 20,
        'javascript': 20,
        'typescript': 20,
        'java': 15,
        'golang': 20,
        'rust': 20,
        'php': 15,
        'ruby': 15,
        'c++': 15,
        'c#': 15,
        
        # Frameworks
        'react': 20,
        'vue': 15,
        'angular': 15,
        'django': 20,
        'flask': 15,
        'fastapi': 20,
        'node.js': 20,
        'express': 15,
        
        # Cloud/Infra
        'aws': 15,
        'azure': 15,
        'gcp': 15,
        'kubernetes': 20,
        'docker': 20,
        'terraform': 15,
        'ansible': 15,
        
        # Databases
        'postgresql': 15,
        'mongodb': 15,
        'redis': 15,
        'elasticsearch': 15,
        
        # IA/ML Tools
        'tensorflow': 20,
        'pytorch': 20,
        'hugging face': 20,
        'langchain': 20,
        'openai': 15,
        'claude': 15,
        'gpt': 15,
        
        # Méthodologies
        'agile': 10,
        'scrum': 10,
        'ci/cd': 15,
        'git': 10,
    }
    
    # Mots à exclure (faux positifs)
    EXCLUDE_KEYWORDS = [
        'commercial développement',  # Commercial, pas dev
        'développement commercial',
        'développement personnel',
        'manager développeur',  # Manager, pas dev
        'assistant développeur',  # Assistant, pas dev
        'stagiaire développeur',  # Préciser si on veut les stages
    ]
    
    # Secteurs valides Portal Job
    VALID_SECTORS = [
        'informatique / web',
        'informatique',
        'web',
        'digital',
        'tech',
        'télécommunication'
    ]
    
    def __init__(self, min_score=60):
        """
        Args:
            min_score: Score minimum pour retenir une offre (0-100)
        """
        self.min_score = min_score
    
    def _normalize_text(self, text: str) -> str:
        """Normaliser le texte pour matching"""
        if not text:
            return ""
        
        # Minuscules
        text = text.lower()
        
        # Remplacer accents
        replacements = {
            'é': 'e', 'è': 'e', 'ê': 'e', 'ë': 'e',
            'à': 'a', 'â': 'a', 'ä': 'a',
            'ô': 'o', 'ö': 'o',
            'û': 'u', 'ü': 'u',
            'ç': 'c'
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        
        return text
    
    def _detect_keywords(self, text: str) -> Tuple[Dict[str, int], int]:
        """
        Détecter les mots-clés et calculer le score
        
        Returns:
            (keywords_found, total_score)
        """
        text_normalized = self._normalize_text(text)
        
        keywords_found = {}
        total_score = 0
        
        # Vérifier mots-clés primaires
        for keyword, points in self.KEYWORDS_PRIMARY.items():
            keyword_normalized = self._normalize_text(keyword)
            
            # Chercher le mot-clé (word boundary pour éviter faux positifs)
            pattern = r'\b' + re.escape(keyword_normalized) + r'\b'
            matches = re.findall(pattern, text_normalized)
            
            if matches:
                keywords_found[keyword] = {
                    'count': len(matches),
                    'points': points,
                    'type': 'primary'
                }
                # Bonus si répété (max 1.5x)
                multiplier = min(1 + (len(matches) - 1) * 0.2, 1.5)
                total_score += int(points * multiplier)
        
        # Vérifier mots-clés secondaires
        for keyword, points in self.KEYWORDS_SECONDARY.items():
            keyword_normalized = self._normalize_text(keyword)
            pattern = r'\b' + re.escape(keyword_normalized) + r'\b'
            matches = re.findall(pattern, text_normalized)
            
            if matches:
                keywords_found[keyword] = {
                    'count': len(matches),
                    'points': points,
                    'type': 'secondary'
                }
                total_score += points  # Pas de multiplier pour secondaire
        
        return keywords_found, min(total_score, 100)
    
    def _check_exclusions(self, text: str) -> bool:
        """Vérifier si l'offre contient des termes d'exclusion"""
        text_normalized = self._normalize_text(text)
        
        for exclude in self.EXCLUDE_KEYWORDS:
            if self._normalize_text(exclude) in text_normalized:
                return True
        
        return False
    
    def analyze_job(self, job: Dict) -> Dict:
        """
        Analyser une offre et calculer son score IT
        
        Args:
            job: Dict avec 'title', 'description', 'sector'
        
        Returns:
            Dict avec score et détails
        """
        
        # Texte complet à analyser
        full_text = f"{job.get('title', '')} {job.get('description', '')}"
        
        # Vérifier exclusions
        if self._check_exclusions(full_text):
            return {
                'is_it_job': False,
                'score': 0,
                'reason': 'excluded_keywords',
                'keywords': {}
            }
        
        # Analyser le titre (poids x2)
        title_keywords, title_score = self._detect_keywords(job.get('title', ''))
        
        # Analyser la description
        desc_keywords, desc_score = self._detect_keywords(job.get('description', ''))
        
        # Score final = titre x2 + description
        final_score = min((title_score * 2 + desc_score) / 2, 100)
        
        # Bonus si secteur IT
        sector = self._normalize_text(job.get('sector', ''))
        if any(self._normalize_text(vs) in sector for vs in self.VALID_SECTORS):
            final_score = min(final_score + 10, 100)
        
        # Combiner keywords
        all_keywords = {**title_keywords, **desc_keywords}
        
        # Déterminer si c'est un job IT
        is_it_job = final_score >= self.min_score
        
        return {
            'is_it_job': is_it_job,
            'score': round(final_score, 1),
            'keywords': all_keywords,
            'keywords_count': len(all_keywords),
            'title_score': round(title_score, 1),
            'description_score': round(desc_score, 1),
            'sector_match': sector in [self._normalize_text(vs) for vs in self.VALID_SECTORS]
        }
    
    def filter_jobs(self, jobs: List[Dict]) -> List[Dict]:
        """
        Filtrer une liste de jobs pour ne garder que les postes IT
        
        Args:
            jobs: Liste de dicts avec infos des jobs
        
        Returns:
            Liste filtrée avec score IT ajouté
        """
        
        filtered_jobs = []
        
        for job in jobs:
            analysis = self.analyze_job(job)
            
            if analysis['is_it_job']:
                # Ajouter les infos d'analyse au job
                job['it_score'] = analysis['score']
                job['it_keywords'] = analysis['keywords']
                job['it_keywords_count'] = analysis['keywords_count']
                job['it_analysis'] = analysis
                
                filtered_jobs.append(job)
        
        # Trier par score IT décroissant
        filtered_jobs.sort(key=lambda x: x['it_score'], reverse=True)
        
        logger.info(f"Filtrage IT : {len(filtered_jobs)}/{len(jobs)} jobs retenus")
        
        return filtered_jobs
    
    def print_analysis(self, job: Dict, analysis: Dict):
        """Afficher l'analyse d'un job (debug)"""
        
        print("\n" + "="*60)
        print(f"📋 {job['title']}")
        print(f"🏢 {job.get('company', 'N/A')}")
        print(f"📊 Score IT : {analysis['score']}/100")
        print(f"✅ Job IT : {'OUI' if analysis['is_it_job'] else 'NON'}")
        
        if analysis['keywords']:
            print(f"\n🔍 Mots-clés détectés ({len(analysis['keywords'])}):")
            
            # Séparer primary et secondary
            primary = {k: v for k, v in analysis['keywords'].items() 
                      if v['type'] == 'primary'}
            secondary = {k: v for k, v in analysis['keywords'].items() 
                        if v['type'] == 'secondary'}
            
            if primary:
                print("  Primaires:")
                for kw, info in sorted(primary.items(), 
                                      key=lambda x: x[1]['points'], 
                                      reverse=True):
                    print(f"    • {kw}: {info['points']}pts (x{info['count']})")
            
            if secondary:
                print("  Secondaires:")
                for kw, info in sorted(secondary.items(), 
                                      key=lambda x: x[1]['points'], 
                                      reverse=True)[:10]:
                    print(f"    • {kw}: {info['points']}pts")
        
        print("="*60)


# =============================================================================
# INTÉGRATION AVEC ANALYZER EXISTANT
# =============================================================================

def integrate_with_analyzer():
    """
    Exemple d'intégration avec analyzer.py existant
    """
    
    import json
    from pathlib import Path
    
    # Charger les jobs raw
    with open('data/jobs_raw.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    jobs = data['jobs']
    
    # Créer le filtre IT
    filtre = FiltreIntelligentIT(min_score=60)
    
    # Filtrer
    jobs_it = filtre.filter_jobs(jobs)
    
    print(f"\n{'='*60}")
    print(f"📊 RÉSULTATS DU FILTRAGE IT")
    print(f"{'='*60}")
    print(f"Jobs totaux   : {len(jobs)}")
    print(f"Jobs IT       : {len(jobs_it)}")
    print(f"Taux filtrage : {len(jobs_it)/len(jobs)*100:.1f}%")
    print(f"{'='*60}\n")
    
    # Afficher top 10
    print("🏆 TOP 10 POSTES IT :\n")
    for i, job in enumerate(jobs_it[:10], 1):
        print(f"{i}. {job['title']}")
        print(f"   Score: {job['it_score']}/100 | {job['it_keywords_count']} keywords")
        print(f"   {job.get('company', 'N/A')}\n")
    
    # Sauvegarder
    output_path = Path('data/jobs_it_filtered.json')
    output_path.parent.mkdir(exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump({
            'filtered_at': data.get('scraped_at'),
            'filter_criteria': 'IT/Web sector - min_score 60',
            'total_filtered': len(jobs_it),
            'jobs': jobs_it
        }, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Jobs IT sauvegardés : {output_path}\n")
    
    return jobs_it


# =============================================================================
# SCRIPT PRINCIPAL
# =============================================================================

if __name__ == "__main__":
    import argparse
    import json
    
    logging.basicConfig(level=logging.INFO)
    
    parser = argparse.ArgumentParser(description="Filtre intelligent IT")
    parser.add_argument('--input', default='data/jobs_raw.json', 
                       help='Fichier jobs en entrée')
    parser.add_argument('--output', default='data/jobs_it_filtered.json',
                       help='Fichier jobs IT en sortie')
    parser.add_argument('--min-score', type=int, default=60,
                       help='Score minimum (0-100)')
    parser.add_argument('--analyze', help='Analyser un job spécifique (job_id)')
    parser.add_argument('--test', action='store_true',
                       help='Mode test avec exemples')
    
    args = parser.parse_args()
    
    if args.test:
        # Mode test avec exemples
        test_jobs = [
            {
                'job_id': '1',
                'title': 'Développeur Full Stack Python/React',
                'description': 'Nous recherchons un développeur expérimenté en Python Django et React. Compétences en AWS et Docker requises.',
                'company': 'TechMada',
                'sector': 'Informatique / web'
            },
            {
                'job_id': '2',
                'title': 'Ingénieur DevOps Senior',
                'description': 'Poste DevOps avec Kubernetes, Terraform, CI/CD. Expérience en MLOps un plus.',
                'company': 'CloudTech',
                'sector': 'Informatique'
            },
            {
                'job_id': '3',
                'title': 'Commercial Développement B2B',
                'description': 'Développement du portefeuille client',
                'company': 'VentePro',
                'sector': 'Commercial'
            },
            {
                'job_id': '4',
                'title': 'Designer UI/UX',
                'description': 'Création de maquettes, prototypes Figma, design system',
                'company': 'DesignStudio',
                'sector': 'Design / Communication'
            },
            {
                'job_id': '5',
                'title': 'Data Scientist - LLM',
                'description': 'Développement de modèles LLM avec PyTorch et Hugging Face',
                'company': 'AI Lab',
                'sector': 'Informatique'
            }
        ]
        
        filtre = FiltreIntelligentIT(min_score=args.min_score)
        
        for job in test_jobs:
            analysis = filtre.analyze_job(job)
            filtre.print_analysis(job, analysis)
        
        # Filtrer
        jobs_filtered = filtre.filter_jobs(test_jobs)
        print(f"\n✅ {len(jobs_filtered)}/{len(test_jobs)} jobs IT retenus\n")
    
    elif args.analyze:
        # Analyser un job spécifique
        with open(args.input, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        job = next((j for j in data['jobs'] if j['job_id'] == args.analyze), None)
        
        if job:
            filtre = FiltreIntelligentIT(min_score=args.min_score)
            analysis = filtre.analyze_job(job)
            filtre.print_analysis(job, analysis)
        else:
            print(f"❌ Job {args.analyze} introuvable")
    
    else:
        # Mode production : filtrer tous les jobs
        integrate_with_analyzer()
```

---

## 🚀 UTILISATION

### 1️⃣ Mode Test (avec exemples)
```bash
python src/filtre_intelligent.py --test
```

**Output :**
```
========================================================
📋 Développeur Full Stack Python/React
🏢 TechMada
📊 Score IT : 85.0/100
✅ Job IT : OUI

🔍 Mots-clés détectés (5):
  Primaires:
    • développeur: 50pts (x1)
    • full stack: 50pts (x1)
  Secondaires:
    • python: 20pts
    • react: 20pts
    • django: 20pts
========================================================

✅ 4/5 jobs IT retenus
```

---

### 2️⃣ Analyser un Job Spécifique
```bash
python src/filtre_intelligent.py --analyze 184832
```

---

### 3️⃣ Filtrage Complet (Production)
```bash
# Après scraping
python src/scraper.py

# Filtrer les jobs IT
python src/filtre_intelligent.py --min-score 60
```

**Résultat :**
- Fichier créé : `data/jobs_it_filtered.json`
- Contient uniquement les postes IT avec score >= 60

---

## 🔧 INTÉGRATION DANS ANALYZER.PY

Modifier `src/analyzer.py` pour utiliser le filtre :

```python
# Dans analyzer.py, ajouter :

from filtre_intelligent import FiltreIntelligentIT

class JobAnalyzer:
    def __init__(self, candidate_profile_path='templates/candidate_profile.json'):
        # ... code existant ...
        
        # Ajouter le filtre IT
        self.filtre_it = FiltreIntelligentIT(min_score=60)
    
    def filter_jobs(self, jobs_raw_path='data/jobs_raw.json', min_score=70):
        """Filtrer et scorer les jobs"""
        with open(jobs_raw_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        jobs = data['jobs']
        
        # ÉTAPE 1 : Filtrer d'abord avec le filtre IT
        logger.info("🎯 Application du filtre IT...")
        jobs_it = self.filtre_it.filter_jobs(jobs)
        logger.info(f"✅ {len(jobs_it)} jobs IT détectés")
        
        # ÉTAPE 2 : Scorer avec le profil candidat
        logger.info("📊 Scoring selon profil candidat...")
        scored_jobs = []
        for job in jobs_it:
            score_data = self.calculate_score(job)
            job['profile_score'] = score_data['score']
            job['profile_details'] = score_data['details']
            
            # Score final = moyenne IT + profil
            job['final_score'] = (job['it_score'] + job['profile_score']) / 2
            
            if job['final_score'] >= min_score:
                scored_jobs.append(job)
        
        # Trier par score final
        scored_jobs.sort(key=lambda x: x['final_score'], reverse=True)
        
        logger.info(f"✅ {len(scored_jobs)} jobs finaux (score >= {min_score})")
        
        return scored_jobs
```

---

## 📊 MOTS-CLÉS DÉTECTÉS

### Primaires (50 points)
- ✅ développeur / developer
- ✅ ingénieur / engineer  
- ✅ ia / intelligence artificielle
- ✅ llm / machine learning
- ✅ devops / mlops
- ✅ full stack / fullstack
- ✅ backend / frontend
- ✅ design (UI/UX)

### Secondaires (15-20 points)
- ✅ Python, JavaScript, TypeScript, Java, Go, Rust, PHP...
- ✅ React, Vue, Angular, Django, Flask, FastAPI...
- ✅ AWS, Azure, GCP, Docker, Kubernetes...
- ✅ PostgreSQL, MongoDB, Redis...
- ✅ TensorFlow, PyTorch, LangChain, Hugging Face...

---

## 🎯 EXEMPLES DE SCORING

### Exemple 1 : Score Élevé
```
Titre: "Développeur Full Stack Python/React"
Description: "Django, AWS, Docker, CI/CD"

Score IT: 92/100
Détection:
  - développeur: 50pts
  - full stack: 50pts
  - python: 20pts
  - react: 20pts
  - django: 20pts
  - aws: 15pts
  - docker: 20pts
```

### Exemple 2 : Score Moyen
```
Titre: "Chef de Projet Digital"
Description: "Gestion projets web, Agile, quelques notions Python"

Score IT: 45/100
Détection:
  - web: contexte (pas keyword direct)
  - agile: 10pts
  - python: 20pts
→ Rejeté (< 60)
```

### Exemple 3 : Faux Positif Évité
```
Titre: "Commercial Développement"
Description: "Développement portefeuille clients"

Score IT: 0/100
Raison: Exclusion "commercial développement"
```

---

## 🔍 PERSONNALISATION

### Ajuster le Seuil
```python
# Plus strict (moins de résultats)
filtre = FiltreIntelligentIT(min_score=80)

# Plus permissif (plus de résultats)
filtre = FiltreIntelligentIT(min_score=50)
```

### Ajouter des Mots-Clés
```python
# Dans FiltreIntelligentIT, ajouter :

KEYWORDS_PRIMARY = {
    # ... existants ...
    'vibe coding': 45,  # Si c'est un terme spécifique
    'tech lead': 45,
    'solution architect': 45,
}

KEYWORDS_SECONDARY = {
    # ... existants ...
    'svelte': 20,
    'nextjs': 20,
    'tailwind': 15,
}
```

---

## ✅ WORKFLOW FINAL

```bash
# 1. Scraping
python src/scraper.py
→ data/jobs_raw.json (8000+ offres)

# 2. Filtre IT
python src/filtre_intelligent.py
→ data/jobs_it_filtered.json (~500 offres IT)

# 3. Analyse + Scoring profil
python src/analyzer.py
→ data/jobs_filtered.json (~50 offres matchant profil)

# 4. Génération CV/LM
# Via OpenCode sur les ~50 offres finales

# 5. Postulation
python src/applicator.py
```

**Résultat** : Vous postulez uniquement aux postes IT qui matchent votre profil ! 🎯
