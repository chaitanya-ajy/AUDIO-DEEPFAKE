# Veritone — Audio Deepfake Detector

Full-stack app for detecting AI-generated / synthetic speech in an uploaded
or recorded audio clip.

- **Frontend:** React (Vite), plain CSS
- **Backend:** Python, FastAPI, SQLAlchemy, python-jose JWT
- **ML:** PyTorch implementation of `nii-yamagishilab/wav2vec-large-anti-deepfake`
  (Wav2Vec2-Large backbone) loaded from a local safetensors checkpoint
- **Database:** MySQL (SQLite fallback for local dev)
- **Deployment:** Docker / docker-compose (backend → Render/Railway, frontend → Vercel/Netlify)

```
project/
  frontend/     React app (pages: Home, Login, Register, Detect, Result, Dashboard, Settings, ModelCard, etc.)
  backend/      FastAPI + ML pipeline
  docker-compose.yml
```

## Features

### Core Detection
- Upload or record audio directly from browser
- Support for all major formats (WAV, MP3, M4A, FLAC, OGG, WEBM, MP4, MOV, AVI, MKV)
- Real-time analysis with confidence scores
- Probability breakdown (authentic vs synthetic)

### Analytics Dashboard
- Detection history and statistics
- Time-series charts showing trends over time
- Real vs synthetic ratio breakdown
- Average confidence metrics
- Team collaboration stats

### Visualization
- **Spectrogram analysis** — visualize frequency content over time
- **Waveform player** — play audio with visual waveform display
- Interactive heatmaps for frequency data

### Collaboration & Sharing
- **Shareable links** — share detection results publicly
- **Team accounts** — collaborate with team members
- Invite team members via email
- Role-based access control

### User Feedback & Quality
- **Feedback system** — rate prediction accuracy
- **Dispute system** — flag and review uncertain predictions
- Admin review workflow for disputed detections
- User feedback for model improvement

### Security & Access
- **API keys** — programmatic access for developers
- **Email verification** — verify user email addresses
- **Password reset** — secure password recovery
- JWT-based authentication
- Rate limiting on all endpoints
- Input validation and sanitization

### Enterprise Features
- **PDF report generation** — export detection reports
- **Webhook notifications** — integrate with external systems
- Team management with quotas
- Bulk analysis capabilities
- Caching for improved performance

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

The frontend just sends audio; the backend handles decode (via FFmpeg),
preprocessing (resample to 16 kHz mono, pad/trim to 64600 samples), and
inference.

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
cp .env.example .env            # then edit with your real DB credentials
python app.py
```
API runs at `http://localhost:5002` (uvicorn). Check `http://localhost:5002/api/health`.

### 3. Frontend
```bash
cd frontend
npm install
cp .env.example .env            # VITE_API_URL=http://localhost:5002
npm run dev
```
App runs at `http://localhost:5176`.

## Running with Docker (everything at once)

```bash
docker-compose up --build
```
- Frontend: `http://localhost:5173`
- Backend: `http://localhost:5000`
- MySQL: `localhost:3306` (user `root`, password `password`, db `audio_detect_db`)

## API endpoints

### Authentication
| Method | Endpoint             | Auth | Description                      |
|--------|----------------------|------|----------------------------------|
| POST   | `/api/auth/register`  | —    | Create an account, returns JWT   |
| POST   | `/api/auth/login`     | —    | Log in, returns JWT              |

### Detection
| Method | Endpoint             | Auth       | Description                          |
|--------|----------------------|------------|--------------------------------------|
| POST   | `/api/detect`         | optional   | Upload audio, get prediction          |
| GET    | `/api/history`       | required   | Logged-in user's past detections     |
| GET    | `/api/spectrogram/:id`| required   | Get spectrogram data for detection   |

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

- **Backend → Render/Railway:** point it at `backend/`, set the same env vars
  as `.env.example` plus `DATABASE_URL` (or `DB_*` vars) for your managed
  MySQL instance, and use the included `Dockerfile` or a `gunicorn app:app`
  start command.
- **Frontend → Vercel/Netlify:** point it at `frontend/`, build command
  `npm run build`, output directory `dist`, and set `VITE_API_URL` to your
  deployed backend URL.
- Update `CORS_ORIGINS` on the backend to include your deployed frontend URL.

## Model Card

For detailed information about the detection model, its architecture,
methodology, limitations, and ethical considerations, visit `/model-card`
in the web app or see `frontend/src/pages/ModelCard.jsx`.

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
             └── API Keys, Webhooks
```

## License

The Veritone application code is provided under the MIT license.
The underlying Wav2Vec2 model uses CC-BY-NC-SA-4.0.
