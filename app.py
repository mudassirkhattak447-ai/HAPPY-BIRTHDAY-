"""
💖 Birthday Surprise — a tiny Streamlit app.

Two sides, one app:

* PUBLIC SIDE (the link you send her): a pink-and-white surprise that opens
  one step at a time. It never calls Gemini and never shows a form.
* CREATOR STUDIO (only you): open  <your-app-url>/?creator=1  , enter your
  password, add your details, let Gemini Flash write the messages, edit them,
  preview, and copy the result into your Streamlit secrets.

Secrets used (see README.md):
    GEMINI_API_KEY    your Google AI Studio key (never put it in this file)
    CREATOR_PASSWORD  protects the studio
    GEMINI_MODEL      optional, defaults to "gemini-flash-latest"
    [surprise]        optional table holding the finished messages
"""

from __future__ import annotations

import hmac
import html
import json
import os
import random
import re

import streamlit as st

st.set_page_config(
    page_title="A little surprise 💖",
    page_icon="💖",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ──────────────────────────────────────────────────────────────────────────
# Content: edit these defaults by hand, or use the Creator Studio + secrets.
# Anything saved in the [surprise] secrets table overrides these values.
# ──────────────────────────────────────────────────────────────────────────
DEFAULTS = {
    "nickname": "Jaan",
    "wish": (
        "Happy birthday, my love. I hope today wraps you in joy, laughter, "
        "and every little thing that makes your heart smile."
    ),
    "care": (
        "I wish you a year full of happiness that stays, kindness that always "
        "finds its way back to you, and all the care you truly deserve.\n\n"
        "May you feel safe, understood, and gently loved, today and every day."
    ),
    "loving": (
        "Today is all about celebrating you. You deserve to hear how special "
        "you are, and how grateful I am to love you."
    ),
    "final": (
        "Happy birthday, my love. I hope this day feels as warm and beautiful "
        "as you are to me.\n\n"
        "Make a wish, close your eyes, and let today be completely yours. 💖"
    ),
    # Qualities you love about her, one per line in the studio, or a list here.
    # They appear as little pink cards on step 4. Example: ["Your kindness"]
    "qualities": [],
    # Shown in handwriting under the final message, e.g. "Forever yours, Ali"
    "signoff": "",
}

TONES = [
    "Sweet and romantic",
    "Soft and caring",
    "Playful and cute",
    "Poetic and heartfelt",
    "Short and simple",
]
DEFAULT_MODEL = "gemini-flash-latest"
TOTAL_STEPS = 5
CONTENT_FIELDS = ("wish", "care", "loving", "final")
FORM_FIELDS = (
    "nickname", "name", "qualities", "tone", "language", "notes", "signoff",
    *CONTENT_FIELDS,
)

# ──────────────────────────────────────────────────────────────────────────
# Look & feel (about 70% pink background, 30% white cards)
# ──────────────────────────────────────────────────────────────────────────
BASE_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Great+Vibes&family=Quicksand:wght@400;500;600;700&display=swap');
:root{--ink:#4a1530;--muted:#8a4a67;--rose:#c22a6b;--blush:#ffe3ee;}
.stApp{
  background:
    radial-gradient(circle at 12% 8%,rgba(255,255,255,.55) 0,rgba(255,255,255,0) 36%),
    radial-gradient(circle at 92% 88%,rgba(255,255,255,.42) 0,rgba(255,255,255,0) 40%),
    linear-gradient(165deg,#ffb7d0 0%,#ff93bb 50%,#ffaccb 100%);
  background-attachment:fixed;
  color:var(--ink);
}
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],
[data-testid="stStatusWidget"],#MainMenu,footer{display:none !important;}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:transparent !important;}
.block-container{max-width:520px !important;padding:2.2rem 1rem 3rem !important;}

[data-testid="stElementContainer"]:has(.app-fx),.element-container:has(.app-fx){
  position:absolute !important;height:0 !important;margin:0 !important;}
.app-fx{position:fixed;inset:0;pointer-events:none;overflow:hidden;z-index:0;}
.fx{position:absolute;bottom:-40px;animation:floatUp linear infinite;text-shadow:0 0 8px rgba(255,255,255,.6);}
.tw{position:absolute;color:#fff;animation:twinkle ease-in-out infinite;text-shadow:0 0 10px rgba(255,255,255,.9);}
@keyframes floatUp{
  0%{transform:translate(0,0) rotate(0deg);opacity:0}
  10%{opacity:.8}
  50%{transform:translate(14px,-55vh) rotate(12deg)}
  90%{opacity:.55}
  100%{transform:translate(-12px,-118vh) rotate(-8deg);opacity:0}}
@keyframes twinkle{0%,100%{opacity:.15;transform:scale(.7)}50%{opacity:.95;transform:scale(1.15)}}

.dots{display:flex;justify-content:center;gap:8px;margin:.2rem 0 .9rem;position:relative;z-index:2;}
.dot{width:8px;height:8px;border-radius:99px;background:rgba(255,255,255,.55);}
.dot.on{width:28px;background:#fff;box-shadow:0 0 10px rgba(255,255,255,.9);}

.card,.card *{font-family:'Quicksand',system-ui,-apple-system,'Segoe UI',sans-serif;box-sizing:border-box;}
.card{
  position:relative;z-index:2;text-align:center;color:var(--ink);background:#fff;
  border-radius:32px;padding:2.1rem 1.6rem 2.2rem;margin:.2rem 0 1.4rem;
  box-shadow:0 20px 44px rgba(176,32,98,.24),0 0 0 6px rgba(255,255,255,.35);
  animation:cardIn .95s cubic-bezier(.2,.8,.2,1) both;}
.card.hero{margin-top:6vh;padding-top:2.6rem;padding-bottom:2.8rem;}
@keyframes cardIn{from{opacity:0;transform:translateY(24px) scale(.96)}to{opacity:1;transform:none}}
@keyframes fadeUp{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}
.card .badge{display:inline-block;background:var(--blush);color:#a3245f;border-radius:999px;
  padding:.38rem 1rem;font-weight:700;font-size:.85rem;letter-spacing:.02em;margin-bottom:1.1rem;}
.card .title{font-family:'Great Vibes','Brush Script MT','Segoe Script',cursive;
  font-size:clamp(2.6rem,13vw,3.7rem);line-height:1.15;color:var(--rose);margin:.2rem 0 .6rem;}
.card .kicker{font-weight:600;color:var(--muted);font-size:1rem;margin-bottom:.4rem;}
.card .soft{color:var(--muted);font-size:1rem;line-height:1.7;margin-top:.9rem;}
.card .orn{color:#ff7fb0;letter-spacing:.5rem;font-size:.9rem;margin:.5rem 0 .2rem;}
.card .spark{font-size:1.9rem;margin-bottom:.2rem;}
.card .msg{font-size:1.1rem;line-height:1.85;margin:.9rem 0;color:var(--ink);opacity:0;
  animation:fadeUp .95s ease forwards;}
.card .msg.lead{font-size:1.32rem;line-height:1.7;font-weight:600;}
.card .qhead{font-weight:700;color:var(--rose);margin:1.5rem 0 .4rem;font-size:1.05rem;opacity:0;
  animation:fadeUp .9s ease forwards;}
.card .qual{display:flex;align-items:center;gap:.75rem;text-align:left;background:#fff1f6;
  border:1px solid #ffd3e3;border-radius:18px;padding:.75rem 1rem;margin:.55rem 0;font-weight:600;
  font-size:1.03rem;line-height:1.45;color:var(--ink);opacity:0;animation:fadeUp .85s ease forwards;}
.card .qual .h{color:#f2528f;font-size:1.1rem;flex:none;}
.card .sign{font-family:'Great Vibes','Brush Script MT','Segoe Script',cursive;font-size:2.1rem;
  color:var(--rose);margin-top:1.1rem;opacity:0;animation:fadeUp 1s ease forwards;}

.cake{position:relative;display:flex;flex-direction:column;align-items:center;margin:.8rem auto 1.2rem;}
.cake .topper{font-size:2.1rem;line-height:1;animation:beat 1.4s ease-in-out infinite;margin-bottom:24px;}
.cake .candles{display:flex;gap:26px;}
.cake .candle{position:relative;width:8px;height:30px;border-radius:3px 3px 0 0;
  background:repeating-linear-gradient(135deg,#fff 0 6px,#ff9fc2 6px 12px);box-shadow:0 0 0 1px #ffd3e3;}
.cake .flame{position:absolute;left:50%;top:-17px;width:10px;height:16px;margin-left:-5px;
  background:radial-gradient(circle at 50% 70%,#fff6c9 0,#ffc94d 55%,#ff8a3d 100%);
  border-radius:50% 50% 50% 50%/65% 65% 35% 35%;transform-origin:50% 90%;
  animation:flicker 1.1s ease-in-out infinite;box-shadow:0 0 14px 4px rgba(255,200,90,.5);}
.cake .candle:nth-child(2) .flame{animation-delay:-.4s}
.cake .candle:nth-child(3) .flame{animation-delay:-.8s}
.cake .tier{position:relative;}
.cake .tier.top{width:118px;height:40px;background:#ffc4da;border-radius:14px 14px 4px 4px;}
.cake .tier.bot{width:176px;height:52px;background:#ff9fc4;border-radius:4px 4px 18px 18px;}
.cake .frost{position:absolute;left:0;right:0;top:0;height:25px;border-radius:14px 14px 0 0;
  background:linear-gradient(#fff,#fff) top/100% 11px no-repeat,
             radial-gradient(circle at 50% 0,#fff 8px,transparent 9px) 0 10px/22px 15px repeat-x;}
.cake .plate{width:210px;height:10px;border-radius:50%;background:#fff;border:2px solid #ffd3e3;
  box-shadow:0 8px 14px rgba(176,32,98,.22);margin-top:-2px;}
.cake .sp{position:absolute;color:#ff7fb0;animation:twinkle 2.6s ease-in-out infinite;}
@keyframes flicker{0%,100%{transform:scale(1,1) rotate(-2deg)}50%{transform:scale(.88,1.14) rotate(2deg)}}
@keyframes beat{0%,100%{transform:scale(1)}50%{transform:scale(1.2)}}

[data-testid="stButton"],.stButton{display:flex;justify-content:center;position:relative;z-index:2;}
[data-testid="stButton"] > button,.stButton > button{
  width:100%;max-width:380px;min-height:3.5rem;border-radius:999px !important;
  border:2px solid rgba(255,255,255,.95) !important;
  background:linear-gradient(135deg,#f2528f 0%,#d42a6c 100%) !important;color:#fff !important;
  font-weight:700;box-shadow:0 10px 24px rgba(160,20,80,.35);
  transition:transform .2s ease,box-shadow .2s ease;animation:glow 2.8s ease-in-out infinite;}
[data-testid="stButton"] > button:hover,.stButton > button:hover{transform:translateY(-2px) scale(1.02);}
[data-testid="stButton"] > button:active,.stButton > button:active{transform:scale(.98);}
[data-testid="stButton"] > button:focus-visible,.stButton > button:focus-visible{outline:3px solid #fff;outline-offset:3px;}
[data-testid="stButton"] > button *,.stButton > button *{color:#fff !important;font-size:1.12rem;font-weight:700;margin:0;}
@keyframes glow{0%,100%{box-shadow:0 10px 24px rgba(160,20,80,.35)}
  50%{box-shadow:0 10px 26px rgba(160,20,80,.35),0 0 0 7px rgba(255,255,255,.28)}}

@media (max-width:420px){
  .card{padding:1.8rem 1.15rem 1.9rem;border-radius:28px;}
  .card .msg{font-size:1.06rem}.card .msg.lead{font-size:1.24rem}}
@media (prefers-reduced-motion:reduce){
  .card,.msg,.qual,.qhead,.sign,.fx,.tw,.flame,.topper,.sp,[data-testid="stButton"] > button,.stButton > button{animation:none !important;}
  .card .msg,.card .qual,.card .qhead,.card .sign{opacity:1 !important;}}
"""

STUDIO_CSS = """
.block-container{max-width:760px !important;background:rgba(255,255,255,.95);border-radius:30px;
  margin-top:1rem;padding:2rem 1.4rem 2.6rem !important;box-shadow:0 20px 44px rgba(176,32,98,.24);}
.block-container [data-testid="stMarkdownContainer"] *,.block-container [data-testid="stWidgetLabel"] *,
.block-container [data-testid="stHeading"] *{color:var(--ink) !important;}
.block-container [data-testid="stCaptionContainer"] *{color:var(--muted) !important;}
.block-container input,.block-container textarea{background:#fff !important;color:#3d1228 !important;}
.block-container [data-baseweb="select"] > div{background:#fff !important;}
.block-container [data-baseweb="select"] *{color:#3d1228 !important;}
.studio-title{font-family:'Great Vibes','Brush Script MT',cursive;font-size:2.8rem;color:var(--rose);line-height:1.1;}
"""


def _minify(css: str) -> str:
    """Single-line CSS so Streamlit's markdown never sees a blank line."""
    return re.sub(r"\s+", " ", css).strip()


def _build_fx() -> str:
    """Soft floating hearts and twinkling sparkles (fixed, so the DOM never changes)."""
    rnd = random.Random(14)
    symbols = ["♥", "♡", "♥", "✦", "✧", "♥"]
    colors = ["#ffffff", "#ffe3ee", "#ff6fa5", "#ffffff"]
    parts = ['<div class="app-fx">']
    for _ in range(16):
        parts.append(
            '<span class="fx" style="left:{l}%;font-size:{s}px;color:{c};'
            'animation-duration:{d}s;animation-delay:-{dl}s">{y}</span>'.format(
                l=rnd.randint(2, 96), s=rnd.randint(13, 28), c=rnd.choice(colors),
                d=rnd.randint(12, 24), dl=rnd.randint(0, 22), y=rnd.choice(symbols),
            )
        )
    for _ in range(9):
        parts.append(
            '<span class="tw" style="left:{l}%;top:{t}%;font-size:{s}px;'
            'animation-duration:{d}s;animation-delay:-{dl}s">✦</span>'.format(
                l=rnd.randint(3, 95), t=rnd.randint(3, 92), s=rnd.randint(10, 20),
                d=rnd.randint(3, 6), dl=rnd.randint(0, 5),
            )
        )
    parts.append("</div>")
    return "".join(parts)


FX_HTML = _build_fx()


def inject_css(studio_panel: bool) -> None:
    css = BASE_CSS + (STUDIO_CSS if studio_panel else "")
    st.markdown(f"<style>{_minify(css)}</style>{FX_HTML}", unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────
# Small helpers
# ──────────────────────────────────────────────────────────────────────────
def get_secret(key: str, default=None):
    """Read from Streamlit secrets, falling back to environment variables."""
    try:
        return st.secrets[key]
    except Exception:
        return os.environ.get(key, default)


def parse_qualities(value) -> list[str]:
    """Accept a list or a multi-line string; strip bullets; drop empties."""
    if value is None:
        return []
    items = value if isinstance(value, (list, tuple)) else str(value).splitlines()
    cleaned = []
    for item in items:
        text = re.sub(r"^[\s\-–•*·♥♡💗💖]+", "", str(item)).strip()
        if text:
            cleaned.append(text)
    return cleaned[:12]


def esc(text: str) -> str:
    """Escape for raw HTML inside st.markdown ($ would trigger LaTeX)."""
    return html.escape(str(text), quote=True).replace("$", "&#36;")


def message_html(text: str, start: float = 0.35, gap: float = 0.5, lead: bool = False):
    """Turn a message into fading paragraphs. Returns (html, next_delay)."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", str(text).strip()) if p.strip()]
    out = []
    for i, para in enumerate(paragraphs):
        body = esc(para).replace("\n", "<br>")
        cls = "msg lead" if lead else "msg"
        out.append(
            f'<div class="{cls}" style="animation-delay:{start + i * gap:.2f}s">{body}</div>'
        )
    return "".join(out), start + len(paragraphs) * gap


def load_saved() -> dict:
    """Defaults, overridden by the [surprise] secrets table if present."""
    data = dict(DEFAULTS)
    try:
        saved = st.secrets["surprise"]
    except Exception:
        saved = None
    if saved:
        for key in DEFAULTS:
            try:
                if key in saved and saved[key] not in (None, "", []):
                    data[key] = saved[key]
            except Exception:
                pass
    return data


def to_content(d: dict) -> dict:
    """Normalise a draft/saved dict into what the surprise screens need."""
    return {
        "nickname": str(d.get("nickname") or "").strip() or DEFAULTS["nickname"],
        "signoff": str(d.get("signoff") or "").strip(),
        "qualities": parse_qualities(d.get("qualities")),
        **{k: str(d.get(k) or "").strip() or DEFAULTS[k] for k in CONTENT_FIELDS},
    }


# ──────────────────────────────────────────────────────────────────────────
# Gemini Flash (used only inside the Creator Studio)
# ──────────────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You help a boyfriend write a birthday surprise for his girlfriend.
You write in his voice (first person, "I") speaking directly to her ("you").

Hard rules:
- Use ONLY the details the sender provides. Never invent memories, shared experiences, events, trips, places, inside jokes, gifts, promises, appearance, age, family, friends, pets, job, hobbies, or any other fact about her or about the relationship.
- Never write "remember when", never describe things that "happened", and never say how long you have been together.
- Qualities: mention only the qualities supplied, and do not add new ones. If none are supplied, keep the praise warm and general without naming specific traits.
- Sound natural, sincere and gentle, like a real person speaking, not like a greeting-card template. No exaggeration such as "the most perfect woman alive".
- Plain text only: no markdown, no lists, no hashtags. At most one emoji per message (💖, 🌸 or ✨); the "wish" may have none.
- Do not write a sign-off or signature. The app adds it.
- Follow the requested tone and language."""


def build_prompt(d: dict) -> str:
    qualities = parse_qualities(d.get("qualities"))
    q_text = "\n".join(f"- {q}" for q in qualities) if qualities else "(none provided)"
    return f"""Details from the sender (use only these):
- Nickname to call her: {d.get("nickname") or DEFAULTS["nickname"]}
- Her name (optional, use sparingly): {d.get("name") or "(not provided)"}
- Qualities he loves about her (use only these):
{q_text}
- Tone: {d.get("tone") or TONES[0]}
- Language: {d.get("language") or "English"}
- Extra notes from the sender: {d.get("notes") or "(none)"}

Return ONLY a JSON object with exactly these four string keys:
"wish": a sweet birthday wish, 1-2 short sentences (about 25-35 words).
"care": two short paragraphs separated by a blank line (\\n\\n), wishing her happiness, kindness, and all the care she deserves (about 55-90 words).
"loving": 2-4 sentences celebrating her and what she means to him, in a warm general way, weaving in the supplied qualities if there are any (about 45-70 words).
"final": two short paragraphs separated by a blank line (\\n\\n), a heartfelt closing birthday message that ends warmly (about 70-110 words)."""


def parse_json(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?|```$", "", (text or "").strip(), flags=re.M).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.S)
        if not match:
            raise ValueError("Gemini did not return JSON.")
        return json.loads(match.group(0))


def generate_messages(api_key: str, model: str, details: dict) -> dict:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=build_prompt(details),
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.9,
            response_mime_type="application/json",
        ),
    )
    if not getattr(response, "text", None):
        raise ValueError("Gemini returned an empty answer (it may have been blocked). Try again.")
    data = parse_json(response.text)
    result = {k: str(data.get(k, "")).strip() for k in CONTENT_FIELDS}
    missing = [k for k, v in result.items() if not v]
    if missing:
        raise ValueError(f"Gemini's answer was missing: {', '.join(missing)}. Try again.")
    return result


# ──────────────────────────────────────────────────────────────────────────
# The surprise (what she sees)
# ──────────────────────────────────────────────────────────────────────────
def go_next() -> None:
    st.session_state.step = min(st.session_state.get("step", 0) + 1, TOTAL_STEPS - 1)


def restart() -> None:
    st.session_state.step = 0


CAKE_HTML = (
    '<div class="cake">'
    '<span class="sp" style="left:-6px;top:30px;font-size:18px">✦</span>'
    '<span class="sp" style="right:-4px;top:44px;font-size:14px;animation-delay:-1s">✧</span>'
    '<span class="sp" style="left:14px;top:120px;font-size:12px;animation-delay:-.5s">♥</span>'
    '<span class="sp" style="right:10px;top:116px;font-size:16px;animation-delay:-1.6s">♥</span>'
    '<div class="topper">💖</div>'
    '<div class="candles">'
    + '<div class="candle"><i class="flame"></i></div>' * 3
    + "</div>"
    '<div class="tier top"><div class="frost"></div></div>'
    '<div class="tier bot"><div class="frost"></div></div>'
    '<div class="plate"></div>'
    "</div>"
)


def render_surprise(content: dict) -> None:
    step = st.session_state.setdefault("step", 0)
    nick = esc(content["nickname"])
    dots = '<div class="dots">' + "".join(
        f'<span class="dot{" on" if i == step else ""}"></span>' for i in range(TOTAL_STEPS)
    ) + "</div>"

    if step == 0:
        card = (
            '<div class="card hero">'
            '<div class="spark">✨</div>'
            '<div class="kicker">A little surprise, made just for you</div>'
            f'<div class="title" role="heading" aria-level="1">Happy Birthday, {nick} 💖</div>'
            '<div class="orn">♥ ✦ ♥</div>'
            '<div class="soft">Tap the button whenever you are ready.</div>'
            "</div>"
        )
    elif step == 1:
        body, _ = message_html(content["wish"], lead=True)
        card = f'<div class="card"><div class="badge">💌 A little wish</div>{body}</div>'
    elif step == 2:
        body, _ = message_html(content["care"])
        card = f'<div class="card"><div class="badge">🌷 With all my care</div>{body}</div>'
    elif step == 3:
        body, nxt = message_html(content["loving"])
        extras = ""
        if content["qualities"]:
            extras += f'<div class="qhead" style="animation-delay:{nxt:.2f}s">Things I love about you</div>'
            for i, quality in enumerate(content["qualities"]):
                extras += (
                    f'<div class="qual" style="animation-delay:{nxt + 0.4 + i * 0.35:.2f}s">'
                    f'<span class="h">♥</span><span>{esc(quality)}</span></div>'
                )
        card = f'<div class="card"><div class="badge">💗 Words from my heart</div>{body}{extras}</div>'
    else:
        body, nxt = message_html(content["final"], start=0.5)
        sign = ""
        if content["signoff"]:
            sign = f'<div class="sign" style="animation-delay:{nxt + 0.2:.2f}s">{esc(content["signoff"])}</div>'
        card = (
            f'<div class="card"><div class="badge">🎂 Happy birthday</div>{CAKE_HTML}{body}{sign}</div>'
        )

    st.markdown(dots + card, unsafe_allow_html=True)

    if step == 0:
        st.button("Open your surprise 💌", key="btn_open", on_click=go_next)
    elif step < TOTAL_STEPS - 1:
        st.button("Next 💗", key=f"btn_next_{step}", on_click=go_next)
    else:
        st.button("Read again 🔁", key="btn_again", on_click=restart)


# ──────────────────────────────────────────────────────────────────────────
# Creator Studio (only you)
# ──────────────────────────────────────────────────────────────────────────
def init_state() -> None:
    if "draft" in st.session_state:
        return
    saved = load_saved()
    st.session_state.draft = {
        "nickname": str(saved["nickname"]),
        "name": "",
        "qualities": "\n".join(parse_qualities(saved["qualities"])),
        "tone": TONES[0],
        "language": "English",
        "notes": "",
        "signoff": str(saved["signoff"]),
        **{k: str(saved[k]) for k in CONTENT_FIELDS},
    }
    st.session_state.ver = 0
    st.session_state.view = "write"
    st.session_state.step = 0


def wkey(field: str) -> str:
    return f"{field}_{st.session_state.ver}"


def current() -> dict:
    """Latest values from the studio widgets (falls back to the stored draft)."""
    draft = st.session_state.draft
    return {f: st.session_state.get(wkey(f), draft.get(f, "")) for f in FORM_FIELDS}


def start_preview() -> None:
    st.session_state.draft = current()
    st.session_state.ver += 1
    st.session_state.view = "preview"
    st.session_state.step = 0


def back_to_editing() -> None:
    st.session_state.view = "write"


def toml_snippet(d: dict) -> str:
    """A [surprise] block for Streamlit secrets (JSON strings are valid TOML strings)."""
    content = to_content(d)
    lines = ["[surprise]"]
    for key in ("nickname", "signoff", *CONTENT_FIELDS):
        lines.append(f"{key} = {json.dumps(content[key], ensure_ascii=False)}")
    lines.append(f"qualities = {json.dumps(content['qualities'], ensure_ascii=False)}")
    return "\n".join(lines)


def studio_unlocked() -> bool:
    password = get_secret("CREATOR_PASSWORD")
    if not password:
        st.markdown('<div class="studio-title">Surprise studio</div>', unsafe_allow_html=True)
        st.info(
            "The studio is switched off because no `CREATOR_PASSWORD` is set. "
            "Add it to your Streamlit secrets (see the README), then reload this page."
        )
        return False
    if st.session_state.get("creator_ok"):
        return True
    st.markdown('<div class="studio-title">Surprise studio</div>', unsafe_allow_html=True)
    entered = st.text_input("Password", type="password", key="studio_pw")
    if entered:
        if hmac.compare_digest(entered.encode(), str(password).encode()):
            st.session_state.creator_ok = True
            st.rerun()
        else:
            st.error("That password isn't right.")
    return False


def studio_page() -> None:
    init_state()
    st.markdown('<div class="studio-title">Surprise studio</div>', unsafe_allow_html=True)
    st.caption("Only you can see this page. Never send her the link that ends in ?creator=1.")
    draft, ver = st.session_state.draft, st.session_state.ver

    st.subheader("1 · Tell me about her")
    c1, c2 = st.columns(2)
    c1.text_input("Nickname (used in the greeting)", value=draft["nickname"], key=wkey("nickname"))
    c2.text_input("Her name (optional)", value=draft["name"], key=wkey("name"))
    st.text_area(
        "Qualities you love about her (one per line)",
        value=draft["qualities"], key=wkey("qualities"), height=150,
        placeholder="Write each quality on its own line",
        help="These appear as pink cards on step 4. Gemini will only use what you write here.",
    )
    c3, c4 = st.columns(2)
    tone_index = TONES.index(draft["tone"]) if draft["tone"] in TONES else 0
    c3.selectbox("Tone", TONES, index=tone_index, key=wkey("tone"))
    c4.text_input("Language", value=draft["language"], key=wkey("language"),
                  help="For example English, Urdu, or Roman Urdu.")
    st.text_area(
        "Anything else Gemini should know or avoid (optional)",
        value=draft["notes"], key=wkey("notes"), height=90,
        help="Gemini will not invent memories. Only add facts you want it to use.",
    )
    st.text_input("Sign-off under the final message (optional)", value=draft["signoff"],
                  key=wkey("signoff"))

    if st.button("✨ Write my messages with Gemini", key="btn_generate"):
        api_key = get_secret("GEMINI_API_KEY")
        if not api_key:
            st.error("Add `GEMINI_API_KEY` to your secrets first (see the README).")
        else:
            model = get_secret("GEMINI_MODEL", DEFAULT_MODEL)
            snapshot = current()
            messages = None
            with st.spinner("Writing something sweet…"):
                try:
                    messages = generate_messages(api_key, model, snapshot)
                except Exception as exc:  # network, quota, bad key, bad JSON…
                    st.error(f"Gemini couldn't write the messages: {str(exc)[:300]}")
            if messages:
                snapshot.update(messages)
                st.session_state.draft = snapshot
                st.session_state.ver += 1
                st.rerun()

    st.subheader("2 · Read and polish")
    st.caption("Edit anything you like. Blank lines create new paragraphs.")
    labels = {
        "wish": "Step 2 · Short birthday wish",
        "care": "Step 3 · Caring message",
        "loving": "Step 4 · Loving words",
        "final": "Step 5 · Final heartfelt message",
    }
    heights = {"wish": 100, "care": 200, "loving": 150, "final": 220}
    for field in CONTENT_FIELDS:
        st.text_area(labels[field], value=draft[field], key=wkey(field), height=heights[field])

    st.button("👀 Preview the surprise", key="btn_preview", on_click=start_preview)

    st.subheader("3 · Save it to your app")
    st.write(
        "Copy this block into your app's **Secrets** (below `GEMINI_API_KEY` and "
        "`CREATOR_PASSWORD`), save, and the published link shows these messages."
    )
    now = current()
    st.code(toml_snippet(now), language="toml")
    if any(not str(now[f]).strip() for f in CONTENT_FIELDS):
        st.warning("One of the messages is empty, so a gentle default will be shown for it.")


def creator_page() -> None:
    if not studio_unlocked():
        return
    init_state()
    if st.session_state.view == "preview":
        st.button("✏️ Back to editing", key="btn_back", on_click=back_to_editing)
        render_surprise(to_content(st.session_state.draft))
    else:
        studio_page()


# ──────────────────────────────────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────────────────────────────────
def main() -> None:
    creator = str(st.query_params.get("creator", "")).lower() in {"1", "true", "yes", "on"}
    in_preview = creator and st.session_state.get("creator_ok") and st.session_state.get("view") == "preview"
    inject_css(studio_panel=bool(creator and not in_preview))
    if creator:
        creator_page()
    else:
        render_surprise(to_content(load_saved()))


main()
