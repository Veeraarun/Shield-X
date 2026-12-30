import os
from urllib.parse import urlsplit

import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

load_dotenv()

SAFE_BROWSING_URL = "https://safebrowsing.googleapis.com/v4/threatMatches:find"
REQUEST_TIMEOUT_SECONDS = 10


class URLCheckRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)

    @field_validator("url")
    @classmethod
    def validate_http_url(cls, value: str) -> str:
        value = value.strip()
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Enter a complete URL starting with http:// or https://.")
        if parsed.username or parsed.password:
            raise ValueError("URLs containing embedded credentials are not supported.")
        try:
            parsed.port
        except ValueError as exc:
            raise ValueError("The URL contains an invalid port.") from exc
        return value


class URLCheckResponse(BaseModel):
    url: str
    status: str
    message: str
    threat_types: list[str] = Field(default_factory=list)


app = FastAPI(
    title="Shield-X API",
    description="Checks submitted URLs against Google Safe Browsing threat data.",
    version="2.0.0",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://127.0.0.1:5500,http://localhost:5500"
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["POST", "GET"],
    allow_headers=["Content-Type"],
)


@app.get("/health")
def health_check():
    return {"status": "ok", "service": "shield-x-api"}


@app.post("/api/v1/check", response_model=URLCheckResponse)
def check_url(request: URLCheckRequest):
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="URL checking is temporarily unavailable: the API key is not configured.",
        )

    payload = {
        "client": {"clientId": "shield-x", "clientVersion": "2.0.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": request.url}],
        },
    }

    try:
        response = requests.post(
            SAFE_BROWSING_URL,
            params={"key": api_key},
            json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        result = response.json()
    except requests.Timeout as exc:
        raise HTTPException(
            status_code=504, detail="The threat-intelligence service timed out. Try again."
        ) from exc
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=502, detail="Could not reach the threat-intelligence service."
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=502, detail="The threat-intelligence service returned an invalid response."
        ) from exc

    if not isinstance(result, dict):
        raise HTTPException(
            status_code=502,
            detail="The threat-intelligence service returned an invalid response.",
        )

    matches = result.get("matches", [])
    if not isinstance(matches, list) or any(
        not isinstance(match, dict) or not isinstance(match.get("threatType", "UNKNOWN"), str)
        for match in matches
    ):
        raise HTTPException(
            status_code=502,
            detail="The threat-intelligence service returned an invalid response.",
        )

    threat_types = sorted({match.get("threatType", "UNKNOWN") for match in matches})
    if threat_types:
        return URLCheckResponse(
            url=request.url,
            status="threat_detected",
            message="A known security threat was reported for this URL. Avoid opening it.",
            threat_types=threat_types,
        )

    return URLCheckResponse(
        url=request.url,
        status="no_known_threat",
        message=(
            "No matching threat was found in the checked database. "
            "This does not guarantee that the URL is safe."
        ),
    )
