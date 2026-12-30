<div align="center">
  <img src="docs/assets/banner.svg" alt="UniSwap — Verified Campus Marketplace" width="100%" />

  <p><strong>Campus-only peer-to-peer marketplace for students with server-enforced trust.</strong><br/>Verified campus profiles, mutual buyer/seller handoff confirmation, zero-IDOR private messaging, and tamper-proof reviews — built in Django with zero JS bundler.</p>

  <p>
    <a href="https://uniswap-iog8.onrender.com/"><img src="https://img.shields.io/badge/Live_App-uniswap--iog8.onrender.com-0F766E?style=flat-square&logo=render&logoColor=white" alt="Live App on Render" /></a>
    <a href="https://github.com/Rosander0/UniSwap/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/Rosander0/UniSwap/tests.yml?style=flat-square&label=CI_Tests&color=0F766E" alt="CI Tests" /></a>
    <a href="https://rosander0.github.io/UniSwap/"><img src="https://img.shields.io/badge/Showcase-GitHub_Pages-13262B?style=flat-square&logo=github&logoColor=white" alt="GitHub Pages Showcase" /></a>
    <img src="https://img.shields.io/badge/Django-5.1-092E20?style=flat-square&logo=django&logoColor=white" alt="Django 5.1" />
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-AGPL--3.0-525252?style=flat-square" alt="GNU AGPLv3 License" /></a>
  </p>

  <p>
    <a href="https://uniswap-iog8.onrender.com/">Live App</a> ·
    <a href="#why-uniswap">Why</a> ·
    <a href="#visual-tour">Visual Tour</a> ·
    <a href="#trust--transaction-state-machine">State Machine</a> ·
    <a href="#engineering-choices">Stack</a> ·
    <a href="#quick-start">Quick Start</a> ·
    <a href="#automated-test-suite">Tests</a>
  </p>
</div>

> [!TIP]
> **Try it live with zero sign-up:** Open [uniswap-iog8.onrender.com](https://uniswap-iog8.onrender.com/) and step through the interactive Buyer/Seller deal workbench right on the home screen.

---

## Why UniSwap

General classifieds and campus group chats break down fast: anonymous accounts ghost meetups, listings vanish without accountability, and sellers mark items sold before a handoff happens.

**UniSwap** replaces informal chat trading with **server-enforced trust** wrapped in a fast, zero-build **Lab Notebook** interface:

- **Campus-scoped catalog** — listings stay scoped by college, category, condition, and price.
- **Anti-fraud profile gate** — Google sign-ups can browse immediately, but the server blocks requesting, agreeing to, or completing deals until real name, college, department, and class year are saved.
- **Mutual handoff confirmation** — sellers reserve items via `Requested -> Agreed`, and **both** buyer and seller must confirm the in-person handoff before the deal becomes `Completed` and the listing flips to `Sold`.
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
<summary><strong>More screens:</strong> Google OAuth 2.0 Login &amp; Campus Profile Gate</summary>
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

Every transition below is enforced in Django views — never merely hidden in templates:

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

## Engineering Choices

| Layer | Implementation | Why |
| :--- | :--- | :--- |
| **Web Framework** | Django 5.1.4 + Server-Rendered Templates | Zero JS bundler, fast HTML responses, native CSRF &amp; ORM safety |
| **Google OAuth 2.0** | Stdlib `urllib.request` + `secrets.compare_digest` ([`accounts/views.py`](accounts/views.py)) | Zero third-party auth SDKs or extra migrations; validates CSRF `state`, `next` host, and Google `email_verified` |
| **Database** | Neon Serverless PostgreSQL / SQLite locally | Scales to zero and auto-wakes on demand; pooled connections with `conn_health_checks=True` and `DISABLE_SERVER_SIDE_CURSORS` |
| **Photo Uploads** | Pillow + optional stdlib [`SupabaseStorage`](uniswap/storage.py) | Local disk by default; ~80-line stdlib remote storage backend when `SUPABASE_URL` &amp; `SUPABASE_SECRET_KEY` are set |
| **Static Assets** | WhiteNoise `CompressedStaticFilesStorage` | Serves compressed CSS directly from Gunicorn on Render |
| **UI System** | Lab Notebook (`IBM Plex Sans` + `IBM Plex Mono`, vanilla CSS) | High-contrast daylight palette (`#EEF4F2`, `#0F766E`, `#FF6B4A`), graph-paper placeholders, inline Lucide SVGs |

---

## Quick Start

```bash
git clone https://github.com/Rosander0/UniSwap.git
cd UniSwap

python -m venv .venv
# macOS/Linux:        source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Open **`http://127.0.0.1:8000/`**. Seeded demo accounts:

| Role | Username | Password | Email |
| :--- | :--- | :--- | :--- |
| **Seller** | `alice_senior` | `StudentPass123!` | `alice@state.edu` |
| **Buyer** | `bob_sophomore` | `StudentPass123!` | `bob@state.edu` |

<details>
<summary><strong>Environment Variables Reference</strong> (Local &amp; Production)</summary>

| Variable | Required in Prod | Purpose |
| :--- | :--- | :--- |
| `DJANGO_SECRET_KEY` | Yes | Cryptographic signing key |
| `DJANGO_DEBUG` | Yes (`False`) | Disables debug mode and enables secure proxy cookies |
| `DATABASE_URL` | Yes | PostgreSQL connection URI (e.g., Neon Serverless Postgres) |
| `GOOGLE_OAUTH_CLIENT_ID` | Optional | Enables **Continue with Google** (`/accounts/google/callback/`) |
| `GOOGLE_OAUTH_CLIENT_SECRET` | Optional | Google OAuth 2.0 Web Client secret |
| `SUPABASE_URL` | Optional | `https://<ref>.supabase.co` for persistent photo storage |
| `SUPABASE_SECRET_KEY` | Optional | Supabase Secret API key (`sb_secret_...` or `service_role`) |
| `SUPABASE_STORAGE_BUCKET` | Optional | Public bucket name (defaults to `listing-images`) |
| `ALLOW_ANY_EMAIL_DOMAIN` | Optional (`True`) | Set `False` to restrict sign-ups to pre-registered `Campus` domains |

</details>

---

## Project Layout

| Path | Responsibility |
| :--- | :--- |
| `accounts/` | Custom `User`, `Campus` resolution, Google OAuth 2.0, Profile Completion Gate |
| `listings/` | Campus-scoped listings, filters, soft-delete, `seed_data` management command |
| `messaging/` | Zero-IDOR two-pane buyer/seller conversations |
| `transactions/` | `Requested -> Agreed -> Mutual Confirmation -> Completed/Sold` state machine |
| `reviews/` | Post-completion verified reviews + live `Avg` rating |
| `uniswap/` | Env-driven `settings.py`, zero-dependency `storage.py` (Supabase), URL routing |
| `templates/`, `static/css/` | Lab Notebook Django templates and single token-driven `style.css` |
| `tests/` | Cross-app security, IDOR, ownership, state-machine, and review test suites |
| `render.yaml`, `.github/workflows/` | Render Blueprint (Python 3.12 + Gunicorn) and GitHub Actions CI |

---

## Automated Test Suite

```bash
python manage.py test
```

All **44 tests** run automatically on every push via [GitHub Actions](.github/workflows/tests.yml), verifying:
- **Verification &amp; Profile Gates** — unverified users blocked from protected routes; incomplete profiles blocked from `request_deal`, `agree`, and `complete`.
- **Google OAuth 2.0** — CSRF `state` validation, new-user profile redirect, existing-user linking, and domain restriction enforcement.
- **Zero-IDOR &amp; Ownership** — outsiders receive `404` on chats/deals/reviews; non-owners receive `403` on edit/delete; deletion soft-marks `Removed`.
- **Mutual Handoff State Machine** — seller-only `Agreed` transition; neither party can unilaterally complete; both confirming marks `Completed` &amp; `Sold`.
- **Verified Reviews &amp; Storage** — blocks pre-completion and duplicate reviews; tests `Avg` aggregation and `SupabaseStorage` upload/delete.

---

## Links & License

- **Live Production App:** [uniswap-iog8.onrender.com](https://uniswap-iog8.onrender.com/)
- **Technical Showcase:** [rosander0.github.io/UniSwap](https://rosander0.github.io/UniSwap/)
- **License:** [GNU AGPLv3](LICENSE)
