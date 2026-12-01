# GeM BidSure AI

A procurement review prototype for checking bidder PDFs against tender requirements. The workbench extracts draft requirements for approval, retrieves evidence with document and page references, compares numeric thresholds, screens declared expiry dates, and exports saved findings as PDF or XLSX.

[Hosted demo](https://gem-bidsure-ai.vercel.app/) · [API documentation](https://gem-bidsure-api.onrender.com/docs) · [Demo kit](docs/GeM-BidSure-AI-Demo-Kit.zip) · [Research paper](docs/GeM-BidSure-AI-IEEE-Research-Paper.pdf) · [Presentation](docs/GeM-BidSure-AI-Presentation.pptx)

The hosted demo uses rule-based review. Optional local Qwen inference can highlight evidence and suggest follow-up questions. Reviewers remain responsible for interpreting findings and making procurement decisions. Use synthetic or authorized documents.

## Run locally

The project uses Python 3.12 and Node.js 22 in CI. Run the backend and frontend in separate terminals.

**Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export JWT_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
uvicorn main:app --reload
```

On PowerShell, activate with `.\.venv\Scripts\Activate.ps1` and set the secret with `$env:JWT_SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")`. The backend defaults to SQLite and serves API docs at http://localhost:8000/docs. Optional OCR for image-only PDF pages requires Tesseract with English language data.

**Frontend**

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. The frontend defaults to the local API. To override it, set `VITE_API_URL` before starting Vite.

### PostgreSQL with Docker Compose

From the repository root, use [.env.example](.env.example) as a template for an untracked `.env`. Set a random `JWT_SECRET_KEY`, a `POSTGRES_PASSWORD`, and a matching `DATABASE_URL` such as `postgresql+psycopg://bidsure:PASSWORD@db:5432/bidsure`. URL-encode the password in the connection string if it contains reserved characters. Run `docker compose up --build` and start the frontend as shown above.

## Try the bidder review

1. Register with a password of at least 12 characters, sign in, and create a tender.
2. Upload the [demo tender](docs/demo/01-tender.pdf) to the tender's document repository. Select **Extract requirements** and approve the ISO certificate draft.
3. Add a requirement with description `Minimum RAM 16 GB`, metric `RAM`, minimum threshold `16`, and unit `GB`.
4. Create two bidders and upload the [32 GB submission](docs/demo/02-bidder-pass.pdf) and [8 GB submission](docs/demo/03-bidder-fail.pdf) under the respective bidders.
5. Select each bidder and choose **Run bid review agent**. The RAM check should meet the threshold for the 32 GB bid and flag the 8 GB bid. The ISO requirement calls for manual review with cited evidence.
6. To save findings for PDF or XLSX export, choose **Run verification** for that bidder. The Bid Review Agent itself returns an advisory result without saving findings.

The review endpoint is `POST /api/tenders/{tid}/bidders/{bid}/review-agent` and requires the tender owner's bearer token.

For a second walkthrough with an expired certificate, an exact-threshold bid, and missing evidence, use the [Bid Review Agent demo files](docs/demo-agent/README.md).

## Optional local LLM with Ollama

Install [Ollama](https://ollama.com/download), start it on its default loopback address, and run `ollama pull qwen2.5:0.5b`. Run Ollama and the native FastAPI backend on the same computer. Set these variables in the backend's shell before starting it.

| Variable | Value |
| --- | --- |
| `ENABLE_LLM_EVIDENCE_REVIEW` | `true` |
| `LLM_BASE_URL` | `http://127.0.0.1:11434/v1` |
| `LLM_MODEL` | `qwen2.5:0.5b` |
| `LLM_API_KEY` | `ollama` |
| `LLM_EVIDENCE_TIMEOUT_SECONDS` | `90` |
| `LLM_EVIDENCE_STRUCTURED_OUTPUT` | `true` |

Ollama ignores the placeholder key. Inference runs on your computer and uses no paid API. The model receives up to three excerpts each for up to eight manual-review findings. The API checks that the quote appears in the supplied excerpt before displaying it with its source page. If inference fails, the workbench still returns its rule-based findings.

Compose also forwards these settings. A container needs an endpoint it can reach, so the loopback URL above is for the native backend. The public Render backend cannot reach an Ollama process on your computer through its own loopback address.

## Hosting

Vercel builds the `frontend` directory with `VITE_API_URL` set to the Render API origin. Render builds the `backend` directory with its Dockerfile and uses `DATABASE_URL`, `JWT_SECRET_KEY`, and `FRONTEND_ORIGIN`. The API uses `/health` for readiness. Uploaded PDF bytes and extracted text are stored in the database.

An administrator can separately enable hosted model inference with `ENABLE_LLM_EVIDENCE_REVIEW=true` and a server-side provider key. The backend defaults to GPT-4.1 mini and supports an OpenAI-compatible endpoint through `LLM_BASE_URL`. Enable hosted inference only with authorization to send selected requirement text and bidder excerpts to that provider.

## Tests and classifier evaluation

```bash
(cd backend && python -m unittest discover -v)
(cd frontend && npm ci && npm run build)
python backend/evaluate_model.py
```

The bundled classifier suggests requirement categories. Its archived evaluation achieved 100% accuracy and 1.00 macro F1 on a synthetic split with 96 training and 48 held-out examples across four categories. These scores do not measure accuracy on real tender documents or compliance decisions.

The prototype processes PDFs synchronously and uses per-tender ownership. It has no live GeM integration or certificate issuer authentication. The expiry check screens dates declared in the submitted text.
