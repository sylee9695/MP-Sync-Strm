from pathlib import Path

import pytest
from sqlmodel import Session, SQLModel, create_engine

from app.services.bootstrap import bootstrap_defaults


@pytest.fixture()
def test_engine(tmp_path: Path):
    db_path = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    with Session(engine) as seed_session:
        bootstrap_defaults(seed_session)
    return engine


@pytest.fixture()
def session(test_engine):
    with Session(test_engine) as session:
        yield session
