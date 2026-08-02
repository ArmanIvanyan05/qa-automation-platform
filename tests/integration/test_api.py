from fastapi.testclient import TestClient

SPEC = {
    "content": "openapi: 3.0.3\ninfo: {title: Demo, version: 1.0.0}\npaths:\n  /health:\n    get:\n      operationId: checkHealth\n      responses:\n        '200': {description: OK}\n",
    "filename": "demo.yaml",
}


def test_health_and_request_id(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "known-id"})
    assert response.status_code == 200 and response.headers["x-request-id"] == "known-id"
    assert client.get("/ready").json() == {"status": "ready"}


def test_authentication_flow_and_generic_failure(client: TestClient) -> None:
    registered = client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "SecurePassword123!"},
    )
    assert registered.status_code == 201 and "password" not in registered.text
    duplicate = client.post(
        "/api/v1/auth/register",
        json={"email": "user@example.com", "password": "SecurePassword123!"},
    )
    assert duplicate.status_code == 409
    failed = client.post(
        "/api/v1/auth/login", json={"email": "user@example.com", "password": "wrong"}
    )
    assert (
        failed.status_code == 401
        and failed.json()["error"]["message"] == "Invalid email or password"
    )
    login = client.post(
        "/api/v1/auth/login", json={"email": "user@example.com", "password": "SecurePassword123!"}
    )
    tokens = login.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=headers).json()["email"] == "user@example.com"
    assert (
        client.post(
            "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
        ).status_code
        == 200
    )


def test_project_spec_generation(client: TestClient, auth_headers: dict[str, str]) -> None:
    created = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Demo", "description": "API", "base_url": "https://example.com"},
    )
    assert created.status_code == 201
    project_id = created.json()["id"]
    listing = client.get("/api/v1/projects?name=Dem", headers=auth_headers).json()
    assert listing["total"] == 1 and listing["items"][0]["name"] == "Demo"
    stats = client.get("/api/v1/dashboard/statistics", headers=auth_headers)
    assert stats.status_code == 200 and stats.json()["total_projects"] == 1
    page = client.get("/api/v1/dashboard/page", headers=auth_headers)
    assert page.status_code == 200 and "Quality statistics" in page.text
    imported = client.post(
        f"/api/v1/projects/{project_id}/specifications/raw", headers=auth_headers, json=SPEC
    )
    assert imported.status_code == 201 and imported.json()["operations"] == 1
    assert (
        client.post(
            f"/api/v1/projects/{project_id}/specifications/raw", headers=auth_headers, json=SPEC
        ).status_code
        == 409
    )
    operations = client.get(
        f"/api/v1/projects/{project_id}/specifications/{imported.json()['id']}/operations",
        headers=auth_headers,
    )
    assert operations.json()[0]["operation_id"] == "checkHealth"
    generated = client.post(f"/api/v1/projects/{project_id}/generate", headers=auth_headers)
    assert generated.status_code == 201 and generated.json()["generated"] == 1
    archive = client.get(f"/api/v1/projects/{project_id}/generated-tests.zip", headers=auth_headers)
    assert archive.headers["content-type"] == "application/zip"
    updated = client.patch(
        f"/api/v1/projects/{project_id}", headers=auth_headers, json={"description": "Updated"}
    )
    assert updated.json()["description"] == "Updated"
    assert client.delete(f"/api/v1/projects/{project_id}", headers=auth_headers).status_code == 204


def test_permission_boundary(client: TestClient, auth_headers: dict[str, str]) -> None:
    project = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Private", "base_url": "https://example.com"},
    ).json()
    client.post(
        "/api/v1/auth/register",
        json={"email": "other@example.com", "password": "OtherSecurePassword!"},
    )
    token = client.post(
        "/api/v1/auth/login",
        json={"email": "other@example.com", "password": "OtherSecurePassword!"},
    ).json()["access_token"]
    other_headers = {"Authorization": f"Bearer {token}"}
    assert client.get(f"/api/v1/projects/{project['id']}", headers=other_headers).status_code == 403
    assert client.get("/api/v1/projects").status_code == 401


def test_safe_run_and_reports(
    client: TestClient, auth_headers: dict[str, str], mock_api_url: str
) -> None:
    project = client.post(
        "/api/v1/projects",
        headers=auth_headers,
        json={"name": "Runnable", "base_url": mock_api_url},
    ).json()
    project_id = project["id"]
    client.post(
        f"/api/v1/projects/{project_id}/specifications/raw",
        headers=auth_headers,
        json=SPEC,
    )
    client.post(f"/api/v1/projects/{project_id}/generate", headers=auth_headers)
    created = client.post(
        f"/api/v1/projects/{project_id}/runs",
        headers=auth_headers,
        json={"environment_name": "test", "target_base_url": mock_api_url},
    )
    assert created.status_code == 202
    run_id = created.json()["id"]
    report = client.get(
        f"/api/v1/projects/{project_id}/runs/{run_id}/report.json", headers=auth_headers
    )
    assert report.status_code == 200
    assert report.json()["statistics"]["passed"] == 1
    html = client.get(
        f"/api/v1/projects/{project_id}/runs/{run_id}/report.html", headers=auth_headers
    )
    assert html.status_code == 200 and "Runnable" in html.text
