import os

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite+pysqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def project(client):
    response = client.post(
        "/projects",
        json={"name": "demo", "description": "Учебный проект", "owner": "student"},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture()
def diagram(client, project):
    response = client.post(
        "/diagrams",
        json={"project_id": project["id"], "title": "Order flow", "template": "default"},
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture()
def lifelines(client, diagram):
    first = client.post(
        f"/diagrams/{diagram['id']}/lifelines",
        json={"name": "A", "kind": "actor", "position": 0},
    )
    second = client.post(
        f"/diagrams/{diagram['id']}/lifelines",
        json={"name": "B", "kind": "participant", "position": 1},
    )
    assert first.status_code == 201 and second.status_code == 201
    return first.json(), second.json()
