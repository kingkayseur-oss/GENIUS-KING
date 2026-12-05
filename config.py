# ===================== GENIUS KING : CONFIGURATION =====================
import os
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9146320499:AAFruYfDPQmK0Wu1KBNXnzl63EgcIF8jW1w")

# Clés API Google AI Studio (le bot essaie la 1ère, puis passe à la suivante si erreur/quota)
GEMINI_KEYS = [
    os.environ.get("GEMINI_KEY_1", "AQ.Ab8RN6Iiqo6i-S_8KJH-TPpB3txc5vOzftpRGaaC1S4eoCC77g"),
    os.environ.get("GEMINI_KEY_2", "https://obitotechapis.devs.surf/ai/mixtral"),
    os.environ.get("GEMINI_KEY_3", "https://obitotechapis.devs.surf/ai/imagine?q=prompt"),
    os.environ.get("GEMINI_KEY_4", "https://obitotechapis.devs.surf/ai/gpt"),
]

ADMIN_ID = int(os.environ.get("ADMIN_ID", "7635385123"))   # TON ID Telegram (envoie /start à @userinfobot pour le connaître) -> illimité + gestion

BOT_NAME = "GENIUS KING"
CREATOR = os.environ.get("CREATOR", "㊡👨‍💻ʕ˖͜͡˖‍𝐌𝐑 𝐊𝐈𝐍𝐆 𝐊𝐀𝐘𝐒𝐄𝐔𝐑🍓𓁛")
CHANNEL = os.environ.get("CHANNEL", "@PhenixGuy")          # @username de ta chaîne (le bot doit y être admin)
GROUP = os.environ.get("GROUP", "@phenixchat")           # @username de ton groupe (le bot doit y être admin)
CHANNEL_LINK = os.environ.get("CHANNEL_LINK", "https://t.me/PhenixGuy")
GROUP_LINK = os.environ.get("GROUP_LINK", "https://t.me/phenixchat")

# Paiement
PAY_NUMBER = "+242065311655"
PAY_NAME = os.environ.get("PAY_NAME", "BERPAUL")            # nom du compte Mobile Money

# Liens Chariow (optionnel) : colle un lien de paiement par offre, sinon laisse ""
CHARIOW_LINKS = {"1s": "", "2s": "", "3s": "", "1m": "", "2m": "", "3m": ""}

# Limites (tu les changes ici)
FREE_LIMIT = 10          # messages gratuits par jour
FIRST_DAY_BONUS = 15     # limite le 1er jour d'utilisation
PREMIUM_LIMIT = 500      # messages par jour en premium
IMAGE_COST = 1           # coût d'une image (en messages)
VIDEO_COST = 5           # coût d'une vidéo
VIDEO_PREMIUM_ONLY = True

# Offres : clé -> (nom, jours, prix en FCFA)
PLANS = {
    "1s": ("1 semaine", 7, 2000),
    "2s": ("2 semaines", 14, 4500),
    "3s": ("3 semaines", 21, 6000),
    "1m": ("1 mois", 30, 8000),
    "2m": ("2 mois", 60, 10000),
    "3m": ("3 mois", 90, 11500),
}

# Pays : (nom, devise, taux pour 1 FCFA)  -> taux approximatifs, modifie-les quand tu veux
COUNTRIES = [
    ("🇨🇬 Congo-Brazzaville", "FCFA", 1),
    ("🇨🇲 Cameroun / Gabon / Tchad", "FCFA", 1),
    ("🇨🇮 Côte d'Ivoire / Sénégal / Mali / Bénin", "FCFA (XOF)", 1),
    ("🇨🇩 RD Congo", "CDF", 4.6),
    ("🇫🇷 France / Europe", "EUR", 1 / 655.957),
    ("🇺🇸 USA / Autres", "USD", 1 / 600),
    ("🇳🇬 Nigeria", "NGN", 2.6),
    ("🇬🇭 Ghana", "GHS", 0.02),
    ("🇲🇦 Maroc", "MAD", 0.0155),
]

# Voix disponibles (voix Gemini)
VOICES = {"Kore": "Femme douce", "Puck": "Homme énergique", "Charon": "Homme grave",
          "Fenrir": "Homme puissant", "Aoede": "Femme claire", "Zephyr": "Femme vive"}
DEFAULT_VOICE = "Charon"

CHAT_MODEL = "gemini-2.5-flash"
TTS_MODEL = "gemini-2.5-flash-preview-tts"
IMAGE_MODEL = "gemini-2.5-flash-image"
VIDEO_MODEL = "veo-3.0-fast-generate-001"

DB_PATH = os.environ.get("DB_PATH", "genius_king.db")  # sur Render : /data/genius_king.db
