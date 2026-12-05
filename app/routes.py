from decimal import Decimal, InvalidOperation

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from .currency import CurrencyError, convert
from .models import Customer, Order, OrderItem, Product, db

bp = Blueprint("api", __name__)


def error(message, status):
    return jsonify(error=message), status


def parse_price(value):
    try:
        price = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return price if price >= 0 else None


# 1. GET /products
@bp.get("/products")
def list_products():
    products = Product.query.order_by(Product.id).all()
    return jsonify([p.to_dict() for p in products])


# 2. POST /products
@bp.post("/products")
def create_product():
    data = request.get_json(silent=True) or {}
    name, sku = data.get("name"), data.get("sku")
    price = parse_price(data.get("price"))
    stock = data.get("stock", 0)
    if not name or not sku or price is None or not isinstance(stock, int) or stock < 0:
        return error("name, sku, price (>= 0) and stock (int >= 0) are required", 400)

    product = Product(name=name, sku=sku, price=price, stock=stock)
    db.session.add(product)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("sku already exists", 409)
    return jsonify(product.to_dict()), 201


# 3. GET /products/<id>
@bp.get("/products/<int:product_id>")
def get_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return error("product not found", 404)
    return jsonify(product.to_dict())


# 4. PUT /products/<id>
@bp.put("/products/<int:product_id>")
def update_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return error("product not found", 404)

    data = request.get_json(silent=True) or {}
    if "name" in data:
        if not data["name"]:
            return error("name cannot be empty", 400)
        product.name = data["name"]
    if "price" in data:
        price = parse_price(data["price"])
        if price is None:
            return error("price must be a number >= 0", 400)
        product.price = price
    if "stock" in data:
        if not isinstance(data["stock"], int) or data["stock"] < 0:
            return error("stock must be an integer >= 0", 400)
        product.stock = data["stock"]

    db.session.commit()
    return jsonify(product.to_dict())


# 5. DELETE /products/<id>
@bp.delete("/products/<int:product_id>")
def delete_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        return error("product not found", 404)
    if OrderItem.query.filter_by(product_id=product_id).first():
        return error("product is used in orders and cannot be deleted", 409)
    db.session.delete(product)
    db.session.commit()
    return "", 204


# 6. POST /customers
@bp.post("/customers")
def create_customer():
    data = request.get_json(silent=True) or {}
    name, email = data.get("name"), data.get("email")
    if not name or not email or "@" not in email:
        return error("name and a valid email are required", 400)

    customer = Customer(name=name, email=email)
    db.session.add(customer)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return error("email already exists", 409)
    return jsonify(customer.to_dict()), 201


# 7. POST /orders
@bp.post("/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    customer_id, items = data.get("customer_id"), data.get("items")

    if not isinstance(customer_id, int) or not isinstance(items, list) or not items:
        return error("customer_id and a non-empty items list are required", 400)
    if db.session.get(Customer, customer_id) is None:
        return error("customer not found", 404)

    order = Order(customer_id=customer_id)
    total = Decimal("0")

    for item in items:
        product_id, qty = item.get("product_id"), item.get("quantity")
        if not isinstance(product_id, int) or not isinstance(qty, int) or qty <= 0:
            return error("each item needs product_id and quantity > 0", 400)
        product = db.session.get(Product, product_id)
        if product is None:
            return error(f"product {product_id} not found", 404)
        if product.stock < qty:
            return error(f"insufficient stock for product {product_id}", 409)

        product.stock -= qty
        order.items.append(
            OrderItem(product_id=product_id, quantity=qty, unit_price=product.price)
        )
        total += product.price * qty

    order.total = total
    db.session.add(order)
    db.session.commit()
    return jsonify(order.to_dict()), 201


# 8. GET /orders/<id>?currency=EUR
@bp.get("/orders/<int:order_id>")
def get_order(order_id):
    order = db.session.get(Order, order_id)
    if order is None:
        return error("order not found", 404)

    body = order.to_dict()
    currency = request.args.get("currency")
    if currency:
        try:
            body["converted_total"] = str(convert(order.total, currency))
            body["converted_currency"] = currency.upper()
        except CurrencyError as exc:
            return error(str(exc), 502)
    return jsonify(body)
