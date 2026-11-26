# TRUEVOICE — Audio Deepfake & Voice-Spoofing Detection Prototype

A full-stack prototype for uploading audio, running a Wav2Vec2 anti-deepfake classifier, reviewing signal measurements, and saving detection history.

**Current inference status:** trained weights are not included in this repository. Detection returns HTTP 503 until the licensed checkpoint is installed. The API does not substitute random output for a real prediction.

**Evaluation status:** benchmark figures previously shown in project materials have not been independently reproduced. The repository contains reference benchmark data, but no dataset manifest, train/test split, sample counts, or end-to-end evaluation script to support those figures.

- **Frontend:** React (Vite), Plain CSS, Audio Detection and Forensics Studio
- **Backend:** Python, FastAPI, SQLAlchemy, PyTorch, Librosa, SciPy, Scikit-Learn
- **Model:** Wav2Vec2-Large Anti-Deepfake inference path (licensed checkpoint installed separately)
- **Database:** MySQL (SQLite fallback for local dev)
- **Deployment:** Docker / docker-compose

```
project/
  frontend/     React app (pages: Home, Detect Studio, Forensics, Result, Dashboard, Settings)
  backend/      FastAPI + ML Pipeline (metrics, features, classifiers, benchmark_data)
  docker-compose.yml
```

---

## Development status

| Status | Features |
|---|---|
| Implemented in the application | Registration and login; audio upload and preprocessing; database-backed detection history; waveform and spectrogram views; dashboard analytics; owner-checked PDF report downloads. |
| API present; integration/configuration required | Feedback and disputes, sharing, teams, API keys, email verification, and password recovery. Email delivery requires valid SMTP settings. These flows have not all been end-to-end audited. |
| In progress | Genuine Wav2Vec2 inference requires the licensed checkpoint described below. Signal indicators are measurements, not separate trained classifiers. |
| Planned | Reproducible benchmark runs with published dataset/split details; webhook delivery; bulk audio analysis; automated security and end-to-end test coverage. |

### Benchmark evidence

`backend/ml/benchmark_data.py` contains reference figures for the prototype; those values are not generated from an evaluation run in this repository. `backend/ml/metrics.py` provides metric calculations for supplied scores, but the repository does not currently include the evaluation dataset, version, split manifest, sample counts, or a script that reproduces the reported figures. Treat historical EER/min-tDCF values as unverified until those materials are added and the run is reproducible.

The score-metric runner accepts a CSV with `label,score` columns (`bonafide` or `spoof`; higher scores mean more bonafide confidence). It records dataset/version/split/model identifiers, class counts, a score-file SHA-256, EER, min-tDCF, confusion counts, and ROC/DET coordinates:

```bash
python backend/scripts/evaluate_scores.py scores.csv \
  --dataset DATASET_NAME --version DATASET_VERSION --split TEST_SPLIT \
  --model CHECKPOINT_ID --output evaluation.json
```

This runner calculates metrics for scores you provide; it does not evaluate a model or establish dataset provenance. Do not publish results until the input scores, dataset license/version, split procedure, checkpoint, and preprocessing steps are documented.

---

## Application features

### Core workflow
- Register or log in, upload or record audio, and review the saved result and history.
- Audio is decoded and resampled to 16 kHz mono before inference.
- Real classifier inference requires the checkpoint below; without it, `/api/detect` responds with HTTP 503.

### Signal review
- Play the selected audio with a waveform view.
- Generate a spectrogram for a saved detection.
- Display signal-derived measurements separately from classifier output.

### Accounts and reports
- JWT-based registration and login, per-user detection history, analytics, and PDF report downloads.
- Feedback, disputes, sharing, team management, API key, email verification, and password reset endpoints are present. Their integrations depend on configuration and have not all been end-to-end audited.
- Webhook delivery and bulk audio analysis are not implemented yet.

## Model

The classifier uses the
[`nii-yamagishilab/wav2vec-large-anti-deepfake`](https://huggingface.co/nii-yamagishilab/wav2vec-large-anti-deepfake)
checkpoint (CC-BY-NC-SA-4.0). The original reference code depends on the
unmaintained `fairseq==0.12.2`, so the model architecture (7-layer Conv1d
feature extractor, 24 transformer blocks, adaptive pool, linear head) is
re-implemented in pure PyTorch in [backend/ml/model.py](backend/ml/model.py)
and loaded from the safetensors file directly.

To install the weights locally:

```bash
huggingface-cli download nii-yamagishilab/wav2vec-large-anti-deepfake \
  --local-dir backend/ml/wav2vec_anti_deepfake
```

The model uses the upstream **CC-BY-NC-SA-4.0** license. Review its terms before
redistributing or deploying the weights. Checkpoints are excluded from Git and
Docker build contexts. For local Docker, the Compose file mounts the downloaded
checkpoint directory read-only. If the weights are absent, inference fails with
HTTP 503 rather than returning a placeholder classification.

The frontend just sends audio; the backend handles decode (via FFmpeg),
preprocessing (resample to 16 kHz mono and analyze up to the first 64600 samples,
about 4 seconds). Short clips are kept at their original length rather than
repeated to fill the window. Predictions are model estimates and can include
false positives; they are not proof that a recording is synthetic.

## Running locally (without Docker)

### 1. Database
Install MySQL locally, then either let SQLAlchemy create the tables
automatically (it does, on backend startup) or run the schema by hand:
```bash
mysql -u root -p < backend/database/schema.sql
```
For zero-config local dev, set `DATABASE_URL=sqlite:///./instance/audio_detect_db.sqlite3`
in `backend/.env` to use the bundled SQLite fallback.

### 2. Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env          # optional for local SQLite; edit if using MySQL
uvicorn app:app --host 127.0.0.1 --port 5003
```
API runs at `http://127.0.0.1:5003`. Check `http://127.0.0.1:5003/api/health`.

### 3. Frontend
```bash
cd frontend
npm install
VITE_API_URL=http://127.0.0.1:5003 npm run dev -- --host 127.0.0.1 --port 5177
```
App runs at `http://127.0.0.1:5177`.

The checked-in defaults in `backend/app.py` and `frontend/vite.config.js` use
ports 5002 and 5176. The commands above match the alternate 5003/5177 setup used
for this project’s current local run.

## Running with Docker (everything at once)

```bash
cp .env.example .env
# Replace all placeholder values in .env with unique random secrets first.
docker compose up --build
```
- Frontend: `http://localhost:5173`
- Backend: `http://localhost:5000`
- MySQL: `127.0.0.1:3306` (restricted app user from `.env`; root password is only used by MySQL)

The Compose file requires separate `MYSQL_ROOT_PASSWORD`, `DB_PASSWORD`, and
`JWT_SECRET_KEY` values. Keep `.env` private. The example file contains
placeholders only; generate unique secrets before starting the stack. Compose
sets `USE_SQLITE=false`, waits for MySQL health, and routes frontend `/api/*`
requests through Nginx to the backend.

## API endpoints

### Authentication
| Method | Endpoint             | Auth | Description                      |
|--------|----------------------|------|----------------------------------|
| POST   | `/api/auth/register`  | —    | Create an account, returns JWT   |
| POST   | `/api/auth/login`     | —    | Log in, returns JWT              |

### Detection
| Method | Endpoint             | Auth       | Description                          |
|--------|----------------------|------------|--------------------------------------|
| POST   | `/api/detect`         | optional   | Upload audio and get a Wav2Vec2 prediction (503 if weights are missing) |
| GET    | `/api/history`       | required   | Logged-in user's past detections     |
| GET    | `/api/spectrogram/:id`| required   | Get spectrogram data for detection   |
| GET    | `/api/reports/detections/:id.pdf` | required | Download an owned detection report |

### Reference benchmark data
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/benchmark/models` | Static reference figures; not a reproduced evaluation |
| GET | `/api/benchmark/generalisation` | Static reference figures; not a reproduced evaluation |
| GET | `/api/benchmark/boundary-stress` | Static reference figures; not a reproduced evaluation |

### Analytics
| Method | Endpoint                       | Auth      | Description                    |
|--------|--------------------------------|-----------|--------------------------------|
| GET    | `/api/analytics/overview`       | required  | Dashboard overview stats        |
| GET    | `/api/analytics/detections`    | required  | Paginated detection history      |
| GET    | `/api/analytics/stats/summary`  | required  | Quick stats summary             |

### Feedback & Disputes
| Method | Endpoint                        | Auth      | Description                      |
|--------|---------------------------------|-----------|----------------------------------|
| POST   | `/api/feedback/`               | required  | Submit feedback on detection      |
| GET    | `/api/feedback/user`            | required  | List user's feedback              |
| POST   | `/api/disputes/`               | required  | Create dispute for detection      |
| GET    | `/api/disputes/`               | required  | List user's disputes              |

### Sharing
| Method | Endpoint                        | Auth      | Description                      |
|--------|---------------------------------|-----------|----------------------------------|
| POST   | `/api/shares/`                 | required  | Create shareable link            |
| GET    | `/api/shares/`                 | required  | List user's shares                |
| DELETE | `/api/shares/:id`              | required  | Deactivate a share                |
| GET    | `/api/public/shared/:share_id` | —         | Access shared result (public)    |

### Teams
| Method | Endpoint                        | Auth      | Description                      |
|--------|---------------------------------|-----------|----------------------------------|
| POST   | `/api/teams/`                  | required  | Create a team                    |
| GET    | `/api/teams/:id`              | required  | Get team details                  |
| POST   | `/api/teams/:id/invite`        | required  | Invite a member                  |

### Settings
| Method | Endpoint                        | Auth      | Description                      |
|--------|---------------------------------|-----------|----------------------------------|
| GET    | `/api/settings/me`             | required  | Get current user profile          |
| PUT    | `/api/settings/me`             | required  | Update profile                   |
| PUT    | `/api/settings/password`        | required  | Change password                  |
| POST   | `/api/settings/verify-email`    | —         | Verify email with token          |
| POST   | `/api/settings/forgot-password` | —         | Request password reset           |
| POST   | `/api/settings/reset-password`  | —         | Reset password with token        |
| DELETE | `/api/settings/me`             | required  | Delete account                   |

### API Keys
| Method | Endpoint                        | Auth      | Description                      |
|--------|---------------------------------|-----------|----------------------------------|
| POST   | `/api/api-keys/`               | required  | Create API key                   |
| GET    | `/api/api-keys/`               | required  | List API keys                    |
| DELETE | `/api/api-keys/:key_id`        | required  | Revoke API key                   |

### Health
| Method | Endpoint             | Auth | Description                      |
|--------|----------------------|------|----------------------------------|
| GET    | `/api/health`        | —    | Health check                     |
| GET    | `/`                 | —    | API info and available endpoints  |

## Deployment notes

- **Backend → Render/Railway:** point it at `backend/`, set the variables shown
  in the repository-root `.env.example` plus `DATABASE_URL` (or `DB_*` vars) for your managed
  MySQL instance. Use `uvicorn app:app --host 0.0.0.0 --port $PORT` and provide
  the licensed model checkpoint through a private artifact store or secure
  persistent mount.
- **Frontend → Vercel/Netlify:** point it at `frontend/`, build command
  `npm run build`, output directory `dist`, and set `VITE_API_URL` to your
  deployed backend URL.
- Update `CORS_ORIGINS` on the backend to include your deployed frontend URL.

## Architecture

```
Frontend (React)
    │
    │ HTTP/REST + JWT
    ▼
Backend (FastAPI)
    │
    ├── Routes (auth, detect, analytics, feedback, shares, teams, settings)
    │
    ├── Services (email, PDF)
    │
    ├── ML Pipeline (wav2vec2 model, spectrogram, cache, queue)
    │
    └── Database (SQLAlchemy ORM)
             │
             ├── Users, Detections
             ├── Feedback, Disputes
             ├── Shares, Teams, Invitations
             └── API Keys
```

## License

The TRUEVOICE application code is provided under the MIT license.
The underlying Wav2Vec2 model uses CC-BY-NC-SA-4.0.
