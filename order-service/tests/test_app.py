import os
import sys
import pytest
from unittest.mock import Mock, patch

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from app import app, db, Order


@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"

    with app.app_context():
        db.create_all()

        with app.test_client() as client:
            yield client

        db.session.remove()
        db.drop_all()


def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json["message"] == "Order Service is running successfully"


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_get_orders(client):
    db.session.add(
        Order(product_id=1, quantity=2, status="CONFIRMED")
    )
    db.session.commit()

    response = client.get("/orders")

    assert response.status_code == 200
    assert len(response.json) == 1
    assert response.json[0]["product_id"] == 1
    assert response.json[0]["quantity"] == 2


@patch("app.requests.get")
def test_create_valid_order(mock_get, client):
    mock_response = Mock()
    mock_response.json.return_value = [
        {"id": 1, "name": "Laptop", "price": 55000.0}
    ]
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    response = client.post(
        "/orders",
        json={"product_id": 1, "quantity": 3}
    )

    assert response.status_code == 201
    assert response.json["product_id"] == 1
    assert response.json["quantity"] == 3
    assert response.json["status"] == "CONFIRMED"


def test_create_order_with_invalid_json(client):
    response = client.post(
        "/orders",
        data="invalid-json",
        content_type="application/json"
    )

    assert response.status_code == 400
    assert response.json["error"] == "Valid JSON body is required"


def test_create_order_with_invalid_product_id(client):
    response = client.post(
        "/orders",
        json={"product_id": "abc", "quantity": 2}
    )

    assert response.status_code == 400
    assert response.json["error"] == "Valid product_id is required"


def test_create_order_with_invalid_quantity(client):
    response = client.post(
        "/orders",
        json={"product_id": 1, "quantity": 0}
    )

    assert response.status_code == 400
    assert response.json["error"] == "Quantity must be a positive integer"


@patch("app.requests.get")
def test_create_order_with_non_existing_product(mock_get, client):
    mock_response = Mock()
    mock_response.json.return_value = [
        {"id": 1, "name": "Laptop", "price": 55000.0}
    ]
    mock_response.raise_for_status.return_value = None
    mock_get.return_value = mock_response

    response = client.post(
        "/orders",
        json={"product_id": 99, "quantity": 2}
    )

    assert response.status_code == 404
    assert response.json["error"] == "Product ID 99 does not exist"


@patch("app.requests.get")
def test_create_order_when_product_service_unavailable(mock_get, client):
    import requests

    mock_get.side_effect = requests.ConnectionError(
        "Product Service unavailable"
    )

    response = client.post(
        "/orders",
        json={"product_id": 1, "quantity": 2}
    )

    assert response.status_code == 503
    assert response.json["error"] == "Product Service is unavailable"
