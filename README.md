# Proven

Learn business from real Indian stories. A free, static learning site:

- **Reading Room** – long, sourced case studies (Jio, Netflix India, Parle-G, Maggi, Zerodha, Amul, boAt)
- **Failure Wall** – Dunzo, Byju's, Café Coffee Day, Kingfisher Airlines, Jet Airways, plus similar shut-downs from [premortem](https://navneetges-wq.github.io/premortem/)
- **What would you do?** – 12 real business decisions
- **Business Jargon** – 140 terms in plain English across 18 topics, with a quiz
- **Pricing Psychology** and **Podcasts**

Plain HTML, CSS and JavaScript. No build step, no accounts; saved items stay in the visitor's browser.

## Updating content

- Articles: edit the JSON files in `drafts/`, then run `python3 drafts/build_articles.py drafts articles.js`
- premortem shut-downs: `python3 drafts/build_shutdowns.py <path to premortem repo> shutdowns.js`
