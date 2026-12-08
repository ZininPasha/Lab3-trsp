import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

pytestmark = pytest.mark.integration
postgres_module = pytest.importorskip("testcontainers.postgres")
PostgresContainer = postgres_module.PostgresContainer


@pytest.fixture(scope="module")
def postgres():
    with PostgresContainer("postgres:16-alpine") as container:
        yield container


@pytest.fixture()
def pg_engine(postgres):
    url = postgres.get_connection_url()
    url = url.replace("postgresql+psycopg2", "postgresql+psycopg")
    url = url.replace("postgresql://", "postgresql+psycopg://")
    engine = create_engine(url)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def pg_client(pg_engine):
    TestingSession = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_postgres_connection(pg_engine):
    with pg_engine.connect() as connection:
        assert connection.execute(text("select 1")).scalar_one() == 1


def test_full_crud_on_postgres(pg_client):
    project = pg_client.post("/projects", json={"name": "pg-demo"})
    assert project.status_code == 201
    diagram = pg_client.post(
        "/diagrams",
        json={"project_id": project.json()["id"], "title": "PG flow", "template": "default"},
    )
    assert diagram.status_code == 201
    lifeline = pg_client.post(
        f"/diagrams/{diagram.json()['id']}/lifelines",
        json={"name": "A", "kind": "actor", "position": 0},
    )
    assert lifeline.status_code == 201
    assert pg_client.get(f"/diagrams/{diagram.json()['id']}/lifelines").json()


def test_schema_on_postgres(pg_engine):
    with pg_engine.connect() as connection:
        tables = {
            row[0]
            for row in connection.execute(
                text("select tablename from pg_tables where schemaname='public'")
            )
        }
    assert {"projects", "diagrams", "validation_runs"} <= tables
