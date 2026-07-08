from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.db.session import get_session
from app.main import app
from app.services.bootstrap import bootstrap_defaults


@pytest.fixture()
def test_engine(tmp_path: Path):
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as seed_session:
        bootstrap_defaults(seed_session, secret_key_path=tmp_path / "secret.key")
    return engine


@pytest.fixture()
def session(test_engine):
    with Session(test_engine) as session:
        yield session


@pytest.fixture(autouse=True)
def isolated_app_db(monkeypatch, test_engine):
    import app.core.security as security_module
    import app.main as main_module

    secret_path = Path(str(test_engine.url.database)).parent / "secret.key"

    def override_session():
        with Session(test_engine) as session:
            yield session

    def init_test_db():
        SQLModel.metadata.create_all(test_engine)

    def bootstrap_test_defaults(session):
        bootstrap_defaults(session, secret_key_path=secret_path)

    monkeypatch.setattr(security_module.settings, "secret_key_path", secret_path)
    monkeypatch.setattr(main_module.settings, "secret_key_path", secret_path)
    monkeypatch.setattr(main_module, "engine", test_engine)
    monkeypatch.setattr(main_module, "init_db", init_test_db)
    monkeypatch.setattr(main_module, "bootstrap_defaults", bootstrap_test_defaults)
    app.dependency_overrides[get_session] = override_session
    yield
    app.dependency_overrides.clear()
