# Ethos — a style-taste engine that learns what you love 👗🧠

Ethos is a small, opinionated recommendation API for **fashion style discovery**. Show a
person 30 outfit images, let them tap *like* or *dislike*, and Ethos quietly builds a
profile of their taste — which styles they gravitate toward, how strongly, and how that
preference drifts over time. Think of it as a *swipe-to-vibe* engine for wardrobes.

It is a pure JSON backend (Flask): no frontend baked in, so you can wire it up to a web
app, a mobile client, or another AI agent. Images live in S3, an optional OpenAI pass can
tag and background-remove uploads, and the whole taste model runs on a lightweight,
explainable scoring algorithm — no black boxes, no GPU required.

> **Live demo — deploying soon.** Ethos is a backend service (not a static site), so the
> demo will be an API endpoint rather than a page you click. Watch this space.

---

## Why Ethos is a little different

Most recommenders just memorize clicks. Ethos tries to be *fair to every style* while
still homing in on your favourites:

- **Exploration vs. exploitation** — a recency-aware exploration score makes sure niche
  styles still get a turn on the runway, so the profile isn't dominated by whatever showed
  up first.
- **Decay + baseline** — old opinions gently fade (`DECAY_FACTOR`) toward a neutral
  baseline, so tastes are allowed to *change their mind*.
- **Mandatory coverage** — six anchor styles (`classic`, `creative`, `fashionista`,
  `modern`, `sophisticated`, `street`) are always sampled before the model commits, so it
  never tunnel-visions on iteration one.
- **Explainable scores** — every like/dislike records its exact score delta and a
  timestamped history, so you can show a user *why* they got the profile they did.

All of the knobs live in one place (`config.py` → `ALGORITHM_PARAMS`), so tuning the
personality of the engine is a two-line change.

---

## How a session flows

```mermaid
sequenceDiagram
    participant C as Client
    participant E as Ethos API
    participant S as S3 (style images)
    C->>E: POST /api/preference  {access_id, gender}
    E-->>C: preference_id + ai_id
    loop 30 iterations
        C->>E: GET  /iteration/{n}   (fetch next image)
        E->>S: pick style + image
        E-->>C: image_url, style, iteration
        C->>E: POST /iteration/{n}  {feedback: like|dislike}
        E-->>C: updated score, next image
    end
    C->>E: POST /profile   (persist result)
    C->>E: GET  /profile   -> top_styles + full history
```

Under the hood the code is split into small, testable pieces:

| File | Job |
| --- | --- |
| `style_algorithm.py` | The Flask app + all API routes (the entry point). |
| `components/score_manager.py` | Updates style scores from feedback (decay, weights). |
| `components/image_selector.py` | Exploration scoring + picks the next style/image. |
| `components/results_manager.py` | Normalizes raw scores into a clean 0–1 profile. |
| `s3_handler.py` | Lists available style images from your S3 bucket. |
| `image_analysis.py` | Optional OpenAI image tagging endpoints. |
| `image_processor.py` | Optional background removal for uploaded images. |
| `config.py` | All tunable parameters + S3 settings in one spot. |

---

## Get it running (from zero) 🚀

You need **Python 3.11+** and roughly five minutes. No AWS or OpenAI keys are required just
to boot the server and poke the health check — those only unlock the image-serving parts.

**1. Grab the code**

```bash
git clone https://github.com/waleedsworld/ethosfinal.git
cd ethosfinal
```

**2. Make a virtual environment** (keeps your system Python tidy)

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

**3. Install the dependencies**

```bash
pip install -r requirements.txt
```

> Heads-up: `rembg` (background removal) pulls in a chunky ML runtime. Ethos imports it
> *lazily*, so if you only care about the taste engine you can comment it out of
> `requirements.txt` and everything else still runs.

**4. Add your config** (optional but recommended)

```bash
cp .env.example .env
# then open .env and fill in AWS + OpenAI keys if you have them
```

**5. Fire it up**

```bash
python style_algorithm.py
```

You'll see it listening on `http://localhost:5020`. Change the port anytime with
`PORT=8080 python style_algorithm.py`.

---

## Take it for a spin 🧪

**Health check** — is the engine awake?

```bash
curl http://localhost:5020/api
# {"status": "ok"}
```

**Start a taste session:**

```bash
curl -X POST http://localhost:5020/api/preference \
  -H 'Content-Type: application/json' \
  -d '{"access_id": "demo_user", "gender": "women"}'
# {"ai_id": "AI_demo_user_59515a6f", "preference_id": "83bdd483-..."}
```

From there, walk the 30 iterations (`GET`/`POST` on `/api/preference/{id}/iteration/{n}`)
and finish with `POST /profile`. The full endpoint reference lives in
[`test.md`](./test.md), and [`test_api.py`](./test_api.py) is a ready-made walkthrough:

```bash
python test_api.py            # drives a whole session against a running server
```

---

## Automated tests ✅

A fast, network-free [`pytest`](https://docs.pytest.org) suite lives in [`tests/`](./tests).
It covers the scoring math, image selection, result normalisation, S3 key parsing, and the
JSON API end to end — the S3 layer is stubbed, so nothing reaches out to the network.

```bash
pip install -r requirements-dev.txt
pytest                        # runs the tests/ suite
```

The manual scripts at the repo root (`test.py`, `test1.py`, `test_api.py`) are integration
walkthroughs that expect a running server or optional ML dependencies; `pytest` is scoped to
`tests/` (see `pytest.ini`) and does not collect them.

---

## Configuration cheatsheet

Everything is env-driven (see `.env.example`):

| Variable | What it does | Default |
| --- | --- | --- |
| `aws_access_key_id` / `aws_secret_access_key` | Read style images from S3 | — |
| `OPENAI_API_KEY` | Enables the image-tagging endpoints | — |
| `UPLOAD_BUCKET` | Where processed uploads are written | `ethos-uploads` |
| `DATA_DIR` | Where the CSV "database" is stored | `./data` |
| `PORT` | API port | `5020` |
| `FLASK_DEBUG` | Toggle debug mode | `true` |

Tune the recommender itself in `config.py` under `ALGORITHM_PARAMS` — like weight, dislike
weight, decay, recency boost, and exploration factor.

---

## Notes & honest caveats

- State is persisted to **CSV files** in `DATA_DIR` — dead simple to inspect, but swap in a
  real database before you scale.
- The dev server (`app.run`) is for local use; put a WSGI server (gunicorn/uWSGI) in front
  for anything real.
- The image-serving routes assume an S3 bucket laid out as
  `Styles/<gender>/<style>/<file>` — see `s3_handler.py`.

---

## License

Released for personal and educational use. Style responsibly. ✨
