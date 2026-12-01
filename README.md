# GeM BidSure AI — milestone 1
Development foundation, not production-ready. Python 3.11+ and Node 20+.

Backend (from backend directory):
```
python -m venv .venv
# activate .venv using your OS command
pip install -r requirements.txt
```
Set JWT_SECRET_KEY to a strong random value in your shell (PowerShell: `$env:JWT_SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")`). Then run `uvicorn main:app --reload`.

Frontend (separate terminal, frontend directory): `npm install` then `npm run dev`. Open http://localhost:5173. API docs: http://localhost:8000/docs.

Register with a 12-character password, sign in, create a tender, upload a text PDF and search page evidence. SQLite and local file storage persist across restarts. PostgreSQL can be selected with DATABASE_URL=postgresql+psycopg://... .

Limitations: synchronous PDF processing, keyword search only, per-user isolation rather than full RBAC, no OCR, bidder entities, AI, reports, migrations, malware scanning, production deployment or calibrated evaluation yet. Do not upload confidential procurement data. No live GeM integration. Dependencies and runtime integration have not been tested in this environment.

## Extended MVP
Select a tender, enter approved requirements, create a bidder, upload bidder PDFs and run verification. Numeric rules support min/max/eq through API; UI exposes minimum. Optional Tesseract OCR requires installed Tesseract language data. Optional LLM_API_KEY, LLM_MODEL and LLM_BASE_URL enable advisory summaries; document excerpts are sent to that provider, so use synthetic data unless authorized. Reports export PDF/XLSX. This is not production ready: synchronous processing, lexical retrieval, no issuer authentication, no formal approval workflow, no RBAC or cloud deployment. Run `python -m unittest test_verification` from backend. Frontend and full integration not tested.

## V3 deployment preparation
Includes ranked BM25 retrieval, optional local embeddings (install sentence-transformers separately), draft requirement extraction, certificate expiry screening, human review records, and audit/analytics endpoints. Five synthetic unit tests pass. No official GeM corpus or trained classifier is included. Upload only synthetic or authorized data. PostgreSQL Docker Compose configuration requires a URL-encoded password in DATABASE_URL (host `db`), POSTGRES_PASSWORD, and a random JWT_SECRET_KEY. Run `docker compose up --build`, then run the frontend locally as above. For Render use backend Dockerfile, set DATABASE_URL and JWT_SECRET_KEY, and set FRONTEND_ORIGIN to the deployed Vercel origin. On Vercel choose frontend as root and set VITE_API_URL to the deployed backend origin. No live deployment has been verified. Local embeddings are optional and not installed by default; document processing is synchronous. Uploaded original files are not durable on ephemeral cloud storage; extracted text is stored in the database. Not approved for real procurement decisions.

## Hosted deployment and classifier evaluation

The Render Blueprint uses the existing `gem-bidsure-db` instance in Singapore and generates the authentication secret. The Vercel project builds from `frontend` and needs `VITE_API_URL` set to the Render backend origin. Set `FRONTEND_ORIGIN` on Render to the production Vercel origin. Uploaded PDFs and extracted text are stored in the database.

Run `python backend/evaluate_model.py` with the backend dependencies installed to reproduce the category model evaluation against the bundled synthetic held-out split. The classifier suggests categories during draft extraction and evidence verification. Compliance findings use the existing evidence retrieval and review rules.

The supplied split contains 96 training and 48 test examples across four categories. The archived classifier achieved 100% accuracy and 1.00 macro F1. Test templates differ from training templates and reuse the same subject terms. These scores do not establish performance on real tender documents or measure the accuracy of compliance decisions.

## Bid review agent

In the compliance workbench, select a bidder and choose **Run bid review agent**. The agent checks which inputs are available, verifies approved requirements against readable bidder pages, screens declared expiry dates, and suggests follow-up with document and page references. It can screen dates while requirements await approval.

The run is advisory and read-only. Use **Run verification** to save findings for the existing report exports. Officers remain responsible for reviewing evidence and making procurement decisions.

To enable AI evidence review, set `ENABLE_LLM_EVIDENCE_REVIEW=true` and set `LLM_API_KEY` as a server-side secret on Render. The agent defaults to OpenAI GPT-4.1 mini. Set `LLM_MODEL` to override it. If you use `LLM_BASE_URL`, the OpenAI-compatible provider must support JSON mode.

Enable this setting only when your provider is authorized to receive the selected tender requirement text and bidder document excerpts. For up to eight manual-review findings per run, the agent batches up to three excerpts per finding into one request. The backend checks that each quotation appears in the supplied excerpt and attaches the original document and page. Reviewers see the highlighted passage and a suggested question alongside the existing finding. Any entries beyond the batch limit still receive local verification. If the provider is unavailable, local verification and expiry screening still return results.

API: `POST /api/tenders/{tid}/bidders/{bid}/review-agent` with the signed-in tender owner's bearer token.

### Run evidence review locally with Ollama

This option uses your computer for inference and requires no provider account or API credits. Run both the FastAPI backend and Ollama on the same machine, with Ollama bound to its default loopback address. Use the local frontend or a frontend configured for that local backend.

1. Install [Ollama](https://ollama.com/download) and start it. Run `ollama pull qwen2.5:0.5b` to download the model.
2. Set these variables in the shell that starts FastAPI, along with the existing `JWT_SECRET_KEY`. The value `ollama` is a placeholder ignored by the local server.

   | Variable | Value |
   | --- | --- |
   | `ENABLE_LLM_EVIDENCE_REVIEW` | `true` |
   | `LLM_BASE_URL` | `http://127.0.0.1:11434/v1` |
   | `LLM_MODEL` | `qwen2.5:0.5b` |
   | `LLM_API_KEY` | `ollama` |
   | `LLM_EVIDENCE_TIMEOUT_SECONDS` | `90` |
   | `LLM_EVIDENCE_STRUCTURED_OUTPUT` | `true` |

3. Start FastAPI and Vite using the local development commands above. Add an approved requirement with description `ISO certificate`, upload `docs/demo/02-bidder-pass.pdf` under a bidder, and select **Run bid review agent**.

The local model is a lightweight demo option. The backend verifies quotations and keeps compliance decisions in the existing local checks. The hosted Render service cannot use the Ollama server on your computer through its own loopback address.
