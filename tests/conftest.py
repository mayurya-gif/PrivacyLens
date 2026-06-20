import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("ENVIRONMENT", "test")


@pytest.fixture
def client():
    from api.main import app

    return TestClient(app)
