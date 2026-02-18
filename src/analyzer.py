import json
import logging
from pathlib import Path
from datetime import datetime
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.config import Config
from src.utils import setup_logging
from src.filtre_intelligent import FiltreIntelligentIT


class JobAnalyzer:
    def __init__(self, candidate_profile_path=None):
        if candidate_profile_path is None:
            candidate_profile_path = Config.CANDIDATE_PROFILE_PATH
        
        with open(candidate_profile_path, 'r', encoding='utf-8') as f:
            self.profile = json.load(f)
        
        self.logger = setup_logging(__name__)
        self.logger.info(f"Loaded candidate profile: {self.profile['personal_info']['name']}")
        
        self.filtre_it = FiltreIntelligentIT(min_score=60)
    
    def calculate_score(self, job):
        score = 0
        details = []
        
        job_text = (job.get('title', '') + ' ' + job.get('description', '')).lower()
        
        matched_skills = [
            skill for skill in self.profile.get('skills', [])
            if skill.lower() in job_text
        ]
        if len(self.profile.get('skills', [])) > 0:
            skill_score = (len(matched_skills) / len(self.profile['skills'])) * 40
            score += skill_score
            details.append(f"Skills: {len(matched_skills)}/{len(self.profile['skills'])} matched (+{skill_score:.1f})")
        
        preferred_locations = [loc.lower() for loc in self.profile.get('preferred_locations', [])]
        job_location = job.get('location', '').lower()
        if any(pref in job_location for pref in preferred_locations):
            score += 20
            details.append("Location: Match (+20)")
        elif 'remote' in job_location or 'télétravail' in job_location:
            score += 15
            details.append("Location: Remote (+15)")
        
        preferred_contracts = [c.lower() for c in self.profile.get('preferred_contracts', [])]
        job_contract = job.get('contract_type', '').lower()
        if any(pref in job_contract for pref in preferred_contracts):
            score += 20
            details.append(f"Contract: {job_contract} match (+20)")
        
        preferred_sectors = [s.lower() for s in self.profile.get('preferred_sectors', [])]
        job_sector = job.get('sector', '').lower()
        if any(pref in job_sector for pref in preferred_sectors):
            score += 10
            details.append(f"Sector: Match (+10)")
        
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
    
    def is_strict_match(self, job):
        job_sector = job.get('sector', '').lower()
        job_title = job.get('title', '').lower()
        job_contract = job.get('contract_type', '').lower()
        
        sector_keywords = ['informatique', 'web', 'développeur', 'developer', 'software', 'data', 'devops', 'sysadmin', 'réseau', 'it ', 'tech']
        
        sector_match = any(
            sector.lower() in job_sector or 
            any(kw in job_title for kw in sector_keywords)
            for sector in Config.PREFERRED_SECTORS
        )
        
        contract_match = any(
            contract.lower() in job_contract 
            for contract in Config.PREFERRED_CONTRACTS
        )
        
        return sector_match and contract_match
    
    def filter_jobs(self, jobs_raw_path=None, min_score=None):
        if min_score is None:
            min_score = Config.MIN_SCORE
        
        if jobs_raw_path is None:
            jobs_raw_path = Config.DATA_DIR / 'jobs_raw.json'
        
        with open(jobs_raw_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        jobs = data['jobs']
        self.logger.info(f"Analyzing {len(jobs)} jobs...")
        
        self.logger.info("🎯 Application du filtre IT intelligent...")
        jobs_it = self.filtre_it.filter_jobs(jobs)
        self.logger.info(f"✅ {len(jobs_it)} jobs IT détectés")
        
        scored_jobs = []
        for job in jobs_it:
            score_data = self.calculate_score(job)
            job['profile_score'] = score_data['score']
            job['score_details'] = score_data['details']
            
            job['final_score'] = (job.get('it_score', 0) + job['profile_score']) / 2
            
            strict_match = self.is_strict_match(job)
            job['strict_match'] = strict_match
            
            if job['final_score'] >= min_score and strict_match:
                scored_jobs.append(job)
        
        scored_jobs.sort(key=lambda x: x['final_score'], reverse=True)
        
        self.logger.info(f"Filtered: {len(scored_jobs)}/{len(jobs)} jobs (score >= {min_score} AND strict sector/contract match)")
        
        return scored_jobs
    
    def save_filtered_jobs(self, jobs, filepath=None):
        if filepath is None:
            filepath = Config.DATA_DIR / 'jobs_filtered.json'
        else:
            filepath = Path(filepath)
        
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        output = {
            "filtered_at": datetime.now().isoformat(),
            "total_filtered": len(jobs),
            "min_score": min(job['score'] for job in jobs) if jobs else 0,
            "max_score": max(job['score'] for job in jobs) if jobs else 0,
            "jobs": jobs
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Filtered jobs saved to {filepath}")
    
    def generate_context_files(self, jobs, output_dir=None):
        if output_dir is None:
            output_dir = Config.OUTPUT_DIR
        else:
            output_dir = Path(output_dir)
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"Generating context files for {len(jobs)} jobs...")
        
        for job in jobs:
            job_dir = output_dir / f"job_{job['job_id']}"
            job_dir.mkdir(exist_ok=True)
            
            context = self._build_context_md(job)
            context_path = job_dir / 'context.md'
            
            with open(context_path, 'w', encoding='utf-8') as f:
                f.write(context)
            
            self.logger.info(f"Created context: {context_path}")
        
        self.logger.info(f"All context files created in {output_dir}/")
    
    def _build_context_md(self, job):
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
**Match strict (secteur + contrat)**: {'✓ Oui' if job.get('strict_match') else '✗ Non'}

### Description du Poste
{job.get('description', 'Description non disponible. Visiter l\'URL pour plus de détails.')}

---

## 👤 PROFIL CANDIDAT

### Informations Personnelles
- **Nom**: {self.profile['personal_info']['name']}
- **Email**: {self.profile['personal_info']['email']}
- **Téléphone**: {self.profile['personal_info']['phone']}
- **LinkedIn**: {self.profile['personal_info'].get('linkedin', 'N/A')}
- **GitHub**: {self.profile['personal_info'].get('github', 'N/A')}
- **Localisation**: {self.profile['personal_info']['location']}

### Titre Professionnel
{self.profile.get('title', 'N/A')}

### Compétences Clés
{self._format_list(self.profile.get('skills', []))}

### Soft Skills
{self._format_list(self.profile.get('soft_skills', []))}

### Années d'Expérience
{self.profile.get('years_experience', 'N/A')} ans

### Formation
{self._format_education(self.profile.get('education', []))}

### Expérience Professionnelle
{self._format_experience(self.profile.get('experience', []))}

### Projets
{self._format_projects(self.profile.get('projects', []))}

### Certifications
- **Obtenues**: {', '.join(self.profile.get('certifications', {}).get('obtained', []))}
- **En cours**: {', '.join(self.profile.get('certifications', {}).get('in_progress', []))}

### Langues
{self._format_languages(self.profile.get('languages', []))}

### Disponibilité
- **Immédiate**: {'Oui' if self.profile.get('availability', {}).get('immediate') else 'Non'}
- **Type préféré**: {self.profile.get('availability', {}).get('type', 'N/A')}
- **Locations**: {', '.join(self.profile.get('availability', {}).get('locations', []))}

### Préférences
- **Localisations**: {', '.join(self.profile.get('preferred_locations', []))}
- **Types de contrat**: {', '.join(self.profile.get('preferred_contracts', []))}
- **Secteurs**: {', '.join(self.profile.get('preferred_sectors', []))}

---

## 🎯 ANALYSE DE CORRESPONDANCE

### Score Détails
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
            focus = f" | **Focus:** {edu['focus']}" if edu.get('focus') else ""
            result.append(f"- **{edu['degree']}** - {edu['school']} ({edu['year']}){focus}")
        return '\n'.join(result)
    
    def _format_experience(self, experiences):
        if not experiences:
            return "- Aucune expérience renseignée"
        result = []
        for exp in experiences:
            result.append(f"\n**{exp['title']}** - {exp['company']} ({exp['duration']})")
            if exp.get('location'):
                result.append(f"  Lieu: {exp['location']}")
            for achievement in exp.get('achievements', []):
                result.append(f"  - {achievement}")
        return '\n'.join(result)
    
    def _format_projects(self, projects):
        if not projects:
            return "- Aucun projet renseigné"
        result = []
        for project in projects:
            impact = f" | Impact: {project['impact']}" if project.get('impact') else ""
            result.append(f"- **{project['title']}** ({project['tech']}){impact}")
            result.append(f"  {project['description']}")
        return '\n'.join(result)
    
    def _format_languages(self, languages):
        if not languages:
            return "- Aucune langue renseignée"
        result = []
        for lang in languages:
            result.append(f"- **{lang['language']}**: {lang['level']}")
        return '\n'.join(result)
    
    def _identify_key_skills(self, job):
        job_text = (job.get('title', '') + ' ' + job.get('description', '')).lower()
        matched = [
            skill for skill in self.profile.get('skills', [])
            if skill.lower() in job_text
        ]
        if matched:
            return self._format_list(matched[:5])
        else:
            return "- Adapter selon description du poste"


if __name__ == "__main__":
    analyzer = JobAnalyzer()
    
    filtered_jobs = analyzer.filter_jobs(min_score=Config.MIN_SCORE)
    analyzer.save_filtered_jobs(filtered_jobs)
    analyzer.generate_context_files(filtered_jobs)
    
    analyzer.logger.info("Analysis complete!")
