"""Crée le fichier .env.creation du bot « Création » (lancé par installer_bot_creation.bat)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV, CREA = ROOT / ".env", ROOT / ".env.creation"


def lire(path: Path) -> dict:
    out = {}
    if path.exists():
        for ligne in path.read_text(encoding="utf-8").splitlines():
            if "=" in ligne and not ligne.strip().startswith("#"):
                k, v = ligne.split("=", 1)
                out[k.strip()] = v.strip()
    return out


def demander(texte: str, exemple: str, test, actuel: str = "") -> str:
    while True:
        print(f"\n{texte}\nExemple : {exemple}")
        if actuel:
            print("(Entrée seule = garder la valeur actuelle)")
        v = input("Colle la valeur (clic droit = coller), puis Entrée :\n").strip().strip("\"'")
        if not v and actuel:
            return actuel
        if test(v):
            return v
        print("⚠️ Ça ne ressemble pas à ce qui est attendu, recommence.")


def main():
    coach = lire(ENV)
    if not coach.get("CLAUDE_CODE_OAUTH_TOKEN") and not coach.get("ANTHROPIC_API_KEY"):
        print("\nInstalle et configure d'abord l'agent principal (install.bat).\n")
        sys.exit(1)
    if not coach.get("GITHUB_TOKEN"):
        print("\n⚠️ Ton agent principal n'a pas de clé GitHub (GITHUB_TOKEN) : le bot Création en a besoin")
        print("pour écrire dans ta boîte à idées. Ajoute-la d'abord avec modifier_cle.bat.\n")
        sys.exit(1)
    old = lire(CREA)
    others = {coach.get("TELEGRAM_BOT_TOKEN"), lire(ROOT / ".env.box").get("TELEGRAM_BOT_TOKEN")}
    print("\n=== Bot « Création » (carnet de l'Agent Création) ===")
    print("Il te faut 1 seule chose : un NOUVEAU bot Telegram.")
    print("Dans Telegram : @BotFather > /newbot (ex. nom « Ben&Fit Création », identifiant benfit_creation_bot)")
    print("Il reprend tout seul ton compte Claude et ta clé GitHub de l'agent principal.")
    token = demander("Token du NOUVEAU bot Telegram", "123456789:AA...",
                     lambda v: bool(re.match(r"^\d{6,}:[\w-]{30,}$", v)), old.get("TELEGRAM_BOT_TOKEN", ""))
    if token in others:
        print("\n⚠️ Ce token est déjà utilisé par un autre de tes bots. Crée-en un nouveau avec /newbot.")
        sys.exit(1)
    lignes = [
        "# Bot « Création » : boîte à idées + fiches de D.A. Ne partage jamais ce fichier.",
        f"CLAUDE_CODE_OAUTH_TOKEN={coach.get('CLAUDE_CODE_OAUTH_TOKEN', '')}",
        f"AUTH_MODE={coach.get('AUTH_MODE', 'abonnement')}",
        f"ANTHROPIC_API_KEY={coach.get('ANTHROPIC_API_KEY', '')}",
        f"TELEGRAM_BOT_TOKEN={token}",
        f"ALLOWED_USER_IDS={coach.get('ALLOWED_USER_IDS', '')}",
        f"OWNER_NAME={coach.get('OWNER_NAME', 'Bene')}",
        f"TIMEZONE={coach.get('TIMEZONE', 'Europe/Paris')}",
        f"MODEL={old.get('MODEL') or coach.get('MODEL', 'claude-sonnet-5-5')}",
        "WEB_SEARCH=true",
        f"GITHUB_TOKEN={coach.get('GITHUB_TOKEN', '')}",
        f"GITHUB_OWNER={coach.get('GITHUB_OWNER', 'Bene72')}",
        f"CREATION_REPO={old.get('CREATION_REPO', 'Bene-Assistant-Content')}",
        "# Réponse à un vocal : texte, voix ou les deux",
        f"VOICE_REPLY={old.get('VOICE_REPLY', 'texte')}",
    ]
    CREA.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print("\n✅ Bot Création configuré (.env.creation).")
    print("Ferme la fenêtre de start.bat et relance-la : tes bots démarrent ensemble.")
    print("Puis écris /start à ton nouveau bot, et /diag pour vérifier.\n")


if __name__ == "__main__":
    main()
