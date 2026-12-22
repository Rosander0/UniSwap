<p align="center">
  <img src="docs/assets/banner.svg" alt="UniSwap — Verified Campus Marketplace" width="100%" />
</p>

<p align="center">
  <a href="https://uniswap-iog8.onrender.com/">
    <img src="https://img.shields.io/badge/Live_App-Render-0F766E?style=for-the-badge&logo=render&logoColor=white" alt="Live App on Render" />
  </a>
  <a href="https://github.com/Rosander0/UniSwap/actions/workflows/tests.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/Rosander0/UniSwap/tests.yml?style=for-the-badge&label=CI%20Tests&color=0F766E" alt="CI Tests" />
  </a>
  <a href="https://rosander0.github.io/UniSwap/">
    <img src="https://img.shields.io/badge/Docs_Showcase-GitHub_Pages-13262B?style=for-the-badge&logo=github&logoColor=white" alt="GitHub Pages Showcase" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/License-MIT-5B7077?style=for-the-badge" alt="MIT License" />
  </a>
</p>

<p align="center">
  <strong>Try it live — no login needed to test the deal flow:</strong><br/>
  Open <a href="https://uniswap-iog8.onrender.com/"><strong>uniswap-iog8.onrender.com</strong></a> and click through the interactive Buyer/Seller workbench right on the home screen.<br/>
  <sub><em>Hosted on Render's free tier — first request after 15 min idle takes ~30s to wake up.</em></sub>
</p>

---

## Why UniSwap?

General classifieds and group chats break down on college campuses: anonymous accounts ghost meetups, listings vanish without accountability, and anyone can claim an item is sold before money changes hands.

**UniSwap** solves campus trading with **server-enforced trust** wrapped in a fast, zero-build-step **Lab Notebook** interface:

- **Campus-scoped marketplace** — listings stay organized by college, category, condition, and price.
- **Anti-fraud profile gate** — Google sign-ups can browse immediately, but the server blocks requesting, agreeing to, or completing deals until real name, college, department, and class year are saved.
- **Mutual handoff confirmation** — sellers reserve items via `Requested -> Agreed`, and **both** buyer and seller must confirm the in-person handoff before the deal becomes `Completed` and the listing marks `Sold`.
- **Zero-IDOR privacy** — every chat, deal, and review endpoint filters strictly by active participant before `get_object_or_404`, returning `404` to outsiders.
- **Tamper-proof reputation** — one review per completed transaction, aggregated live with Django's `Avg`.

---

## Visual Tour

<table>
  <tr>
    <td width="50%">
      <strong>Interactive Home Workbench</strong><br/>
      <sub>Live Buyer/Seller deal sandbox on <code>/</code> — try the state machine before signing up.</sub>
      <br/><br/>
      <img src="docs/assets/ui_home.png" alt="UniSwap Home Screen with Interactive Workbench" />
    </td>
    <td width="50%">
      <strong>Browse Index &amp; Live Preview Drawer</strong><br/>
      <sub>Table-style catalog with <code>/</code> keyboard search, category chips, and instant right-hand inspection.</sub>
      <br/><br/>
      <img src="docs/assets/ui_browse.png" alt="Browse Campus Listings with Preview Drawer" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Two-Pane Private Messages</strong><br/>
      <sub>Participant-only conversations scoped to each listing for safe campus meetup planning.</sub>
      <br/><br/>
      <img src="docs/assets/ui_messages.png" alt="Two-Pane Campus Messages" />
    </td>
    <td width="50%">
      <strong>Mutual-Confirmation Deal Tracker</strong><br/>
      <sub>Horizontal 3-step tracker with the signature coral <code>Agreed</code> / <code>Sold</code> stamp.</sub>
      <br/><br/>
      <img src="docs/assets/ui_deals.png" alt="My Deals 3-Step Tracker" />
    </td>
  </tr>
</table>

<details>
<summary><strong>More screens:</strong> Google OAuth Login &amp; Campus Profile Gate</summary>
<br/>
<table>
  <tr>
    <td width="50%">
      <strong>Google OAuth 2.0 + Username Login</strong><br/>
      <img src="docs/assets/ui_login.png" alt="Campus Login with Continue with Google" />
    </td>
    <td width="50%">
      <strong>Profile Completion Gate</strong><br/>
      <img src="docs/assets/ui_profile_gate.png" alt="Complete Campus Profile" />
    </td>
  </tr>
</table>
</details>

---

## Trust & Transaction State Machine

Every transition below is enforced in Django views (not just hidden in templates):

```mermaid
flowchart LR
    A["Sign in<br/>Google OAuth / Email"] --> B{"Profile complete?<br/>Name, college, dept, year"}
    B -- "No" --> C["Browse only<br/>Deals blocked -> /complete-profile/"]
    C --> B
    B -- "Yes" --> D["Buyer clicks<br/>Request deal"]
    D --> E["Requested"]
    E -- "Seller only:<br/>Agree to deal" --> F["Agreed<br/>Listing -> Reserved"]
    F -- "Buyer confirms<br/>+ Seller confirms" --> G["Completed<br/>Listing -> Sold"]
    G --> H["Verified Review<br/>1 per deal -> Live Avg"]
```

---

## Engineering Choices (Zero-Bloat Stack)

| Layer | Implementation | Why |
|---|---|---|
| **Web Framework** | Django 5.1.4 + Server-Rendered Templates | Zero JS bundler, fast HTML responses, native CSRF & ORM safety |
| **Google OAuth 2.0** | Stdlib `urllib.request` + `secrets.compare_digest` ([`accounts/views.py`](accounts/views.py)) | Zero third-party auth SDKs or extra migrations; validates CSRF `state`, `next` host, and Google `email_verified` |
| **Database** | Supabase PostgreSQL 17 (IPv4 Session Pooler) / SQLite locally | Non-expiring Postgres with `conn_health_checks=True`; all 18 `public` tables locked with **Row Level Security (RLS)** so Supabase's public Data API has zero access |
| **Photo Uploads** | Custom stdlib [`SupabaseStorage`](uniswap/storage.py) backend | ~80 lines using Python stdlib instead of 80 MB `boto3`; uploads to public `listing-images` bucket (5 MB & image MIME limits) with automatic local disk fallback |
| **Static Assets** | WhiteNoise `CompressedStaticFilesStorage` | Serves compressed CSS directly from Gunicorn on Render's free tier |
| **UI System** | Lab Notebook (`IBM Plex Sans` + `IBM Plex Mono`, vanilla CSS) | High-contrast daylight palette (`#EEF4F2`, `#0F766E`, `#FF6B4A`), graph-paper empty-photo placeholders, inline Lucide SVGs |

---

## Project Layout

```text
UniSwap/
├── accounts/          # Custom User, Campus resolution, Google OAuth 2.0, Profile Gate
├── listings/          # Campus-scoped listings, filters, soft-delete, seed_data command
├── messaging/         # Zero-IDOR two-pane buyer/seller conversations
├── transactions/      # Requested -> Agreed -> Mutual Confirmation -> Completed/Sold
├── reviews/           # Post-completion verified reviews + live Avg rating
├── uniswap/
│   ├── settings.py    # Env-driven config (Render, Supabase Postgres & Storage, OAuth)
│   ├── storage.py     # Zero-dependency Supabase Storage backend
│   └── urls.py        # Home workbench (/), /how-it-works/, /privacy/, app routes
├── templates/         # Lab Notebook Django templates
├── static/css/        # Single token-driven stylesheet (style.css)
├── tests/             # Cross-app security, IDOR, ownership, state-machine, review tests
├── render.yaml        # Render Blueprint (Python 3.12 + Gunicorn + WhiteNoise)
└── .github/workflows/ # CI running all 44 tests on every push & PR
```

---

## Local Development

```bash
git clone https://github.com/Rosander0/UniSwap.git
cd UniSwap

python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Open **`http://127.0.0.1:8000/`**. Demo accounts created by `seed_data`:
- **Seller:** `alice_senior` / `StudentPass123!` (`alice@state.edu`)
- **Buyer:** `bob_sophomore` / `StudentPass123!` (`bob@state.edu`)

<details>
<summary><strong>Environment Variables Reference</strong> (Local &amp; Production)</summary>

| Variable | Required in Prod | Purpose |
|---|---|---|
| `DJANGO_SECRET_KEY` | Yes | Cryptographic signing key |
| `DJANGO_DEBUG` | Yes (`False`) | Disables debug mode and enables secure proxy cookies |
| `SUPABASE_DATABASE_URL` | Yes (or `DATABASE_URL`) | PostgreSQL connection URI (IPv4 Session Pooler on Supabase) |
| `GOOGLE_OAUTH_CLIENT_ID` | Optional | Enables **Continue with Google** (`/accounts/google/callback/`) |
| `GOOGLE_OAUTH_CLIENT_SECRET` | Optional | Google OAuth 2.0 Web Client secret |
| `SUPABASE_URL` | Optional | `https://<ref>.supabase.co` for persistent photo storage |
| `SUPABASE_SECRET_KEY` | Optional | Supabase Secret API key (`sb_secret_...` or `service_role`) |
| `SUPABASE_STORAGE_BUCKET` | Optional | Public bucket name (defaults to `listing-images`) |
| `ALLOW_ANY_EMAIL_DOMAIN` | Optional (`True`) | Set `False` to restrict sign-ups to pre-registered `Campus` domains |

</details>

---

## Automated Test Suite

```bash
python manage.py test
```

All **44 tests** run automatically on every push via [GitHub Actions](.github/workflows/tests.yml), covering:
- **Verification & Profile Gates** — unverified users blocked from protected routes; incomplete profiles blocked from `request_deal`, `agree`, and `complete`.
- **Google OAuth 2.0** — state CSRF validation, new user creation + profile redirect, existing user linking, and domain restriction enforcement.
- **Zero-IDOR & Ownership** — outsiders get `404` on chats/deals/reviews; non-owners get `403` on listing edit/delete; deletion soft-marks `Removed`.
- **Mutual Handoff State Machine** — seller-only `Agreed` transition; neither party can unilaterally complete; both confirming marks `Completed` & `Sold`.
- **Verified Reviews & Storage** — blocks pre-completion and duplicate reviews; verifies `Avg` aggregation and `SupabaseStorage` REST upload/delete.

---

## Documentation & License

- **Live Production App:** https://uniswap-iog8.onrender.com/
- **Technical Showcase (GitHub Pages):** https://rosander0.github.io/UniSwap/
- **License:** [MIT](LICENSE)
