# BizIn

Learn business from real Indian stories. A free, static learning site:

- **Reading Room** – long, sourced case studies (Jio, Netflix India, Parle-G, Maggi, Zerodha, Amul, boAt)
- **Failure Wall** – Dunzo, Byju's, Café Coffee Day, Kingfisher Airlines, Jet Airways, plus similar shut-downs from [premortem](https://navneetges-wq.github.io/premortem/)
- **What would you do?** – 12 real business decisions
- **Business Jargon** – 1,250+ terms in plain English across 19 topics (including a 165-term Negotiation section), with a quiz
- **Latest news** – business headlines refreshed daily
- **Pricing Psychology** and **Podcasts**

## Automatic updates (GitHub Actions)

- `daily.yml` (06:00 IST): headlines from 6 news feeds, newest podcast episodes (YouTube feeds), premortem shut-downs
- `weekly-story.yml` (Mondays): AI researches the next company in `drafts/auto_story.py`, writes a long story from fetched sources only, and publishes it only if automatic checks pass. Needs repo secrets `TAVILY_API_KEY` and `GEMINI_API_KEY`. When the list in `auto_story.py` runs out, it picks a new company from the week's headlines. The same weekly job adds up to 3 sourced jargon terms (`drafts/auto_jargon.py`). Results are logged in `drafts/auto_log.md`.

Plain HTML, CSS and JavaScript. No build step, no accounts; saved items stay in the visitor's browser.

## Updating content

- Articles: edit the JSON files in `drafts/`, then run `python3 drafts/build_articles.py drafts articles.js`
- premortem shut-downs: `python3 drafts/build_shutdowns.py <path to premortem repo> shutdowns.js`

- Jargon: hand-written terms live in `jargon.html`; the larger dictionary is built by `python3 drafts/build_terms.py drafts/terms_src terms_more.js`
