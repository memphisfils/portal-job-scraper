"""
Gestionnaire d'authentification Portal Job avec session persistante
"""

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from pathlib import Path
import json
import logging
from datetime import datetime, timedelta
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.config import Config

logger = logging.getLogger(__name__)


class PortalJobAuthManager:
    BASE_URL = "https://www.portaljob-madagascar.com"
    LOGIN_URL = f"{BASE_URL}/candidat/login"
    DASHBOARD_URL = f"{BASE_URL}/candidat/espace"
    
    def __init__(self, session_dir=None, headless=False):
        if session_dir is None:
            session_dir = Path.home() / ".portal-job-session"
        
        self.session_dir = Path(session_dir)
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.headless = headless
        
        self.session_info_file = self.session_dir / "session_info.json"
    
    def is_session_valid(self):
        if not self.session_info_file.exists():
            return False
        
        try:
            with open(self.session_info_file, 'r') as f:
                info = json.load(f)
            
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
            browser = p.chromium.launch_persistent_context(
                user_data_dir=str(self.session_dir),
                headless=False,
                slow_mo=100,
                viewport={'width': 1280, 'height': 800},
                args=['--disable-blink-features=AutomationControlled']
            )
            
            page = browser.new_page()
            
            try:
                logger.info(f"Navigation vers {self.LOGIN_URL}")
                page.goto(self.LOGIN_URL, wait_until="networkidle")
                
                print("✅ Page de connexion chargée")
                print("\n👉 Connectez-vous maintenant avec votre compte Google...")
                print("⏳ En attente de connexion (timeout: 3 minutes)...\n")
                
                try:
                    page.wait_for_url("**/candidat/espace**", timeout=180000)
                    print("\n✅ Connexion réussie détectée !")
                    
                except PlaywrightTimeout:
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
                
                page.wait_for_timeout(2000)
                browser.close()
                return True
                
            except Exception as e:
                logger.error(f"Erreur lors du login : {e}")
                print(f"\n❌ Erreur : {e}")
                browser.close()
                return False
    
    def get_browser_context(self):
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
        try:
            browser, playwright = self.get_browser_context()
            page = browser.new_page()
            
            page.goto(self.DASHBOARD_URL, timeout=30000)
            
            if "login" in page.url:
                logger.warning("Session expirée - reconnexion nécessaire")
                browser.close()
                playwright.stop()
                return False
            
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
        import shutil
        
        if self.session_dir.exists():
            shutil.rmtree(self.session_dir)
            logger.info("Session supprimée")
            print("✅ Session supprimée avec succès")
        else:
            print("ℹ️ Aucune session à supprimer")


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
