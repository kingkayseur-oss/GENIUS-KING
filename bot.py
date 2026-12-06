import os, threading, asyncio, html, io, re, sqlite3, subprocess, time, datetime, logging
from google import genai
from google.genai import types
from telegram import Update, InlineKeyboardButton as B, InlineKeyboardMarkup as KB
from telegram.constants import ParseMode
from telegram.ext import (Application, CommandHandler, MessageHandler, CallbackQueryHandler,
                          ContextTypes, filters)
import config as C
import httpx

def detect(raw):
    raw = raw.strip().strip('"').strip("'")
    if ":" in raw and raw.split(":", 1)[0].lower() in list(C.PROVIDERS) + ["gemini"]:
        p, k = raw.split(":", 1); return p.lower(), k.strip()
    if raw.startswith(("AIza", "AQ.")): return "gemini", raw
    if raw.startswith("gsk_"): return "groq", raw
    if raw.startswith("sk-or-"): return "openrouter", raw
    if raw.startswith("csk-"): return "cerebras", raw
    if raw.startswith("nvapi-"): return "nvidia", raw
    if raw.startswith("sk-"): return "openai", raw
    return "mistral", raw

KEYS = [detect(k) for k in C.API_KEYS if k and k.strip() and not k.strip().startswith("COLLE")]

logging.basicConfig(level=logging.WARNING)
db = sqlite3.connect(C.DB_PATH, check_same_thread=False)
db.execute("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, first_day TEXT,
 premium_until REAL DEFAULT 0, used INTEGER DEFAULT 0, used_day TEXT, voice TEXT, voice_mode INTEGER DEFAULT 0,
 joined INTEGER DEFAULT 0)""")
db.commit()
HIST = {}  # mémoire de conversation

SYSTEM = f"""Tu es {C.BOT_NAME if hasattr(C,'BOT_NAME') else 'GENIUS KING'}, une IA ultra puissante créée par {C.CREATOR}.
Tu parles en français (ou dans la langue de l'utilisateur). Tu es expert en : création de sites web, applications Android (code source),
bots WhatsApp et Telegram, scripts vidéos animées virales TikTok, prompts d'images/vidéos/musiques, paroles de chansons, et formations complètes sur tous les sujets.
Quand on te demande du code, donne un code complet et fonctionnel dans des blocs ```. N'utilise PAS de markdown (pas de **, #, tirets markdown) : écris du texte simple."""

# ---------- utilitaires ----------
def today(): return datetime.date.today().isoformat()

def user(u):
    r = db.execute("SELECT * FROM users WHERE id=?", (u.id,)).fetchone()
    if not r:
        db.execute("INSERT INTO users(id,name,first_day,used_day,voice) VALUES(?,?,?,?,?)",
                   (u.id, u.full_name, today(), today(), C.DEFAULT_VOICE)); db.commit()
        r = db.execute("SELECT * FROM users WHERE id=?", (u.id,)).fetchone()
    cols = [c[0] for c in db.execute("SELECT * FROM users LIMIT 0").description]
    d = dict(zip(cols, r))
    if d["used_day"] != today():
        db.execute("UPDATE users SET used=0, used_day=? WHERE id=?", (today(), u.id)); db.commit()
        d["used"] = 0
    return d

def limits(d):
    if d["id"] == C.ADMIN_ID: return "ADMIN", float("inf")
    if d["premium_until"] > time.time(): return "PREMIUM", C.PREMIUM_LIMIT
    return "GRATUIT", (C.FIRST_DAY_BONUS if d["first_day"] == today() else C.FREE_LIMIT)

def consume(d, n=1):
    _, lim = limits(d)
    if d["used"] + n > lim: return False
    db.execute("UPDATE users SET used=used+? WHERE id=?", (n, d["id"])); db.commit(); return True

def fmt(text):
    """Tout en GRAS (le code reste dans des blocs pour être copiable)."""
    out = []
    for i, seg in enumerate(re.split(r"```(?:\w+)?\n?", text)):
        seg = seg.strip("\n")
        if not seg: continue
        if i % 2:  # code
            for k in range(0, len(seg), 3500): out.append(f"<pre>{html.escape(seg[k:k+3500])}</pre>")
        else:
            seg = re.sub(r"[*#`_]+", "", seg)
            for k in range(0, len(seg), 3500): out.append(f"<b>{html.escape(seg[k:k+3500])}</b>")
    return out or ["<b>...</b>"]

async def say(target, text, **kw):
    for part in fmt(text):
        await target.reply_text(part, parse_mode=ParseMode.HTML, **kw)

async def is_member(bot, uid):
    for chat in (C.CHANNEL, C.GROUP):
        try:
            m = await bot.get_chat_member(chat, uid)
            if m.status in ("left", "kicked"): return False
        except Exception: return False
    return True

# ---------- Gemini ----------
async def gem(fn):
    last = None
    for prov, k in [x for x in KEYS if x[0] == "gemini"]:
        try: return await asyncio.to_thread(fn, genai.Client(api_key=k))
        except Exception as e: last = e
    raise last or RuntimeError("Cette fonction (voix, image, vidéo, analyse) nécessite une clé Google Gemini (aistudio.google.com)")

def first_ok(models, fn):
    """Essaie chaque modèle de la liste jusqu'à ce qu'un marche."""
    last = None
    for m in models:
        try: return fn(m)
        except Exception as e: last = e
    raise last

def tts_ogg(text, voice):
    def run(c):
        cfg = types.GenerateContentConfig(response_modalities=["AUDIO"], speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice))))
        r = first_ok(C.TTS_MODELS, lambda m: c.models.generate_content(model=m, contents=text, config=cfg))
        return r.candidates[0].content.parts[0].inline_data.data
    return run

async def speak(msg, text, voice):
    pcm = await gem(tts_ogg(text[:900], voice))
    p = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "pipe:0",
                        "-c:a", "libopus", "-f", "ogg", "pipe:1"], input=pcm, capture_output=True)
    await msg.reply_voice(io.BytesIO(p.stdout))

def oa_chat(prov, key, messages):
    p = C.PROVIDERS[prov]; hdr = {"Authorization": f"Bearer {key}"}
    def call(m):
        r = httpx.post(p["base"] + "/chat/completions", headers=hdr, json={"model": m, "messages": messages}, timeout=90)
        if r.status_code != 200: raise RuntimeError(f"{r.status_code} {prov}: {r.text[:100]}")
        return r.json()["choices"][0]["message"]["content"]
    last = None
    for m in p["models"]:
        try: return call(m)
        except Exception as e:
            last = e
            if str(e)[:3] in ("401", "403"): raise
    try:  # modèles par défaut périmés : on prend ceux que le site propose
        ids = [x["id"] for x in httpx.get(p["base"] + "/models", headers=hdr, timeout=30).json().get("data", [])]
        if prov == "openrouter": ids = [i for i in ids if i.endswith(":free")]
        ids = [i for i in ids if not any(w in i.lower() for w in ("embed", "whisper", "tts", "guard", "image", "moderation"))]
        for m in ids[:5]:
            try: return call(m)
            except Exception as e: last = e
    except Exception as e: last = last or e
    raise last

async def chat(uid, parts=None, text=None):
    h = HIST.setdefault(uid, [])
    media = parts is not None
    prior = h[-12:]
    last = None
    for prov, key in KEYS:
        try:
            if prov == "gemini":
                contents = [types.Content(role=x["role"], parts=[types.Part(text=x["text"])]) for x in prior]
                contents.append(types.Content(role="user", parts=parts if media else [types.Part(text=text)]))
                def run(c):
                    cfg = types.GenerateContentConfig(system_instruction=SYSTEM)
                    return first_ok(C.CHAT_MODELS, lambda m: c.models.generate_content(model=m, contents=contents, config=cfg).text)
                ans = await asyncio.to_thread(run, genai.Client(api_key=key))
            elif media: continue
            else:
                msgs = [{"role": "system", "content": SYSTEM}] + [{"role": "assistant" if x["role"] == "model" else "user", "content": x["text"]} for x in prior]
                msgs.append({"role": "user", "content": text})
                ans = await asyncio.to_thread(oa_chat, prov, key, msgs)
            h.append({"role": "user", "text": text or "[message vocal ou image]"}); h.append({"role": "model", "text": ans})
            del h[:-20]
            return ans
        except Exception as e: last = e
    if not KEYS: raise RuntimeError("Aucune clé API configurée")
    if media and not any(p == "gemini" for p, _ in KEYS): raise RuntimeError("Les vocaux et images nécessitent une clé Google Gemini")
    raise last

# ---------- accueil ----------
def menu():
    return KB([[B("💎 Premium", callback_data="prem"), B("👤 Mon compte", callback_data="me")],
               [B("🎙 Voix du bot", callback_data="voices"), B("🔊 Mode vocal ON/OFF", callback_data="vmode")],
               [B("ℹ️ Aide", callback_data="help")]])

def join_kb():
    return KB([[B("📢 Rejoindre la chaîne", url=C.CHANNEL_LINK)], [B("👥 Rejoindre le groupe", url=C.GROUP_LINK)],
               [B("✅ Terminé", callback_data="done")]])

async def start(update: Update, ctx):
    d = user(update.effective_user)
    if d["id"] != C.ADMIN_ID and not await is_member(ctx.bot, d["id"]):
        return await update.message.reply_text("<b>👑 GENIUS KING\n\nAvant de commencer, abonne-toi à la chaîne et rejoins le groupe, puis clique sur Terminé.</b>",
                                               parse_mode=ParseMode.HTML, reply_markup=join_kb())
    await welcome(update.message, d)

async def welcome(msg, d):
    txt = (f"Salut chef ! Je suis GENIUS KING, une IA créée par {C.CREATOR}. Je code des sites, des applications, des bots WhatsApp et Telegram, "
           f"je crée des images, des vidéos, des musiques et des formations sur tout. Écris ou envoie-moi un vocal !")
    await msg.reply_text(f"<b>👑 {html.escape(txt)}</b>", parse_mode=ParseMode.HTML, reply_markup=menu())
    try: await speak(msg, txt, d["voice"] or C.DEFAULT_VOICE)
    except Exception: pass

# ---------- boutons ----------
async def buttons(update: Update, ctx):
    q = update.callback_query; await q.answer()
    d = user(q.from_user); data = q.data; m = q.message

    if data == "done":
        if await is_member(ctx.bot, d["id"]): await welcome(m, d)
        else: await m.reply_text("<b>❌ Tu n'as pas encore rejoint la chaîne ET le groupe.</b>", parse_mode=ParseMode.HTML)
    elif data == "me":
        s, lim = limits(d)
        exp = datetime.datetime.fromtimestamp(d["premium_until"]).strftime("%d/%m/%Y") if s == "PREMIUM" else "-"
        used = f"{d['used']}/{'∞' if lim == float('inf') else lim}"
        await m.reply_text(f"<b>👤 Statut : {s}\n📊 Aujourd'hui : {used}\n⏳ Expire : {exp}\n🆔 {d['id']}</b>", parse_mode=ParseMode.HTML)
    elif data == "help":
        await m.reply_text("<b>Commandes :\n/image description\n/video description\n/musique style ou thème\n/formation sujet\n/voix\n/vocal\n/premium\n/compte\n\nTu peux aussi m'envoyer un message vocal.</b>", parse_mode=ParseMode.HTML)
    elif data == "voices":
        await m.reply_text("<b>🎙 Choisis la voix du bot :</b>", parse_mode=ParseMode.HTML,
            reply_markup=KB([[B(f"{k} - {v}", callback_data=f"v:{k}")] for k, v in C.VOICES.items()]))
    elif data.startswith("v:"):
        v = data[2:]; db.execute("UPDATE users SET voice=? WHERE id=?", (v, d["id"])); db.commit()
        await m.reply_text(f"<b>✅ Voix choisie : {v}</b>", parse_mode=ParseMode.HTML)
        try: await speak(m, "Salut chef, voilà ma nouvelle voix.", v)
        except Exception: pass
    elif data == "vmode":
        nv = 0 if d["voice_mode"] else 1
        db.execute("UPDATE users SET voice_mode=? WHERE id=?", (nv, d["id"])); db.commit()
        await m.reply_text(f"<b>🔊 Mode vocal : {'ACTIVÉ' if nv else 'DÉSACTIVÉ'}</b>", parse_mode=ParseMode.HTML)
    elif data == "prem":
        await m.reply_text("<b>💎 Choisis ton offre :</b>", parse_mode=ParseMode.HTML,
            reply_markup=KB([[B(f"{n} - {p} FCFA", callback_data=f"plan:{k}")] for k, (n, _, p) in C.PLANS.items()]))
    elif data.startswith("plan:"):
        k = data[5:]
        await m.reply_text("<b>🌍 Choisis ton pays :</b>", parse_mode=ParseMode.HTML,
            reply_markup=KB([[B(c[0], callback_data=f"cty:{k}:{i}")] for i, c in enumerate(C.COUNTRIES)]))
    elif data.startswith("cty:"):
        _, k, i = data.split(":"); name, days, price = C.PLANS[k]; cn, cur, rate = C.COUNTRIES[int(i)]
        amt = price * rate; amt = f"{amt:,.0f}" if amt >= 100 else f"{amt:.2f}"
        txt = (f"💎 Offre : {name}\n💰 Prix : {amt} {cur}  ({price} FCFA)\n\n📲 Envoie le montant par Mobile Money au :\n{C.PAY_NUMBER}\nNom : {C.PAY_NAME}\n\n"
               f"Ensuite clique sur J'ai payé et envoie la capture d'écran (ou l'ID de transaction).")
        rows = [[B("✅ J'ai payé", callback_data=f"paid:{k}")]]
        if C.CHARIOW_LINKS.get(k): rows.insert(0, [B("💳 Payer en ligne (Chariow)", url=C.CHARIOW_LINKS[k])])
        await m.reply_text(f"<b>{html.escape(txt)}</b>", parse_mode=ParseMode.HTML, reply_markup=KB(rows))
    elif data.startswith("paid:"):
        ctx.user_data["proof"] = data[5:]
        await m.reply_text("<b>📸 Envoie maintenant ta preuve de paiement (capture ou ID transaction).</b>", parse_mode=ParseMode.HTML)
    elif data.startswith("act:") and d["id"] == C.ADMIN_ID:
        _, uid, k = data.split(":"); activate(int(uid), C.PLANS[k][1])
        await m.reply_text(f"<b>✅ Premium {C.PLANS[k][0]} activé pour {uid}</b>", parse_mode=ParseMode.HTML)
        await ctx.bot.send_message(int(uid), f"<b>🎉 Ton Premium {C.PLANS[k][0]} est activé ! Profite bien 👑</b>", parse_mode=ParseMode.HTML)

def activate(uid, days):
    r = db.execute("SELECT premium_until FROM users WHERE id=?", (uid,)).fetchone()
    base = max(time.time(), r[0] if r else 0)
    db.execute("UPDATE users SET premium_until=? WHERE id=?", (base + days * 86400, uid)); db.commit()

# ---------- preuve de paiement ----------
async def proof(update: Update, ctx):
    k = ctx.user_data.pop("proof", None)
    if not k: return False
    u = update.effective_user; n, days, p = C.PLANS[k]
    await ctx.bot.send_message(C.ADMIN_ID, f"<b>💰 Paiement à vérifier\n{html.escape(u.full_name)} (ID {u.id})\nOffre : {n} - {p} FCFA</b>", parse_mode=ParseMode.HTML)
    await update.message.forward(C.ADMIN_ID)
    kb = KB([[B(f"✅ Activer {C.PLANS[x][0]}", callback_data=f"act:{u.id}:{x}")] for x in C.PLANS])
    await ctx.bot.send_message(C.ADMIN_ID, "<b>Choisis la durée à activer (selon le montant reçu) :</b>", parse_mode=ParseMode.HTML, reply_markup=kb)
    await update.message.reply_text("<b>⏳ Preuve envoyée ! Activation après vérification.</b>", parse_mode=ParseMode.HTML)
    return True

# ---------- IA ----------
async def gate(update, ctx, cost=1):
    d = user(update.effective_user)
    if d["id"] != C.ADMIN_ID and not await is_member(ctx.bot, d["id"]):
        await start(update, ctx); return None
    if not consume(d, cost):
        await update.message.reply_text("<b>⛔ Limite atteinte pour aujourd'hui. Passe en 💎 Premium : /premium</b>", parse_mode=ParseMode.HTML); return None
    return d

async def reply_ai(update, d, ans):
    await say(update.message, ans)
    if len(ans) > 3500:
        f = io.BytesIO(ans.encode()); f.name = "genius_king.txt"; await update.message.reply_document(f)
    if d["voice_mode"]:
        try: await speak(update.message, re.sub(r"```.*?```", "", ans, flags=re.S), d["voice"] or C.DEFAULT_VOICE)
        except Exception: pass

async def text(update: Update, ctx):
    if await proof(update, ctx): return
    d = await gate(update, ctx)
    if not d: return
    await ctx.bot.send_chat_action(update.effective_chat.id, "typing")
    try: await reply_ai(update, d, await chat(d["id"], text=update.message.text))
    except Exception as e: await update.message.reply_text(f"<b>⚠️ Erreur IA : {html.escape(str(e)[:200])}</b>", parse_mode=ParseMode.HTML)

async def voice(update: Update, ctx):
    d = await gate(update, ctx)
    if not d: return
    f = await (await update.message.voice.get_file()).download_as_bytearray()
    try:
        ans = await chat(d["id"], [types.Part.from_bytes(data=bytes(f), mime_type="audio/ogg"),
                                   types.Part(text="Écoute ce message vocal et réponds-y directement, de façon naturelle et courte.")])
        d["voice_mode"] = 1
        await reply_ai(update, d, ans)
    except Exception as e: await update.message.reply_text(f"<b>⚠️ Erreur : {html.escape(str(e)[:200])}</b>", parse_mode=ParseMode.HTML)

async def photo(update: Update, ctx):
    if await proof(update, ctx): return
    d = await gate(update, ctx)
    if not d: return
    f = await (await update.message.photo[-1].get_file()).download_as_bytearray()
    try: await reply_ai(update, d, await chat(d["id"], [types.Part.from_bytes(data=bytes(f), mime_type="image/jpeg"),
                        types.Part(text=update.message.caption or "Décris et analyse cette image.")]))
    except Exception as e: await update.message.reply_text(f"<b>⚠️ Erreur : {html.escape(str(e)[:200])}</b>", parse_mode=ParseMode.HTML)

async def cmd_image(update: Update, ctx):
    p = " ".join(ctx.args)
    if not p: return await update.message.reply_text("<b>Ex : /image un lion avec une couronne en or</b>", parse_mode=ParseMode.HTML)
    d = await gate(update, ctx, C.IMAGE_COST)
    if not d: return
    try:
        def run(c):
            r = first_ok(C.IMAGE_MODELS, lambda m: c.models.generate_content(model=m, contents=p))
            for part in r.candidates[0].content.parts:
                if part.inline_data: return part.inline_data.data
        img = await gem(run)
        await update.message.reply_photo(io.BytesIO(img), caption="👑 GENIUS KING")
    except Exception as e: await update.message.reply_text(f"<b>⚠️ Image indisponible : {html.escape(str(e)[:200])}</b>", parse_mode=ParseMode.HTML)

async def cmd_video(update: Update, ctx):
    p = " ".join(ctx.args)
    if not p: return await update.message.reply_text("<b>Ex : /video un chat astronaute qui danse sur la lune, style 3D Pixar</b>", parse_mode=ParseMode.HTML)
    d = user(update.effective_user)
    if C.VIDEO_PREMIUM_ONLY and limits(d)[0] == "GRATUIT":
        return await update.message.reply_text("<b>💎 La vidéo est réservée au Premium : /premium</b>", parse_mode=ParseMode.HTML)
    d = await gate(update, ctx, C.VIDEO_COST)
    if not d: return
    await update.message.reply_text("<b>🎬 Création de la vidéo... patiente 2 à 4 minutes.</b>", parse_mode=ParseMode.HTML)
    try:
        def run(c):
            op = c.models.generate_videos(model=C.VIDEO_MODEL, prompt=p)
            while not op.done: time.sleep(10); op = c.operations.get(op)
            v = op.response.generated_videos[0]; c.files.download(file=v.video); return v.video.video_bytes
        data = await gem(run)
        await update.message.reply_video(io.BytesIO(data), caption="👑 GENIUS KING")
    except Exception as e: await update.message.reply_text(f"<b>⚠️ Vidéo indisponible (il faut une clé avec facturation activée) : {html.escape(str(e)[:150])}</b>", parse_mode=ParseMode.HTML)

async def prompt_cmd(update, ctx, template):
    if not ctx.args: return await update.message.reply_text("<b>Ajoute un sujet après la commande.</b>", parse_mode=ParseMode.HTML)
    d = await gate(update, ctx)
    if not d: return
    try: await reply_ai(update, d, await chat(d["id"], text=template.format(" ".join(ctx.args))))
    except Exception as e: await update.message.reply_text(f"<b>⚠️ {html.escape(str(e)[:200])}</b>", parse_mode=ParseMode.HTML)

async def cmd_musique(u, c): await prompt_cmd(u, c, "Écris des paroles complètes de chanson (couplets, refrain, pont) sur : {}. Ajoute aussi un prompt de style musical prêt à coller dans Suno ou Udio.")
async def cmd_formation(u, c): await prompt_cmd(u, c, "Crée une formation complète et détaillée sur : {}. Modules, leçons, exercices pratiques, projet final, du niveau débutant à expert.")
async def cmd_premium(u, c): await u.message.reply_text("<b>💎 Choisis ton offre :</b>", parse_mode=ParseMode.HTML, reply_markup=KB([[B(f"{n} - {p} FCFA", callback_data=f"plan:{k}")] for k, (n, _, p) in C.PLANS.items()]))
async def cmd_voix(u, c): await u.message.reply_text("<b>🎙 Choisis la voix du bot :</b>", parse_mode=ParseMode.HTML, reply_markup=KB([[B(f"{k} - {v}", callback_data=f"v:{k}")] for k, v in C.VOICES.items()]))
async def cmd_vocal(u, c):
    d = user(u.effective_user); nv = 0 if d["voice_mode"] else 1
    db.execute("UPDATE users SET voice_mode=? WHERE id=?", (nv, d["id"])); db.commit()
    await u.message.reply_text(f"<b>🔊 Mode vocal : {'ACTIVÉ' if nv else 'DÉSACTIVÉ'}</b>", parse_mode=ParseMode.HTML)
async def cmd_compte(u, c):
    d = user(u.effective_user); s, lim = limits(d)
    await u.message.reply_text(f"<b>👤 {s}\n📊 {d['used']}/{'∞' if lim == float('inf') else lim} aujourd'hui</b>", parse_mode=ParseMode.HTML)

# ---------- admin ----------
async def cmd_give(u, c):  # /give ID JOURS
    if u.effective_user.id != C.ADMIN_ID: return
    try:
        uid, days = int(c.args[0]), int(c.args[1]); activate(uid, days)
        await u.message.reply_text(f"<b>✅ {days} jours offerts à {uid}</b>", parse_mode=ParseMode.HTML)
        await c.bot.send_message(uid, f"<b>🎉 Premium {days} jours activé !</b>", parse_mode=ParseMode.HTML)
    except Exception: await u.message.reply_text("<b>Usage : /give ID JOURS</b>", parse_mode=ParseMode.HTML)
async def cmd_stats(u, c):
    if u.effective_user.id != C.ADMIN_ID: return
    n = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    p = db.execute("SELECT COUNT(*) FROM users WHERE premium_until>?", (time.time(),)).fetchone()[0]
    await u.message.reply_text(f"<b>📊 Utilisateurs : {n}\n💎 Premium : {p}</b>", parse_mode=ParseMode.HTML)
async def cmd_broadcast(u, c):
    if u.effective_user.id != C.ADMIN_ID: return
    t = " ".join(c.args); ok = 0
    for (i,) in db.execute("SELECT id FROM users").fetchall():
        try: await c.bot.send_message(i, f"<b>{html.escape(t)}</b>", parse_mode=ParseMode.HTML); ok += 1
        except Exception: pass
    await u.message.reply_text(f"<b>📣 Envoyé à {ok}</b>", parse_mode=ParseMode.HTML)

def health():
    """Mini serveur pour Render (Web Service) : répond OK sur le port."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    class H(BaseHTTPRequestHandler):
        def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b"GENIUS KING OK")
        def log_message(self, *a): pass
    HTTPServer(("0.0.0.0", int(os.environ["PORT"])), H).serve_forever()

def main():
    if os.environ.get("PORT"): threading.Thread(target=health, daemon=True).start()
    app = Application.builder().token(C.BOT_TOKEN).build()
    for n, f in [("start", start), ("image", cmd_image), ("video", cmd_video), ("musique", cmd_musique),
                 ("formation", cmd_formation), ("premium", cmd_premium), ("voix", cmd_voix), ("vocal", cmd_vocal),
                 ("compte", cmd_compte), ("give", cmd_give), ("stats", cmd_stats), ("broadcast", cmd_broadcast)]:
        app.add_handler(CommandHandler(n, f))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.VOICE, voice))
    app.add_handler(MessageHandler(filters.PHOTO, photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text))
    print("👑 GENIUS KING en ligne")
    app.run_polling()

if __name__ == "__main__": main()
