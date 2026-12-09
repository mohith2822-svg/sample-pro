import os
from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# PostgreSQL connection
app.config["SQLALCHEMY_DATABASE_URI"] = (
    os.getenv("DATABASE_URL")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# Product database model
class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)


@app.route("/")
def home():
    return jsonify({
        "message": "Product Service is running successfully"
    })


@app.route("/products")
def get_products():
    products = Product.query.all()

    result = [
        {
            "id": product.id,
            "name": product.name,
            "price": float(product.price)
        }
        for product in products
    ]

    return jsonify(result)


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
