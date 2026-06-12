from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_openapi_contract_has_core_routes():
    schema = client.get("/openapi.json").json()
    paths = schema["paths"]
    required = [
        "/api/auth/wechat/mock-login",
        "/api/assistant/chat",
        "/api/recommendations",
        "/api/policies/ask",
        "/api/admin/offline-sync/jobs",
        "/api/admin/offline-db/tables/{table_name}/rows",
        "/api/admin/llm/providers",
        "/api/admin/verification/prd",
    ]
    for path in required:
        assert path in paths


def test_prd_coverage_static_contract():
    response = client.get("/api/admin/verification/prd")
    assert response.status_code == 200
    data = response.json()
    assert data["all_passed"] is True
    ids = {item["id"] for item in data["checks"]}
    assert {"login_wechat_mock", "gaokao_vault_adapter", "recommendation_buckets", "llm_management"} <= ids
