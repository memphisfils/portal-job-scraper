"""
Filtre intelligent pour postes informatique/web
Détection précise basée sur mots-clés techniques
"""

import re
import logging
from typing import Dict, List, Tuple
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.config import Config
from src.utils import setup_logging


class FiltreIntelligentIT:
    KEYWORDS_PRIMARY = {
        'developpeur': 50,
        'developer': 50,
        'dev ': 45,
        'ingenieur': 45,
        'engineer': 45,
        'ia': 50,
        'intelligence artificielle': 50,
        'llm': 50,
        'machine learning': 50,
        'ml engineer': 50,
        'data scientist': 45,
        'devops': 50,
        'mlops': 50,
        'sre': 45,
        'platform engineer': 45,
        'full stack': 50,
        'fullstack': 50,
        'backend': 50,
        'back-end': 50,
        'frontend': 50,
        'front-end': 50,
        'ui designer': 45,
        'ux designer': 45,
        'product designer': 40,
        'design system': 40,
        'programmeur': 45,
        'programmer': 45,
        'coding': 40,
        'software': 45,
        'data engineer': 50,
        'analyste': 40,
        'informatique': 45,
        'it ': 45,
        'support': 35,
        'systeme': 35,
        'system': 35,
        'reseau': 40,
        'network': 40,
        'security': 40,
        'cybersecurite': 45,
        'cloud': 40,
        'aws': 45,
        'gcp': 45,
        'azure': 45,
        'php': 45,
        'java': 50,
        'python': 50,
        'javascript': 50,
        'sql': 40,
        'base de donnees': 45,
        'database': 40,
        'erp': 45,
        'crm': 40,
        'sap': 45,
        'odoo': 45,
        'web': 40,
        'site web': 40,
        'application': 35,
        'digital': 40,
        'transform': 35,
        'chef de projet': 35,
        'tech lead': 45,
        'solution architect': 45,
    }
    
    KEYWORDS_SECONDARY = {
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
        'react': 20,
        'vue': 15,
        'angular': 15,
        'django': 20,
        'flask': 15,
        'fastapi': 20,
        'node.js': 20,
        'express': 15,
        'aws': 15,
        'azure': 15,
        'gcp': 15,
        'kubernetes': 20,
        'docker': 20,
        'terraform': 15,
        'ansible': 15,
        'postgresql': 15,
        'mongodb': 15,
        'redis': 15,
        'elasticsearch': 15,
        'tensorflow': 20,
        'pytorch': 20,
        'hugging face': 20,
        'langchain': 20,
        'openai': 15,
        'claude': 15,
        'gpt': 15,
        'agile': 10,
        'scrum': 10,
        'ci/cd': 15,
        'git': 10,
    }
    
    EXCLUDE_KEYWORDS = [
        'commercial developpement',
        'developpement commercial',
        'developpement personnel',
        'manager developpeur',
        'assistant developpeur',
    ]
    
    VALID_SECTORS = [
        'informatique',
        'web',
        'digital',
        'tech',
        'telecommunication',
    ]
    
    def __init__(self, min_score=60):
        self.min_score = min_score
        self.logger = setup_logging(__name__)
    
    def _normalize_text(self, text: str) -> str:
        if not text:
            return ""
        
        text = text.lower()
        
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
    
    def _detect_keywords(self, text: str) -> Tuple[Dict, int]:
        text_normalized = self._normalize_text(text)
        
        keywords_found = {}
        total_score = 0
        
        for keyword, points in self.KEYWORDS_PRIMARY.items():
            keyword_normalized = self._normalize_text(keyword)
            
            pattern = r'\b' + re.escape(keyword_normalized) + r'\b'
            matches = re.findall(pattern, text_normalized)
            
            if matches:
                keywords_found[keyword] = {
                    'count': len(matches),
                    'points': points,
                    'type': 'primary'
                }
                multiplier = min(1 + (len(matches) - 1) * 0.2, 1.5)
                total_score += int(points * multiplier)
        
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
                total_score += points
        
        return keywords_found, min(total_score, 100)
    
    def _check_exclusions(self, text: str) -> bool:
        text_normalized = self._normalize_text(text)
        
        for exclude in self.EXCLUDE_KEYWORDS:
            if self._normalize_text(exclude) in text_normalized:
                return True
        
        return False
    
    def analyze_job(self, job: Dict) -> Dict:
        full_text = f"{job.get('title', '')} {job.get('description', '')}"
        
        if self._check_exclusions(full_text):
            return {
                'is_it_job': False,
                'score': 0,
                'reason': 'excluded_keywords',
                'keywords': {}
            }
        
        title_keywords, title_score = self._detect_keywords(job.get('title', ''))
        desc_keywords, desc_score = self._detect_keywords(job.get('description', ''))
        
        final_score = min((title_score * 2 + desc_score) / 2, 100)
        
        sector = self._normalize_text(job.get('sector', ''))
        if any(self._normalize_text(vs) in sector for vs in self.VALID_SECTORS):
            final_score = min(final_score + 10, 100)
        
        all_keywords = {**title_keywords, **desc_keywords}
        
        is_it_job = final_score >= self.min_score
        
        return {
            'is_it_job': is_it_job,
            'score': round(final_score, 1),
            'keywords': all_keywords,
            'keywords_count': len(all_keywords),
            'title_score': round(title_score, 1),
            'description_score': round(desc_score, 1),
            'sector_match': any(self._normalize_text(vs) in sector for vs in self.VALID_SECTORS)
        }
    
    def filter_jobs(self, jobs: List[Dict]) -> List[Dict]:
        filtered_jobs = []
        
        for job in jobs:
            analysis = self.analyze_job(job)
            
            if analysis['is_it_job']:
                job['it_score'] = analysis['score']
                job['it_keywords'] = analysis['keywords']
                job['it_keywords_count'] = analysis['keywords_count']
                job['it_analysis'] = analysis
                
                filtered_jobs.append(job)
        
        filtered_jobs.sort(key=lambda x: x.get('it_score', 0), reverse=True)
        
        self.logger.info(f"Filtrage IT : {len(filtered_jobs)}/{len(jobs)} jobs retenus")
        
        return filtered_jobs
    
    def print_analysis(self, job: Dict, analysis: Dict):
        print("\n" + "="*60)
        print(f"📋 {job['title']}")
        print(f"🏢 {job.get('company', 'N/A')}")
        print(f"📊 Score IT : {analysis['score']}/100")
        print(f"✅ Job IT : {'OUI' if analysis['is_it_job'] else 'NON'}")
        
        if analysis['keywords']:
            print(f"\n🔍 Mots-clés détectés ({len(analysis['keywords'])}):")
            
            primary = {k: v for k, v in analysis['keywords'].items() if v['type'] == 'primary'}
            secondary = {k: v for k, v in analysis['keywords'].items() if v['type'] == 'secondary'}
            
            if primary:
                print("  Primaires:")
                for kw, info in sorted(primary.items(), key=lambda x: x[1]['points'], reverse=True):
                    print(f"    • {kw}: {info['points']}pts (x{info['count']})")
            
            if secondary:
                print("  Secondaires:")
                for kw, info in sorted(secondary.items(), key=lambda x: x[1]['points'], reverse=True)[:10]:
                    print(f"    • {kw}: {info['points']}pts")
        
        print("="*60)


def filter_jobs_from_file(input_path: str = None, output_path: str = None, min_score: int = 60):
    if input_path is None:
        input_path = Config.DATA_DIR / 'jobs_raw.json'
    else:
        input_path = Path(input_path)
    
    if output_path is None:
        output_path = Config.DATA_DIR / 'jobs_it_filtered.json'
    else:
        output_path = Path(output_path)
    
    with open(input_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    jobs = data['jobs']
    
    filtre = FiltreIntelligentIT(min_score=min_score)
    jobs_it = filtre.filter_jobs(jobs)
    
    print(f"\n{'='*60}")
    print(f"📊 RÉSULTATS DU FILTRAGE IT")
    print(f"{'='*60}")
    print(f"Jobs totaux   : {len(jobs)}")
    print(f"Jobs IT       : {len(jobs_it)}")
    print(f"Taux filtrage : {len(jobs_it)/len(jobs)*100:.1f}%")
    print(f"{'='*60}\n")
    
    print("🏆 TOP 10 POSTES IT :\n")
    for i, job in enumerate(jobs_it[:10], 1):
        print(f"{i}. {job['title']}")
        print(f"   Score: {job.get('it_score', 0)}/100 | {job.get('it_keywords_count', 0)} keywords")
        print(f"   {job.get('company', 'N/A')}\n")
    
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump({
            'filtered_at': data.get('scraped_at'),
            'filter_criteria': f'IT/Web sector - min_score {min_score}',
            'total_filtered': len(jobs_it),
            'jobs': jobs_it
        }, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Jobs IT sauvegardés : {output_path}\n")
    
    return jobs_it


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Filtre intelligent IT")
    parser.add_argument('--input', default='data/jobs_raw.json', help='Fichier jobs en entrée')
    parser.add_argument('--output', default='data/jobs_it_filtered.json', help='Fichier jobs IT en sortie')
    parser.add_argument('--min-score', type=int, default=60, help='Score minimum (0-100)')
    parser.add_argument('--analyze', help='Analyser un job spécifique (job_id)')
    parser.add_argument('--test', action='store_true', help='Mode test avec exemples')
    
    args = parser.parse_args()
    
    if args.test:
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
        
        jobs_filtered = filtre.filter_jobs(test_jobs)
        print(f"\n✅ {len(jobs_filtered)}/{len(test_jobs)} jobs IT retenus\n")
    
    elif args.analyze:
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
        filter_jobs_from_file(args.input, args.output, args.min_score)
