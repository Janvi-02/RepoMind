from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
import pytest
from starlette.testclient import TestClient
import yaml

from app.config import Settings, _DEFAULT_CORS_ORIGINS


def test_cors_origins_parses_single_plain_url_from_env(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://repomind-web.onrender.com")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-minimum-32-characters-long")
    cfg = Settings(_env_file=None)
    assert cfg.CORS_ORIGINS == ["https://repomind-web.onrender.com"]


def test_cors_origins_parses_comma_separated_and_strips_trailing_slash(monkeypatch):
    monkeypatch.setenv(
        "CORS_ORIGINS",
        "https://repomind-web.onrender.com/ , http://localhost:5173/, https://repomind-web.onrender.com",
    )
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-minimum-32-characters-long")
    cfg = Settings(_env_file=None)
    assert cfg.CORS_ORIGINS == [
        "https://repomind-web.onrender.com",
        "http://localhost:5173",
    ]


def test_cors_origins_parses_json_array_and_normalizes_slashes(monkeypatch):
    monkeypatch.setenv(
        "CORS_ORIGINS",
        '["https://repomind-web.onrender.com/","http://127.0.0.1:5173"]',
    )
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-minimum-32-characters-long")
    cfg = Settings(_env_file=None)
    assert cfg.CORS_ORIGINS == [
        "https://repomind-web.onrender.com",
        "http://127.0.0.1:5173",
    ]


def test_cors_origins_empty_string_falls_back_to_defaults(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "   ")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-minimum-32-characters-long")
    cfg = Settings(_env_file=None)
    assert cfg.CORS_ORIGINS == _DEFAULT_CORS_ORIGINS


def test_cors_origins_invalid_json_raises_validation_error(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "[not-valid-json")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-minimum-32-characters-long")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_cors_middleware_allows_parsed_render_origin(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://repomind-web.onrender.com/")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret-key-minimum-32-characters-long")
    cfg = Settings(_env_file=None)

    probe_app = FastAPI()
    probe_app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @probe_app.get("/health")
    def health():
        return {"status": "ok"}

    with TestClient(probe_app) as client:
        allowed = client.options(
            "/health",
            headers={
                "Origin": "https://repomind-web.onrender.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert allowed.status_code == 200
        assert allowed.headers.get("access-control-allow-origin") == "https://repomind-web.onrender.com"

        blocked = client.options(
            "/health",
            headers={
                "Origin": "https://untrusted.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert blocked.headers.get("access-control-allow-origin") is None


def test_render_yaml_blueprint_free_tier_contract():
    repo_root = Path(__file__).resolve().parent.parent.parent
    render_yaml = repo_root / "render.yaml"
    assert render_yaml.is_file(), "render.yaml must exist at repository root"

    spec = yaml.safe_load(render_yaml.read_text(encoding="utf-8"))
    assert "databases" not in spec
    services = {svc["name"]: svc for svc in spec["services"]}
    assert set(services.keys()) == {"repomind-api", "repomind-web"}

    api = services["repomind-api"]
    assert api["type"] == "web"
    assert api["runtime"] == "python"
    assert api["plan"] == "free"
    assert "disks" not in api
    assert "$PORT" in api["startCommand"]
    assert "--workers 1" in api["startCommand"]
    assert api["healthCheckPath"] == "/api/health/readiness"
    api_env = {entry["key"]: entry for entry in api["envVars"]}
    assert api_env["QDRANT_ENABLED"]["value"] == "false"
    assert api_env["LLM_EXTERNAL_FALLBACK_ENABLED"]["value"] == "false"
    assert api_env["LLM_PRIMARY_PROVIDER"]["value"] == "gemini"
    assert api_env["JWT_SECRET_KEY"]["generateValue"] is True
    assert api_env["GEMINI_API_KEY"]["sync"] is False
    assert api_env["CORS_ORIGINS"]["sync"] is False

    web = services["repomind-web"]
    assert web["type"] == "web"
    assert web["runtime"] == "static"
    assert web["staticPublishPath"] == "frontend/dist"
    assert "plan" not in web
    assert web["routes"] == [
        {"type": "rewrite", "source": "/*", "destination": "/index.html"}
    ]
    web_env = {entry["key"]: entry for entry in web["envVars"]}
    assert web_env["VITE_API_BASE_URL"]["sync"] is False
