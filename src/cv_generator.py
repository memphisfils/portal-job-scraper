import json
import re
from pathlib import Path
from jinja2 import Template
from weasyprint import HTML
import sys
import logging

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.config import Config
from src.utils import setup_logging


JOB_KEYWORDS = {
    'java': {
        'skills': ['Java', 'Spring Boot', 'JEE', 'Maven', 'Gradle', 'Hibernate', 'JPA', ' Tomcat', 'JUnit'],
        'title_patterns': ['java', 'backend', 'developpeur'],
        'projects_keywords': ['java', 'spring', 'backend', 'api rest', 'microservices']
    },
    'python': {
        'skills': ['Python', 'FastAPI', 'Flask', 'Django', 'pandas', 'TensorFlow', 'scikit-learn'],
        'title_patterns': ['python', 'data', 'ml', 'ai', 'backend'],
        'projects_keywords': ['python', 'fastapi', 'flask', 'pandas', 'ml', 'analytics']
    },
    'javascript': {
        'skills': ['React', 'Vue.js', 'Next.js', 'TypeScript', 'Node.js', 'JavaScript'],
        'title_patterns': ['javascript', 'frontend', 'react', 'vue', 'full stack', 'web'],
        'projects_keywords': ['react', 'vue', 'javascript', 'typescript', 'frontend']
    },
    'devops': {
        'skills': ['Docker', 'Kubernetes', 'AWS', 'GCP', 'Terraform', 'GitHub Actions', 'CI/CD'],
        'title_patterns': ['devops', 'sre', 'cloud', 'infrastructure'],
        'projects_keywords': ['docker', 'kubernetes', 'ci/cd', 'cloud', 'deployment']
    },
    'ml': {
        'skills': ['Python', 'TensorFlow', 'scikit-learn', 'XGBoost', 'Pandas', 'PyTorch', 'MLOps'],
        'title_patterns': ['ml', 'machine learning', 'ai', 'data scientist', 'deep learning'],
        'projects_keywords': ['ml', 'tensorflow', 'xgboost', 'prediction', 'model']
    }
}


class CVGenerator:
    def __init__(self, profile_path=None, template_path=None):
        self.logger = setup_logging(__name__)
        
        if profile_path is None:
            profile_path = Config.CANDIDATE_PROFILE_PATH
        
        with open(profile_path, 'r', encoding='utf-8') as f:
            self.profile = json.load(f)
        
        if template_path is None:
            template_path = Config.TEMPLATES_DIR / 'cv_template_v2.html'
        
        with open(template_path, 'r', encoding='utf-8') as f:
            self.template = Template(f.read())
        
        self.logger.info(f"CV Generator initialized for {self.profile['personal_info']['name']}")
    
    def _detect_job_keywords(self, job_title, job_desc=''):
        job_text = (job_title + ' ' + job_desc).lower()
        
        detected = []
        for tech, config in JOB_KEYWORDS.items():
            if any(pattern in job_text for pattern in config['title_patterns']):
                detected.append(tech)
            elif any(skill.lower() in job_text for skill in config['skills']):
                detected.append(tech)
        
        # Priority order: java > python > others
        priority_order = ['java', 'python', 'javascript', 'devops', 'ml']
        detected = sorted(detected, key=lambda x: priority_order.index(x) if x in priority_order else 99)
        
        return detected if detected else ['python']
    
    def _prepare_skill_groups(self, job_context=None):
        job_title = job_context.get('title', '') if job_context else ''
        job_desc = job_context.get('description', '') if job_context else ''
        
        detected_techs = self._detect_job_keywords(job_title, job_desc)
        
        all_skills = self.profile.get('skills', {})
        
        priority_skills = []
        other_skills = []
        
        for tech in detected_techs:
            if tech in all_skills:
                priority_skills.extend(all_skills[tech])
        
        seen = set()
        priority_skills = [s for s in priority_skills if not (s in seen or seen.add(s))]
        
        for category, skills in all_skills.items():
            for skill in skills:
                if skill not in priority_skills:
                    other_skills.append(skill)
        
        groups = []
        
        if priority_skills:
            groups.append({"name": "Compétences Cibles", "skills": priority_skills[:8]})
        
        for tech in detected_techs:
            if tech in ['devops', 'ml']:
                groups.append({"name": "DevOps & Cloud" if tech == 'devops' else "ML & Data Science", 
                             "skills": all_skills.get('devops' if tech == 'devops' else 'ml_data_science', [])[:5]})
        
        if len(groups) < 3 and 'backend' in all_skills:
            groups.append({"name": "Backend", "skills": all_skills['backend'][:5]})
        
        if len(groups) < 3 and 'frontend' in all_skills:
            groups.append({"name": "Frontend", "skills": all_skills['frontend'][:4]})
        
        if len(groups) < 3 and 'databases' in all_skills:
            groups.append({"name": "Bases de données", "skills": all_skills['databases'][:4]})
        
        return groups[:4]
    
    def _prepare_profile_text(self, job_context=None):
        years = self.profile.get('years_experience', 0)
        
        job_title = job_context.get('title', '') if job_context else ''
        job_desc = job_context.get('description', '') if job_context else ''
        
        detected_techs = self._detect_job_keywords(job_title, job_desc)
        
        title_map = {
            'java': 'Développeur Java Full-Stack',
            'python': 'Ingénieur Développement Python',
            'javascript': 'Développeur Full-Stack JavaScript',
            'devops': 'Ingénieur DevOps',
            'ml': 'MLOps Engineer | Full-Stack Developer'
        }
        
        main_title = title_map.get(detected_techs[0], 'Développeur Full-Stack')
        
        skills_text = {
            'java': 'Java, Spring Boot, API REST, PostgreSQL, Docker, Microservices',
            'python': 'Python, FastAPI, Django, APIs REST, PostgreSQL, Docker, ML',
            'javascript': 'React, Vue.js, TypeScript, Node.js, API REST, JavaScript',
            'devops': 'Docker, Kubernetes, CI/CD, GCP, AWS, Terraform',
            'ml': 'Python, TensorFlow, scikit-learn, XGBoost, MLOps, Docker'
        }
        
        profile = f"{main_title} avec {years}+ ans d'expérience en développement d'applications scalables. "
        profile += f"Expertise: {skills_text.get(detected_techs[0], 'Python, API REST, Cloud')}. "
        
        if 'java' in detected_techs:
            profile = f"Développeur Java avec {years}+ ans d'expérience en développement backend. "
            profile += "Maîtrise de Java, Spring Boot, API REST, PostgreSQL, Docker, Kubernetes. "
            profile += "Expérience en architecture microservices et applications d'entreprise."
        elif 'python' in detected_techs:
            profile += "Spécialisé en développement Python, APIs REST et solutions data-driven. "
        elif 'ml' in detected_techs:
            profile += "Spécialisé en déploiement de modèles ML en production avec Docker/Kubernetes. "
        
        profile += " Autonome, rigoureux et orienté qualité du code."
        
        return profile
    
    def _prepare_experience(self, job_context=None):
        experience = self.profile.get('experience', [])
        
        if not job_context:
            return experience
        
        job_title = job_context.get('title', '').lower()
        job_desc = job_context.get('description', '').lower()
        
        detected_techs = self._detect_job_keywords(job_title, job_desc)
        
        def tech_score(exp):
            score = 0
            exp_text = (exp.get('title', '') + ' ' + exp.get('achievements', []).__str__()).lower()
            for tech in detected_techs:
                if tech in JOB_KEYWORDS:
                    for skill in JOB_KEYWORDS[tech]['skills']:
                        if skill.lower() in exp_text:
                            score += 1
            return score
        
        sorted_exp = sorted(experience, key=tech_score, reverse=True)
        return sorted_exp
    
    def _prepare_projects(self, job_context=None):
        projects = self.profile.get('projects', [])
        
        if not job_context:
            return projects[:3]
        
        job_title = job_context.get('title', '').lower()
        job_desc = job_context.get('description', '').lower()
        
        detected_techs = self._detect_job_keywords(job_title, job_desc)
        
        def project_score(proj):
            score = 0
            proj_text = (proj.get('title', '') + ' ' + proj.get('tech', '') + ' ' + proj.get('description', '')).lower()
            for tech in detected_techs:
                if tech in JOB_KEYWORDS:
                    for kw in JOB_KEYWORDS[tech].get('projects_keywords', []):
                        if kw in proj_text:
                            score += 2
            return score
        
        sorted_projects = sorted(projects, key=project_score, reverse=True)
        return sorted_projects[:3]
    
    def _prepare_why_me(self, job_context=None):
        job_title = job_context.get('title', '') if job_context else ''
        
        detected_techs = self._detect_job_keywords(job_title)
        
        why_me = [
            "Polyvalence développement → production",
            "Autonomie & apprentissage continu",
            "Stack moderne (React, K8s, Python/Java)",
            "Mindset DevOps & qualité code"
        ]
        
        if 'java' in detected_techs:
            why_me.insert(0, "Expérience Java/Spring Boot en production")
        elif 'ml' in detected_techs:
            why_me.insert(0, "Expertise MLOps & déploiement modèle")
        elif 'devops' in detected_techs:
            why_me.insert(0, "Expérience CI/CD & infrastructure cloud")
        
        return why_me[:4]
    
    def generate_html(self, job_context=None):
        profile = self.profile
        
        context = {
            "name": profile['personal_info']['name'],
            "title": self._prepare_profile_text(job_context).split(' avec ')[0] if job_context else profile.get('title', 'Développeur Full Stack'),
            "email": profile['personal_info']['email'],
            "phone": profile['personal_info']['phone'],
            "location": profile['personal_info']['location'],
            "linkedin": profile['personal_info'].get('linkedin'),
            "github": profile['personal_info'].get('github'),
            "portfolio": profile['personal_info'].get('portfolio'),
            "skill_groups": self._prepare_skill_groups(job_context),
            "profile_text": self._prepare_profile_text(job_context),
            "experience": self._prepare_experience(job_context),
            "projects": self._prepare_projects(job_context),
            "education": profile.get('education', []),
            "certifications": profile.get('certifications', {}),
            "languages": profile.get('languages', []),
            "availability": profile.get('availability', {}),
            "why_me": self._prepare_why_me(job_context),
            "soft_skills": profile.get('soft_skills', []),
            "methodologies": profile.get('methodologies', []),
            "outils": profile.get('outils', [])
        }
        
        return self.template.render(**context)
    
    def generate_pdf(self, job_id: str, job_context: dict = None, output_dir: Path = None) -> Path:
        if output_dir is None:
            output_dir = Config.OUTPUT_DIR / f"job_{job_id}"
        else:
            output_dir = Path(output_dir) / f"job_{job_id}"
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        html_content = self.generate_html(job_context)
        
        pdf_path = output_dir / 'cv.pdf'
        
        HTML(string=html_content).write_pdf(pdf_path)
        
        self.logger.info(f"CV PDF generated: {pdf_path}")
        
        return pdf_path
    
    def generate_all_cvs(self, jobs_filtered_path=None):
        if jobs_filtered_path is None:
            jobs_filtered_path = Config.DATA_DIR / 'jobs_it_filtered.json'
        
        with open(jobs_filtered_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        jobs = data.get('jobs', [])
        self.logger.info(f"Generating CVs for {len(jobs)} jobs...")
        
        generated = []
        for job in jobs:
            job_id = job['job_id']
            try:
                pdf_path = self.generate_pdf(job_id, job_context=job)
                generated.append({
                    "job_id": job_id,
                    "title": job['title'],
                    "company": job.get('company', 'N/A'),
                    "cv_path": str(pdf_path)
                })
            except Exception as e:
                self.logger.error(f"Error generating CV for job {job_id}: {e}")
        
        self.logger.info(f"Generated {len(generated)} CVs")
        return generated


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--job-id', type=str, help='Job ID to generate CV for')
    parser.add_argument('--template', action='store_true', help='Generate template only')
    parser.add_argument('--job-context', type=str, help='Path to job context JSON file')
    args = parser.parse_args()
    
    generator = CVGenerator()
    
    job_context = None
    if args.job_context:
        with open(args.job_context, 'r') as f:
            job_context = json.load(f)
    
    if args.job_id:
        pdf_path = generator.generate_pdf(args.job_id, job_context=job_context)
        print(f"CV generated: {pdf_path}")
    elif args.template:
        html_content = generator.generate_html(job_context)
        output_path = Config.OUTPUT_DIR / 'cv_template.html'
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        print(f"Template HTML generated: {output_path}")
    else:
        print("Use --job-id JOB_ID or --template")
        parser.print_help()
