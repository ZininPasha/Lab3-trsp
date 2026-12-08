def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "0.3.0"}


def test_metrics_exposes_counters(client):
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "seqedit_requests_total" in response.text
    assert "seqedit_validations_total" in response.text
    assert "seqedit_exports_total" in response.text


def test_create_project(client):
    response = client.post("/projects", json={"name": "demo"})
    assert response.status_code == 201
    body = response.json()
    assert body["id"] == 1
    assert body["name"] == "demo"
    assert body["owner"] == "student"


def test_create_project_invalid(client):
    response = client.post("/projects", json={"name": "   "})
    assert response.status_code == 422


def test_list_and_get_projects(client):
    client.post("/projects", json={"name": "alpha"})
    client.post("/projects", json={"name": "beta"})
    listing = client.get("/projects")
    assert listing.status_code == 200
    assert [item["name"] for item in listing.json()] == ["alpha", "beta"]
    single = client.get("/projects/1")
    assert single.status_code == 200
    assert single.json()["name"] == "alpha"
    assert client.get("/projects/999").status_code == 404


def test_update_project(client, project):
    response = client.patch(
        f"/projects/{project['id']}", json={"description": "Обновлено"}
    )
    assert response.status_code == 200
    assert response.json()["description"] == "Обновлено"


def test_delete_project_cascade(client, project, diagram):
    response = client.delete(f"/projects/{project['id']}")
    assert response.status_code == 204
    assert client.get(f"/diagrams/{diagram['id']}").status_code == 404


def test_create_diagram(client, project):
    first = client.post(
        "/diagrams",
        json={"project_id": project["id"], "title": "First", "template": "default"},
    )
    second = client.post(
        "/diagrams",
        json={"project_id": project["id"], "title": "Second", "template": "minimal"},
    )
    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["sequence_no"] == 1
    assert second.json()["sequence_no"] == 2


def test_diagram_unknown_template(client, project):
    response = client.post(
        "/diagrams",
        json={"project_id": project["id"], "title": "Bad", "template": "unknown"},
    )
    assert response.status_code == 422


def test_list_diagrams_filter(client, project, diagram):
    other = client.post("/projects", json={"name": "other"}).json()
    client.post(
        "/diagrams",
        json={"project_id": other["id"], "title": "Other", "template": "default"},
    )
    response = client.get(f"/diagrams?project_id={project['id']}")
    assert response.status_code == 200
    assert [item["title"] for item in response.json()] == ["Order flow"]


def test_add_lifeline(client, diagram):
    response = client.post(
        f"/diagrams/{diagram['id']}/lifelines",
        json={"name": "Client", "kind": "actor", "position": 0},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Client"


def test_add_message(client, lifelines):
    first, second = lifelines
    response = client.post(
        f"/diagrams/{first['diagram_id']}/messages",
        json={
            "source_lifeline_id": first["id"],
            "target_lifeline_id": second["id"],
            "seq": 1,
            "text": "request",
            "kind": "sync",
        },
    )
    assert response.status_code == 201
    assert response.json()["seq"] == 1


def test_message_same_lifelines(client, lifelines):
    first, _ = lifelines
    response = client.post(
        f"/diagrams/{first['diagram_id']}/messages",
        json={
            "source_lifeline_id": first["id"],
            "target_lifeline_id": first["id"],
            "seq": 1,
            "text": "self",
            "kind": "sync",
        },
    )
    assert response.status_code == 201
    run = client.post(f"/diagrams/{first['diagram_id']}/validate").json()
    assert "SELF_MESSAGE" in {issue["code"] for issue in run["issues"]}


def test_validate_endpoint(client, lifelines):
    first, second = lifelines
    client.post(
        f"/diagrams/{first['diagram_id']}/messages",
        json={
            "source_lifeline_id": first["id"],
            "target_lifeline_id": second["id"],
            "seq": 1,
            "text": "request",
            "kind": "sync",
        },
    )
    response = client.post(f"/diagrams/{first['diagram_id']}/validate")
    assert response.status_code == 200
    body = response.json()
    assert body["is_valid"] is True
    assert "NO_RETURNS" in {issue["code"] for issue in body["issues"]}


def test_export_puml(client, lifelines):
    first, second = lifelines
    client.post(
        f"/diagrams/{first['diagram_id']}/messages",
        json={
            "source_lifeline_id": first["id"],
            "target_lifeline_id": second["id"],
            "seq": 1,
            "text": "request",
            "kind": "sync",
        },
    )
    response = client.post(
        f"/diagrams/{first['diagram_id']}/export", json={"fmt": "puml"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["filename"].endswith(".puml")
    assert "@startuml" in body["content"]
    assert '"A" as L1' in body["content"]


def test_export_unknown_format(client, diagram):
    response = client.post(
        f"/diagrams/{diagram['id']}/export", json={"fmt": "pdf"}
    )
    assert response.status_code == 422

