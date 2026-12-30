from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.security import get_token_claims
from app.main import app

client = TestClient(app)


def test_health_endpoint_connects_to_database() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["auth_configured"] is True


def test_public_config_hides_secrets() -> None:
    response = client.get("/api/config/public")
    assert response.status_code == 200
    body = response.json()
    assert "app_name" in body
    assert "supabase_url" in body
    assert "supabase_anon_key" in body
    assert "database_url" not in body
    assert "supabase_jwt_secret" not in body
    assert "supabase_service_role_key" not in body
    assert "storage_configured" in body


def test_auth_dependency_rejects_missing_and_invalid_tokens() -> None:
    test_app = FastAPI()

    @test_app.get("/protected")
    def protected_route(claims: dict = Depends(get_token_claims)) -> dict:
        return {"sub": claims["sub"]}

    protected_client = TestClient(test_app)
    assert protected_client.get("/protected").status_code == 401
    assert (
        protected_client.get(
            "/protected", headers={"Authorization": "Bearer invalid.jwt.token"}
        ).status_code
        == 401
    )
