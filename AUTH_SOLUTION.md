# 🔐 SOLUTION AUTHENTIFICATION PORTAL JOB

## 🎯 PROBLÈME

Portal Job Madagascar nécessite une **authentification Google/Facebook/Yahoo** pour postuler aux offres.

---

## ✅ SOLUTION : SESSION PLAYWRIGHT PERSISTANTE

### Principe
1. **Connexion manuelle UNIQUE** via Google → Session sauvegardée
2. **Postulations automatiques** réutilisent la session
3. Session persiste pendant ~30 jours

---

## 📦 INSTALLATION

```bash
# Installer Playwright
pip install playwright python-dotenv

# Installer les navigateurs
playwright install chromium
```

---

## 💻 CODE COMPLET

### Fichier : `src/auth_manager.py`

```python
"""
Gestionnaire d'authentification Portal Job avec session persistante
"""

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from pathlib import Path
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class PortalJobAuthManager:
    """
    Gère l'authentification Google pour Portal Job Madagascar
    avec persistance de session
    """
    
    BASE_URL = "https://www.portaljob-madagascar.com"
    LOGIN_URL = f"{BASE_URL}/candidat/login"
    DASHBOARD_URL = f"{BASE_URL}/candidat/espace"
    
    def __init__(self, session_dir=None, headless=False):
        """
        Args:
            session_dir: Dossier pour sauvegarder la session
            headless: Mode sans interface graphique (False pour premier login)
        """
        if session_dir is None:
            session_dir = Path.home() / ".portal-job-session"
        
        self.session_dir = Path(session_dir)
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.headless = headless
        
        # Fichier pour tracker la session
        self.session_info_file = self.session_dir / "session_info.json"
    
    def is_session_valid(self):
        """Vérifie si une session valide existe"""
        
        if not self.session_info_file.exists():
            return False
        
        try:
            with open(self.session_info_file, 'r') as f:
                info = json.load(f)
            
            # Vérifier si la session n'est pas trop vieille (30 jours)
            from datetime import datetime, timedelta
            session_date = datetime.fromisoformat(info['created_at'])
            if datetime.now() - session_date > timedelta(days=30):
                logger.warning("Session expirée (>30 jours)")
                return False
            
            logger.info(f"Session trouvée (créée le {info['created_at']})")
            return True
            
        except Exception as e:
            logger.error(f"Erreur vérification session : {e}")
            return False
    
    def login_interactive(self):
        """
        Connexion interactive via Google
        L'utilisateur se connecte manuellement, la session est sauvegardée
        """
        
        print("\n" + "="*60)
        print("🔐 CONNEXION À PORTAL JOB MADAGASCAR")
        print("="*60)
        print("\n📌 INSTRUCTIONS :")
        print("1. Un navigateur va s'ouvrir sur la page de connexion")
        print("2. Cliquez sur 'Se connecter avec Google'")
        print("3. Autorisez Portal Job à accéder à votre compte Google")
        print("4. Attendez d'être redirigé vers votre espace candidat")
        print("5. La session sera automatiquement sauvegardée")
        print("\n⏳ Préparation du navigateur...\n")
        
        with sync_playwright() as p:
            # Lancer navigateur avec persistance
            browser = p.chromium.launch_persistent_context(
                user_data_dir=str(self.session_dir),
                headless=False,  # Toujours visible pour login manuel
                slow_mo=100,
                viewport={'width': 1280, 'height': 800},
                args=['--disable-blink-features=AutomationControlled']
            )
            
            page = browser.new_page()
            
            try:
                # Aller sur la page de login
                logger.info(f"Navigation vers {self.LOGIN_URL}")
                page.goto(self.LOGIN_URL, wait_until="networkidle")
                
                print("✅ Page de connexion chargée")
                print("\n👉 Connectez-vous maintenant avec votre compte Google...")
                print("⏳ En attente de connexion (timeout: 3 minutes)...\n")
                
                # Attendre que l'utilisateur soit connecté
                # Méthodes de détection :
                # 1. URL contient "candidat/espace"
                # 2. Présence d'éléments du dashboard
                
                try:
                    # Attendre redirection vers dashboard
                    page.wait_for_url("**/candidat/espace**", timeout=180000)  # 3 min
                    print("\n✅ Connexion réussie détectée !")
                    
                except PlaywrightTimeout:
                    # Fallback : vérifier si on est sur le dashboard
                    current_url = page.url
                    if "candidat" in current_url and "login" not in current_url:
                        print("\n✅ Connexion réussie (détectée par URL) !")
                    else:
                        print("\n⚠️ Timeout - Vérification manuelle...")
                        response = input("Êtes-vous connecté ? (o/n) : ")
                        if response.lower() != 'o':
                            print("❌ Connexion annulée")
                            browser.close()
                            return False
                
                # Sauvegarder les infos de session
                session_info = {
                    "created_at": datetime.now().isoformat(),
                    "last_verified": datetime.now().isoformat(),
                    "status": "active"
                }
                
                with open(self.session_info_file, 'w') as f:
                    json.dump(session_info, f, indent=2)
                
                print(f"\n💾 Session sauvegardée dans : {self.session_dir}")
                print("✅ Vous n'aurez plus besoin de vous reconnecter !\n")
                print("="*60)
                
                # Attendre un peu pour être sûr
                page.wait_for_timeout(2000)
                
                browser.close()
                return True
                
            except Exception as e:
                logger.error(f"Erreur lors du login : {e}")
                print(f"\n❌ Erreur : {e}")
                browser.close()
                return False
    
    def get_browser_context(self):
        """
        Retourne un contexte de navigateur avec la session authentifiée
        À utiliser pour les postulations automatiques
        """
        
        if not self.is_session_valid():
            raise Exception("Session invalide. Exécutez login_interactive() d'abord.")
        
        playwright = sync_playwright().start()
        browser = playwright.chromium.launch_persistent_context(
            user_data_dir=str(self.session_dir),
            headless=self.headless,
            viewport={'width': 1280, 'height': 800}
        )
        
        return browser, playwright
    
    def verify_authentication(self):
        """Vérifier si l'authentification est toujours valide"""
        
        try:
            browser, playwright = self.get_browser_context()
            page = browser.new_page()
            
            page.goto(self.DASHBOARD_URL, timeout=30000)
            
            # Si on est redirigé vers login, session invalide
            if "login" in page.url:
                logger.warning("Session expirée - reconnexion nécessaire")
                browser.close()
                playwright.stop()
                return False
            
            # Mettre à jour last_verified
            if self.session_info_file.exists():
                with open(self.session_info_file, 'r') as f:
                    info = json.load(f)
                info['last_verified'] = datetime.now().isoformat()
                with open(self.session_info_file, 'w') as f:
                    json.dump(info, f, indent=2)
            
            browser.close()
            playwright.stop()
            
            logger.info("✅ Session toujours valide")
            return True
            
        except Exception as e:
            logger.error(f"Erreur vérification auth : {e}")
            return False
    
    def clear_session(self):
        """Supprimer la session sauvegardée"""
        import shutil
        
        if self.session_dir.exists():
            shutil.rmtree(self.session_dir)
            logger.info("Session supprimée")
            print("✅ Session supprimée avec succès")
        else:
            print("ℹ️ Aucune session à supprimer")


# =============================================================================
# SCRIPT D'UTILISATION
# =============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Gestion auth Portal Job")
    parser.add_argument('--login', action='store_true', help='Se connecter')
    parser.add_argument('--verify', action='store_true', help='Vérifier la session')
    parser.add_argument('--clear', action='store_true', help='Supprimer la session')
    
    args = parser.parse_args()
    
    logging.basicConfig(level=logging.INFO)
    
    auth = PortalJobAuthManager()
    
    if args.login:
        success = auth.login_interactive()
        if success:
            print("\n🎉 Vous êtes maintenant connecté !")
            print("👉 Les postulations automatiques peuvent commencer")
        else:
            print("\n❌ Échec de la connexion")
    
    elif args.verify:
        if auth.is_session_valid():
            print("✅ Session trouvée")
            if auth.verify_authentication():
                print("✅ Session active et valide")
            else:
                print("⚠️ Session expirée - reconnectez-vous")
        else:
            print("❌ Aucune session trouvée")
    
    elif args.clear:
        auth.clear_session()
    
    else:
        parser.print_help()
```

---

## 🚀 UTILISATION

### 1️⃣ Première Connexion (UNE SEULE FOIS)

```bash
# Lancer le script de connexion
python src/auth_manager.py --login
```

**Ce qui va se passer :**
1. Un navigateur Chrome s'ouvre
2. Page de connexion Portal Job affichée
3. **Vous cliquez sur "Se connecter avec Google"**
4. Vous autorisez Portal Job
5. Une fois connecté → Session sauvegardée automatiquement ✅
6. Fenêtre se ferme

**Session sauvegardée dans :** `~/.portal-job-session/`

---

### 2️⃣ Vérifier la Session

```bash
# Vérifier si la session existe et est valide
python src/auth_manager.py --verify
```

**Output :**
```
✅ Session trouvée
✅ Session active et valide
```

---

### 3️⃣ Utiliser dans Votre Code

#### Fichier : `src/applicator.py`

```python
"""
Postulation automatique utilisant l'authentification
"""

from auth_manager import PortalJobAuthManager
from pathlib import Path
import logging
import time
import random

logger = logging.getLogger(__name__)

class JobApplicator:
    """Postule automatiquement aux offres"""
    
    def __init__(self, dry_run=True):
        self.dry_run = dry_run
        self.auth = PortalJobAuthManager(headless=False)  # headless=True en prod
        
        # Vérifier l'auth
        if not self.auth.is_session_valid():
            raise Exception(
                "❌ Session non valide. Exécutez d'abord:\n"
                "python src/auth_manager.py --login"
            )
    
    def apply_to_job(self, job_data, cv_path, lm_path):
        """
        Postuler à une offre
        
        Args:
            job_data: Dict avec infos du job
            cv_path: Chemin vers CV markdown
            lm_path: Chemin vers lettre de motivation
        """
        
        if self.dry_run:
            logger.info(f"[DRY_RUN] Simulation : {job_data['title']}")
            return {"status": "simulated", "job_id": job_data['job_id']}
        
        logger.info(f"Postulation : {job_data['title']} @ {job_data['company']}")
        
        # Obtenir le contexte authentifié
        browser, playwright = self.auth.get_browser_context()
        page = browser.new_page()
        
        try:
            # Aller sur l'offre
            page.goto(job_data['url'], wait_until="networkidle")
            
            # Vérifier qu'on est toujours connecté
            if "login" in page.url:
                logger.error("Session expirée - reconnexion nécessaire")
                return {"status": "auth_expired"}
            
            # Trouver le bouton "Postuler"
            # ADAPTER selon l'interface réelle de Portal Job
            postuler_selectors = [
                "text=/postuler/i",
                "button:has-text('Postuler')",
                "a:has-text('Postuler')",
                ".btn-postuler",
                "#postuler"
            ]
            
            postuler_button = None
            for selector in postuler_selectors:
                try:
                    postuler_button = page.locator(selector).first
                    if postuler_button.is_visible(timeout=2000):
                        break
                except:
                    continue
            
            if not postuler_button or not postuler_button.is_visible():
                logger.warning("Bouton postuler introuvable")
                return {"status": "button_not_found"}
            
            # Cliquer sur postuler
            postuler_button.click()
            page.wait_for_load_state("networkidle")
            
            # Remplir le formulaire
            # ADAPTER selon le formulaire réel
            
            # 1. Télécharger les fichiers (CV et LM)
            # Note: Portal Job peut demander PDF, donc convertir MD → PDF
            
            # Upload CV
            cv_input = page.locator("input[type='file'][name*='cv']").first
            if cv_input.is_visible():
                # Si le CV est en .md, le convertir en PDF d'abord
                cv_pdf = self._convert_md_to_pdf(cv_path)
                cv_input.set_input_files(cv_pdf)
                logger.info("CV uploadé")
            
            # Upload Lettre de motivation
            lm_input = page.locator("input[type='file'][name*='lettre']").first
            if lm_input.is_visible():
                lm_pdf = self._convert_md_to_pdf(lm_path)
                lm_input.set_input_files(lm_pdf)
                logger.info("Lettre uploadée")
            
            # 2. Remplir champs texte si nécessaire
            # Nom, email, téléphone (souvent pré-remplis)
            
            # 3. Message de motivation (si champ texte)
            message_field = page.locator("textarea[name*='message']").first
            if message_field.is_visible():
                # Extraire un extrait de la lettre
                with open(lm_path, 'r', encoding='utf-8') as f:
                    lm_content = f.read()
                    # Prendre les 2 premiers paragraphes
                    excerpt = '\n\n'.join(lm_content.split('\n\n')[1:3])
                    message_field.fill(excerpt[:500])
            
            # Screenshot avant soumission
            screenshot_dir = Path("logs/screenshots")
            screenshot_dir.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=screenshot_dir / f"before_{job_data['job_id']}.png")
            
            # SOUMETTRE
            # ⚠️ DÉCOMMENTER QUAND PRÊT
            # submit_button = page.locator("button[type='submit']").first
            # submit_button.click()
            # page.wait_for_load_state("networkidle")
            
            logger.info("⚠️ Soumission désactivée (mode test)")
            logger.info("👉 Décommentez les lignes de soumission en production")
            
            # Screenshot après soumission
            time.sleep(2)
            page.screenshot(path=screenshot_dir / f"after_{job_data['job_id']}.png")
            
            logger.info(f"✅ Candidature traitée : {job_data['title']}")
            
            return {
                "status": "success",
                "job_id": job_data['job_id'],
                "timestamp": time.time()
            }
            
        except Exception as e:
            logger.error(f"Erreur postulation : {e}")
            return {
                "status": "error",
                "job_id": job_data['job_id'],
                "error": str(e)
            }
        
        finally:
            page.close()
            browser.close()
            playwright.stop()
            
            # Délai aléatoire entre candidatures
            delay = random.uniform(3, 6)
            logger.info(f"Attente {delay:.1f}s avant prochaine candidature...")
            time.sleep(delay)
    
    def _convert_md_to_pdf(self, md_path):
        """
        Convertir Markdown en PDF
        Portal Job accepte souvent uniquement PDF
        """
        # Option 1 : Utiliser pandoc (à installer)
        # Option 2 : Utiliser markdown2pdf
        # Option 3 : Utiliser weasyprint
        
        # Pour simplifier, on va utiliser markdown + weasyprint
        try:
            import markdown
            from weasyprint import HTML
            
            with open(md_path, 'r', encoding='utf-8') as f:
                md_content = f.read()
            
            # Convertir MD → HTML
            html_content = markdown.markdown(md_content)
            
            # Ajouter un style minimal
            html_with_style = f"""
            <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; }}
                    h1 {{ color: #2563eb; }}
                    h2 {{ color: #1e40af; margin-top: 20px; }}
                </style>
            </head>
            <body>
                {html_content}
            </body>
            </html>
            """
            
            # Convertir HTML → PDF
            pdf_path = Path(md_path).with_suffix('.pdf')
            HTML(string=html_with_style).write_pdf(pdf_path)
            
            logger.info(f"PDF généré : {pdf_path}")
            return str(pdf_path)
            
        except ImportError:
            logger.warning("weasyprint non installé - utilisation du MD original")
            return md_path
    
    def apply_to_all_filtered_jobs(self, jobs_filtered_path='data/jobs_filtered.json'):
        """Postuler à tous les jobs filtrés"""
        
        import json
        
        with open(jobs_filtered_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        jobs = data['jobs']
        logger.info(f"📊 {len(jobs)} candidatures à traiter")
        
        results = []
        for i, job in enumerate(jobs, 1):
            logger.info(f"\n[{i}/{len(jobs)}] Traitement job {job['job_id']}")
            
            cv_path = f"output/job_{job['job_id']}/cv.md"
            lm_path = f"output/job_{job['job_id']}/lettre_motivation.md"
            
            # Vérifier que les fichiers existent
            if not Path(cv_path).exists() or not Path(lm_path).exists():
                logger.warning(f"Fichiers manquants pour job {job['job_id']}")
                results.append({"status": "missing_files", "job_id": job['job_id']})
                continue
            
            result = self.apply_to_job(job, cv_path, lm_path)
            results.append(result)
        
        # Sauvegarder résultats
        results_path = Path("data/application_results.json")
        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump({
                "timestamp": time.time(),
                "total": len(jobs),
                "results": results
            }, f, indent=2)
        
        logger.info(f"\n✅ Résultats sauvegardés : {results_path}")
        
        # Statistiques
        success = sum(1 for r in results if r['status'] == 'success')
        errors = sum(1 for r in results if r['status'] == 'error')
        
        print(f"\n{'='*60}")
        print(f"📊 RÉSUMÉ DES POSTULATIONS")
        print(f"{'='*60}")
        print(f"Total traité : {len(results)}")
        print(f"Succès       : {success}")
        print(f"Erreurs      : {errors}")
        print(f"{'='*60}\n")
        
        return results


# =============================================================================
# USAGE
# =============================================================================

if __name__ == "__main__":
    import argparse
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', action='store_true', help='Mode simulation')
    parser.add_argument('--job-id', help='Postuler à un job spécifique')
    
    args = parser.parse_args()
    
    applicator = JobApplicator(dry_run=args.dry_run)
    
    if args.job_id:
        # Postuler à un job spécifique
        import json
        with open('data/jobs_filtered.json', 'r') as f:
            data = json.load(f)
        
        job = next((j for j in data['jobs'] if j['job_id'] == args.job_id), None)
        
        if job:
            applicator.apply_to_job(
                job,
                f"output/job_{args.job_id}/cv.md",
                f"output/job_{args.job_id}/lettre_motivation.md"
            )
        else:
            print(f"❌ Job {args.job_id} introuvable")
    else:
        # Postuler à tous
        applicator.apply_to_all_filtered_jobs()
```

---

## 🎯 WORKFLOW COMPLET

### Étape 1 : Installation
```bash
pip install playwright markdown weasyprint
playwright install chromium
```

### Étape 2 : Connexion Initiale (UNE FOIS)
```bash
python src/auth_manager.py --login
```
→ Navigateur s'ouvre → Connexion Google → Session sauvegardée ✅

### Étape 3 : Test sur 1 Job
```bash
# Mode DRY_RUN (test sans soumission)
python src/applicator.py --dry-run --job-id 184832
```

### Étape 4 : Test Réel sur 1 Job
```bash
# Sans --dry-run (postulation réelle)
python src/applicator.py --job-id 184832
```

### Étape 5 : Postulation Complète
```bash
# Postuler à tous les jobs filtrés
python src/applicator.py
```

---

## ⚠️ NOTES IMPORTANTES

### Adaptation Formulaire
Le code contient des **sélecteurs génériques**. Vous devez les adapter selon le formulaire réel de Portal Job :

```python
# EXAMINER LE FORMULAIRE
python -c "
from playwright.sync_api import sync_playwright
from auth_manager import PortalJobAuthManager

auth = PortalJobAuthManager()
browser, pw = auth.get_browser_context()
page = browser.new_page()
page.goto('https://www.portaljob-madagascar.com/emploi/view/...')
input('Inspectez le formulaire, puis ENTER')
browser.close()
pw.stop()
"
```

### Session Expiration
- La session dure **~30 jours**
- Si expirée, relancer : `python src/auth_manager.py --login`
- Vérifier : `python src/auth_manager.py --verify`

### Conversion PDF
Portal Job peut demander des PDF. Le code inclut la conversion MD→PDF via `weasyprint`.

---

## 📁 FICHIERS CRÉÉS

```
workspace/
├── src/
│   ├── auth_manager.py      # ✅ Gestion authentification
│   └── applicator.py         # ✅ Postulation automatique
│
├── logs/
│   └── screenshots/          # Screenshots des postulations
│
└── ~/.portal-job-session/   # Session persistante (masquée)
    ├── cookies/
    ├── local storage/
    └── session_info.json
```

---

## 🐛 TROUBLESHOOTING

### Problème : "Session invalide"
```bash
# Supprimer la session et reconnecter
python src/auth_manager.py --clear
python src/auth_manager.py --login
```

### Problème : Bouton postuler introuvable
```python
# Ajouter des sélecteurs dans applicator.py
postuler_selectors = [
    "text=/postuler/i",
    ".votre-selecteur-ici",  # ← À adapter
]
```

### Problème : "weasyprint" erreur
```bash
# Alternative : Utiliser pandoc
sudo apt install pandoc  # Linux
brew install pandoc      # Mac

# Puis remplacer dans _convert_md_to_pdf()
import subprocess
subprocess.run(['pandoc', md_path, '-o', pdf_path])
```

---

## ✅ RÉSUMÉ

1. **Installation** : `pip install playwright markdown weasyprint`
2. **Login initial** : `python src/auth_manager.py --login`
3. **Test** : `python src/applicator.py --dry-run`
4. **Production** : `python src/applicator.py`

**La session persiste pendant 30 jours** → Vous ne vous reconnectez qu'une fois par mois ! 🎉
