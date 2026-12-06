# HAPPY-BIRTHDAY-
# 💖 Birthday Surprise (Streamlit + Gemini Flash)

A romantic pink-and-white surprise that opens one step at a time on a phone.

1. **Opening:** "Happy Birthday, Jaan 💖" with an *Open your surprise* button
2. **A short, sweet wish**
3. **A caring message** (happiness, kindness, all the care she deserves)
4. **Loving words** plus the qualities you love about her
5. **A final heartfelt message** with a cake animation and a *Read again* button

## How it works

The app has two sides.

- **The link you send her** shows only the surprise. There is no form, and it never calls Gemini, so your API key and quota are safe.
- **Your private Creator Studio** lives at `your-app-url/?creator=1`, behind a password. You enter her nickname, the qualities you love, and a tone, and Gemini Flash writes the messages. You edit them, preview the surprise, and copy a small block into your Streamlit secrets so the published link shows your messages.

Gemini is told to use **only** the details you type. It must not invent memories, events, or facts. Read every message before you save it.

## Files

```
app.py            the app
requirements.txt  dependencies
README.md         this guide
```

## 1. Get a Gemini API key

1. Open [Google AI Studio](https://aistudio.google.com/apikey) and sign in.
2. Click **Create API key** and copy it. Treat it like a password.

## 2. Run it locally

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create the secrets file `.streamlit/secrets.toml` (make the `.streamlit` folder yourself):

```toml
GEMINI_API_KEY = "paste-your-key-here"
CREATOR_PASSWORD = "choose-a-strong-password"
# Optional: pin a specific model instead of the default "gemini-flash-latest"
# GEMINI_MODEL = "gemini-2.5-flash"
```

Run:

```bash
streamlit run app.py
```

- Preview what she will see: `http://localhost:8501`
- Open your studio: `http://localhost:8501/?creator=1`

## 3. Write the messages

1. Open the studio and enter your password.
2. Fill in her nickname, the qualities you love (one per line), the tone, and the language.
3. Click **Write my messages with Gemini**, then edit the text until it sounds like you.
4. Click **Preview the surprise** to click through every step as she will.
5. Go back to editing and copy the `[surprise]` block from section 3.
6. Paste it at the **bottom** of your secrets, below `GEMINI_API_KEY` and `CREATOR_PASSWORD`:

```toml
GEMINI_API_KEY = "..."
CREATOR_PASSWORD = "..."

[surprise]
nickname = "Jaan"
wish = "..."
care = "..."
loving = "..."
final = "..."
qualities = ["...", "..."]
signoff = ""
```

Locally, save the file and refresh. On Streamlit Cloud, paste it into the app's **Secrets** box (step 5).

You can also skip the studio and edit the `DEFAULTS` block at the top of `app.py` by hand. Anything in `[surprise]` overrides those defaults.

## 4. Push to GitHub (without leaking your key)

**Do this first** so the secrets file is never committed:

```bash
echo ".streamlit/secrets.toml" >> .gitignore
echo ".venv/" >> .gitignore
```

Then:

```bash
git init
git add app.py README.md requirements.txt .gitignore
git commit -m "Birthday surprise"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/birthday-surprise.git
git push -u origin main
```

Create the empty repository on GitHub first. A **private** repository is fine for Streamlit Community Cloud. Your messages live in Streamlit secrets, not in GitHub.

## 5. Deploy on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub.
2. Click **Create app**, then **Deploy a public app from GitHub** (authorize access to private repos if asked).
3. Choose your repository, the `main` branch, and `app.py` as the main file.
4. Open **Advanced settings** and paste your secrets into **Secrets**:

   ```toml
   GEMINI_API_KEY = "paste-your-key-here"
   CREATOR_PASSWORD = "choose-a-strong-password"
   ```

   Add the `[surprise]` block below these two lines once you have it.
5. Click **Deploy**. When it finishes, you get a link like `https://your-app.streamlit.app`.

**To change messages later:** open `https://your-app.streamlit.app/?creator=1`, edit, copy the new `[surprise]` block, then replace the old one in the app's **Settings → Secrets**. Save, and the app restarts in a few seconds.

**Send her only** `https://your-app.streamlit.app`. Never send the `?creator=1` link.

## Tips and troubleshooting

- **Test on your phone first.** Open the link, tap through all five steps, and check the cake.
- **Always preview before sending.** Gemini writes warm text but can still miss, so read each message.
- **"Gemini couldn't write the messages."** Check that `GEMINI_API_KEY` is correct, that you haven't hit the free quota, and try again. If the model name is retired, set `GEMINI_MODEL` in secrets to a current Flash model.
- **Studio says it is switched off.** `CREATOR_PASSWORD` is missing from the secrets.
- **Fonts look plain.** The script font loads from Google Fonts and needs an internet connection. The app falls back to a cursive system font.
- **Dark mode on your phone.** The surprise screens use fixed colors, so she sees the same pink-and-white design. The studio is easiest to use in light mode.
- **Secrets safety.** If your key is ever exposed, delete it in Google AI Studio and create a new one.
