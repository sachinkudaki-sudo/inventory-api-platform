import pytest

from app import create_app
from app.models import db


@pytest.fixture
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.test_client() as test_client:
        yield test_client
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def product(client):
    resp = client.post(
        "/products",
        json={"name": "Keyboard", "sku": "KB-1", "price": 25.50, "stock": 10},
    )
    return resp.get_json()


@pytest.fixture
def customer(client):
    resp = client.post("/customers", json={"name": "Asha", "email": "asha@example.com"})
    return resp.get_json()
