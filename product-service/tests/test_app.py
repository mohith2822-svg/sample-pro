import os
import sys
import pytest

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from app import app, db, Product


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"

    with app.app_context():
        db.create_all()

        db.session.add(
            Product(name="Laptop", price=55000.00)
        )
        db.session.add(
            Product(name="Mobile", price=25000.00)
        )
        db.session.commit()

        with app.test_client() as client:
            yield client

        db.session.remove()
        db.drop_all()


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json["message"] == "Product Service is running successfully"


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_get_products(client):
    response = client.get("/products")

    assert response.status_code == 200
    assert len(response.json) == 2
    assert response.json[0]["name"] == "Laptop"
    assert response.json[1]["name"] == "Mobile"
