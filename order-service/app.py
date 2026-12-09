import os
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
import requests

app = Flask(__name__)

PRODUCT_SERVICE_URL = "http://product-service:5000"

# PostgreSQL configuration
app.config["SQLALCHEMY_DATABASE_URI"] = (
    os.getenv("DATABASE_URL")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# Order database model
class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(30), nullable=False)


@app.route("/")
def home():
    return jsonify({
        "message": "Order Service is running successfully"
    })


# Retrieve orders from PostgreSQL
@app.route("/orders", methods=["GET"])
def get_orders():
    orders = Order.query.all()

    result = [
        {
            "id": order.id,
            "product_id": order.product_id,
            "quantity": order.quantity,
            "status": order.status
        }
        for order in orders
    ]

    return jsonify(result)


# Create a new order
@app.route("/orders", methods=["POST"])
def create_order():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON body is required"}), 400

    product_id = data.get("product_id")
    quantity = data.get("quantity")

    if not isinstance(product_id, int) or isinstance(product_id, bool):
        return jsonify({"error": "Valid product_id is required"}), 400

    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
        return jsonify({"error": "Quantity must be a positive integer"}), 400

    try:
        response = requests.get(
            f"{PRODUCT_SERVICE_URL}/products",
            timeout=3
        )
        response.raise_for_status()
        products = response.json()

        if not isinstance(products, list):
            return jsonify({
                "error": "Invalid response from Product Service"
            }), 502

    except requests.RequestException:
        return jsonify({
            "error": "Product Service is unavailable"
        }), 503

    except ValueError:
        return jsonify({
            "error": "Invalid response from Product Service"
        }), 502

    product_exists = any(
        isinstance(product, dict) and product.get("id") == product_id
        for product in products
    )

    if not product_exists:
        return jsonify({
            "error": f"Product ID {product_id} does not exist"
        }), 404

    new_order = Order(
        product_id=product_id,
        quantity=quantity,
        status="CONFIRMED"
    )

    try:
        db.session.add(new_order)
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Failed to save order to PostgreSQL")
        return jsonify({
            "error": "Unable to save order"
        }), 500

    return jsonify({
        "id": new_order.id,
        "product_id": new_order.product_id,
        "quantity": new_order.quantity,
        "status": new_order.status
    }), 201


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
