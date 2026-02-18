"""
Postulation automatique utilisant l'authentification Playwright
"""

from pathlib import Path
import sys
import logging
import time
import random
import json

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.config import Config
from src.utils import setup_logging, random_delay
from src.auth_manager import PortalJobAuthManager


class PortalJobApplier:
    def __init__(self, dry_run=None, headless=False):
        self.logger = setup_logging(__name__)
        
        if dry_run is None:
            dry_run = Config.DRY_RUN
        
        self.dry_run = dry_run
        self.headless = headless
        self.auth = PortalJobAuthManager(headless=headless)
        
        if not self.auth.is_session_valid():
            self.logger.warning("Session non valide. Exécutez: python src/auth_manager.py --login")
        
        self.logger.info(f"Portal Job Applier initialized (dry_run={dry_run})")
    
    def apply_to_job(self, job_id: str, cv_pdf_path: Path = None, lettre_motivation: str = None, dry_run: bool = None):
        if dry_run is None:
            dry_run = self.dry_run
        
        job_dir = Config.OUTPUT_DIR / f"job_{job_id}"
        
        if cv_pdf_path is None or not cv_pdf_path.exists():
            cv_pdf_path = job_dir / 'cv.pdf'
        
        if not cv_pdf_path.exists():
            self.logger.error(f"CV PDF not found: {cv_pdf_path}")
            return {"success": False, "error": "CV PDF not found"}
        
        job_info_path = Config.DATA_DIR / 'jobs_filtered.json'
        try:
            with open(job_info_path, 'r') as f:
                data = json.load(f)
                job = next((j for j in data['jobs'] if j['job_id'] == job_id), None)
        except:
            job = None
        
        job_url = job.get('url') if job else f"{Config.BASE_URL}/emploi/view/{job_id}"
        
        self.logger.info(f"{'[DRY_RUN] ' if dry_run else ''}Applying to job {job_id}: {job.get('title', 'Unknown') if job else 'Unknown'}")
        
        if dry_run:
            self.logger.info(f"[DRY_RUN] Would apply to {job_url}")
            self.logger.info(f"[DRY_RUN] Would upload CV: {cv_pdf_path}")
            if lettre_motivation:
                self.logger.info(f"[DRY_RUN] Would submit LM: {lettre_motivation[:100]}...")
            return {"success": True, "dry_run": True, "job_id": job_id}
        
        if not self.auth.is_session_valid():
            self.logger.error("Session invalide. Exécutez: python src/auth_manager.py --login")
            return {"success": False, "error": "Session invalide"}
        
        try:
            browser, playwright = self.auth.get_browser_context()
            page = browser.new_page()
            
            page.goto(job_url, wait_until="networkidle", timeout=30000)
            
            if "login" in page.url.lower():
                self.logger.error("Session expirée - reconnexion nécessaire")
                page.close()
                browser.close()
                playwright.stop()
                return {"success": False, "error": "Session expirée"}
            
            self._handle_apply_form(page, job_id, cv_pdf_path, lettre_motivation)
            
            page.close()
            browser.close()
            playwright.stop()
            
            random_delay()
            
            return {"success": True, "job_id": job_id}
            
        except Exception as e:
            self.logger.error(f"Error applying to job {job_id}: {e}")
            return {"success": False, "error": str(e)}
    
    def _handle_apply_form(self, page, job_id: str, cv_pdf_path: Path, lettre_motivation: str = None):
        try:
            postuler_selectors = [
                "text=/postuler/i",
                "button:has-text('Postuler')",
                "a:has-text('Postuler')",
                ".btn-postuler",
                "#postuler",
                "a[href*='postuler']"
            ]
            
            postuler_button = None
            for selector in postuler_selectors:
                try:
                    elements = page.query_selector_all(selector)
                    for el in elements:
                        if el.is_visible():
                            postuler_button = el
                            break
                    if postuler_button:
                        break
                except:
                    continue
            
            if not postuler_button:
                self.logger.warning(f"Bouton postuler introuvable pour job {job_id}")
                return
            
            postuler_button.click()
            page.wait_for_load_state("networkidle", timeout=10000)
            time.sleep(2)
            
            cv_input = page.query_selector("input[type='file']")
            if cv_input:
                cv_input.set_input_files(str(cv_pdf_path))
                self.logger.info(f"CV uploadé: {cv_pdf_path.name}")
                time.sleep(1)
            
            textareas = page.query_selector_all("textarea")
            for textarea in textareas:
                name = textarea.get_attribute("name") or ""
                placeholder = textarea.get_attribute("placeholder") or ""
                if "message" in name.lower() or "lettre" in name.lower() or "motivation" in placeholder.lower():
                    if lettre_motivation:
                        textarea.fill(lettre_motivation[:2000])
                        self.logger.info("Lettre de motivation copiée")
            
            time.sleep(1)
            
            screenshot_dir = Config.LOG_DIR / 'screenshots'
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(screenshot_dir / f"form_{job_id}.png"))
            
            submit_selectors = [
                "button[type='submit']",
                "input[type='submit']",
                "button:has-text('Envoyer')",
                "button:has-text('Soumettre')",
                "button:has-text('Postuler')",
                ".btn-submit",
                "#submit",
                "button:has-text('Valider')",
                "input[value='Envoyer']",
                "button.btn-primary",
                ".btn.btn-primary"
            ]
            
            submit_button = None
            for selector in submit_selectors:
                try:
                    elements = page.query_selector_all(selector)
                    for el in elements:
                        if el.is_visible():
                            text = el.inner_text().lower() if el.inner_text() else ""
                            if 'envoyer' in text or 'soumettre' in text or 'valider' in text or 'postuler' in text or 'submit' in selector:
                                submit_button = el
                                self.logger.info(f"Bouton trouvé: {selector}")
                                break
                    if submit_button:
                        break
                except Exception as e:
                    continue
            
            if submit_button:
                try:
                    submit_button.click()
                    self.logger.info(f"✅ Candidature soumise pour job {job_id}")
                    time.sleep(3)
                    page.screenshot(path=str(screenshot_dir / f"after_{job_id}.png"))
                except Exception as e:
                    self.logger.warning(f"Erreur clic: {e}")
                    self.logger.info("⚠️ Formulaire prêt - soumission manuelle requise")
            else:
                self.logger.warning(f"Bouton soumettre introuvable pour job {job_id}")
                self.logger.info("⚠️ Formulaire prêt - soumission manuelle requise")
            
        except Exception as e:
            self.logger.error(f"Erreur handle form: {e}")
    
    def apply_to_all_filtered_jobs(self, dry_run: bool = None):
        if dry_run is None:
            dry_run = self.dry_run
        
        jobs_filtered_path = Config.DATA_DIR / 'jobs_filtered.json'
        
        try:
            with open(jobs_filtered_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            jobs = data.get('jobs', [])
        except Exception as e:
            self.logger.error(f"Error loading filtered jobs: {e}")
            return []
        
        self.logger.info(f"📊 {len(jobs)} candidatures à traiter")
        
        results = []
        for i, job in enumerate(jobs, 1):
            job_id = job['job_id']
            
            lm_path = Config.OUTPUT_DIR / f"job_{job_id}" / "lettre_motivation.md"
            lettre_motivation = None
            
            if lm_path.exists():
                with open(lm_path, 'r', encoding='utf-8') as f:
                    lettre_motivation = f.read()
            
            cv_path = Config.OUTPUT_DIR / f"job_{job_id}" / "cv.pdf"
            
            result = self.apply_to_job(job_id, cv_path, lettre_motivation, dry_run)
            result["title"] = job.get('title')
            result["company"] = job.get('company')
            results.append(result)
            
            self.logger.info(f"[{i}/{len(jobs)}] Job {job_id}: {result.get('status', 'unknown')}")
        
        success_count = sum(1 for r in results if r.get("success"))
        
        results_path = Config.DATA_DIR / 'application_results.json'
        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump({
                "timestamp": time.time(),
                "total": len(jobs),
                "results": results
            }, f, indent=2)
        
        self.logger.info(f"✅ Résultats: {success_count}/{len(jobs)} traitées")
        
        return results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--job-id', type=str, help='Job ID to apply to')
    parser.add_argument('--dry-run', action='store_true', default=None)
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    parser.add_argument('--all', action='store_true', help='Apply to all filtered jobs')
    
    args = parser.parse_args()
    
    applier = PortalJobApplier(dry_run=args.dry_run, headless=args.headless)
    
    if args.job_id:
        result = applier.apply_to_job(args.job_id)
        print(result)
    elif args.all:
        results = applier.apply_to_all_filtered_jobs()
        print(f"Applied to {sum(1 for r in results if r.get('success'))}/{len(results)} jobs")
    else:
        parser.print_help()
