# Shield-X 🛡️

Shield-X is an educational URL threat-checking application. It sends a submitted URL to the backend, which checks Google Safe Browsing for known malware and social-engineering matches.

> **Important:** A result with no known match does not prove that a URL is safe. Shield-X is a learning project, not a replacement for browser protections or professional security tooling.

## Features

- FastAPI backend with a versioned JSON API.
- HTTP/HTTPS URL validation and request size limits.
- Google Safe Browsing integration kept on the server.
- Explicit threat, no-known-match, and service-error states.
- Responsive frontend with accessible result announcements.
- Automated backend tests with mocked upstream responses.

## Architecture

```text
Browser (HTML/CSS/JavaScript)
       | POST /api/v1/check (JSON)
       v
FastAPI validation and API
       | HTTPS request (server-side API key)
       v
Google Safe Browsing
       |
       v
Threat result returned to browser
```

## Project structure

```text
Shield-X/
├── .github/
│   └── workflows/
│       └── tests.yml
├── tests/
│   └── test_backend.py
├── backend.py
├── index.html
├── script.js
├── style.css
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Requirements

- Python 3.10+
- A Google Safe Browsing API key for live URL checks
- A modern browser

## Local setup

1. Clone the repository and enter the folder:

   ```bash
   git clone https://github.com/Veeraarun/Shield-X.git
   cd Shield-X
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS/Linux:
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Create a local `.env` file based on `.env.example`, then set `GOOGLE_API_KEY` to a **newly rotated** Google Safe Browsing key. Never commit the real `.env` file or place the key in frontend JavaScript.

5. Start the API:

   ```bash
   uvicorn backend:app --reload --port 8000
   ```

6. Serve the frontend from the project directory in a second terminal (for example, with VS Code Live Server on port 5500), then open its local URL. The default backend URL is `http://127.0.0.1:8000`.

The backend loads `.env` through `python-dotenv`. For deployment, configure environment variables in the hosting provider instead of uploading an env file.

## API

### `GET /health`

Returns a simple service health response.

### `POST /api/v1/check`

Request:

```json
{ "url": "https://example.com" }
```

Possible successful statuses:

- `threat_detected`: a known threat match was returned.
- `no_known_threat`: no match was returned by the checked database; this is not a safety guarantee.

Invalid input returns HTTP 422. Missing server configuration returns HTTP 503. Upstream timeout and connection/service failures return HTTP 504 or 502.

Interactive API documentation is available at `/docs` while the backend is running.

## Run tests

```bash
python -m pytest -q
```

Tests mock the Google Safe Browsing request. They do not need a real API key and do not make external API calls.

## Security and deployment notes

- Rotate any API key that was ever committed to Git. Deleting a key from the latest version does not remove it from Git history.
- Keep the API key server-side and restrict it in Google Cloud where practical.
- Set `CORS_ORIGINS` to the exact deployed frontend origin(s); do not use a wildcard in production.
- Deploy the frontend and backend over HTTPS. Set `window.SHIELD_X_API_URL` before loading `script.js` to point the frontend at the deployed API.
- Add authentication, abuse protection/rate limiting, monitoring, and quota controls before exposing this as a public service.

## Limitations

Shield-X checks only the threat categories configured in the backend and only against the provider's available threat data. New, unreported, or unsupported threats may not be detected. A clean result must never be interpreted as a guarantee.

## Team

- Veeraarun V
- Vettrivelan G
- Ammu Krishnaprasad
- Roshni A
