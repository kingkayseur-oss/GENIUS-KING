# ===================== GENIUS KING : CONFIGURATION =====================
import os
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9146320499:AAFruYfDPQmK0Wu1KBNXnzl63EgcIF8jW1w")

# Clés API Google AI Studio (le bot essaie la 1ère, puis passe à la suivante si erreur/quota)
# Mets ici N'IMPORTE QUELLES clés (le bot reconnaît le site tout seul) :
# Google AI Studio (AIza... / AQ....), Groq (gsk_...), OpenRouter (sk-or-...), Cerebras (csk-...),
# NVIDIA (nvapi-...), Mistral, OpenAI (sk-...). Pour forcer un site : "mistral:ta_cle", "groq:ta_cle"
# Sur Render : variables API_KEY_1 ... API_KEY_6 (ou GEMINI_KEY_1..4 comme avant).
API_KEYS = [
    os.environ.get("API_KEY_1") or os.environ.get("GEMINI_KEY_1", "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"),
    os.environ.get("API_KEY_2") or os.environ.get("GEMINI_KEY_2", "https://obitotechapis.devs.surf/ai/gpt"),
    os.environ.get("API_KEY_3") or os.environ.get("GEMINI_KEY_3", "https://obitotechapis.devs.surf/ai/claude"),
    os.environ.get("API_KEY_4") or os.environ.get("GEMINI_KEY_4", "https://obitotechapis.devs.surf/ai/imagine?q=prompt"),
    os.environ.get("API_KEY_5", ""),
    os.environ.get("API_KEY_6", ""),
]

# Sites compatibles (format OpenAI) : url + modèles essayés dans l'ordre
PROVIDERS = {
    "groq": {"base": "https://api.groq.com/openai/v1", "models": ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"]},
    "openrouter": {"base": "https://openrouter.ai/api/v1", "models": ["meta-llama/llama-3.3-70b-instruct:free", "deepseek/deepseek-chat-v3-0324:free"]},
    "cerebras": {"base": "https://api.cerebras.ai/v1", "models": ["llama-3.3-70b", "gpt-oss-120b"]},
    "nvidia": {"base": "https://integrate.api.nvidia.com/v1", "models": ["meta/llama-3.3-70b-instruct"]},
    "mistral": {"base": "https://api.mistral.ai/v1", "models": ["mistral-small-latest"]},
    "openai": {"base": "https://api.openai.com/v1", "models": ["gpt-4o-mini"]},
}

ADMIN_ID = int(os.environ.get("ADMIN_ID", "7635385123"))   # TON ID Telegram (envoie /start à @userinfobot pour le connaître) -> illimité + gestion

BOT_NAME = "GENIUS KING"
CREATOR = os.environ.get("CREATOR", "𝙼𝚁 𝙺𝙸𝙽𝙶 𝙺𝙰𝚈𝚂𝙴𝚄𝚁 𝚃𝙷𝙴 𝙶𝙻𝙸𝚃𝙲𝙷 𝙳𝙴𝚅")
CHANNEL = os.environ.get("CHANNEL", "@PhenixGuy")          # @username de ta chaîn (le bot doit y être admin)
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

CHAT_MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.1-flash-lite", "gemini-2.5-flash"]
TTS_MODELS = ["gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"]
IMAGE_MODELS = ["gemini-3.1-flash-image", "gemini-3.1-flash-lite-image", "gemini-2.5-flash-image"]
VIDEO_MODEL = "veo-3.0-fast-generate-001"

DB_PATH = os.environ.get("DB_PATH", "genius_king.db")  # sur Render : /data/genius_king.db
