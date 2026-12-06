import requests

from app import currency


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def place_order(client, customer_id, product_id, quantity):
    return client.post(
        "/orders",
        json={"customer_id": customer_id, "items": [{"product_id": product_id, "quantity": quantity}]},
    )


# ---------- products ----------

def test_create_product(client):
    resp = client.post("/products", json={"name": "Mouse", "sku": "M-1", "price": 10, "stock": 5})
    assert resp.status_code == 201
    assert resp.get_json()["sku"] == "M-1"


def test_create_product_missing_fields(client):
    resp = client.post("/products", json={"name": "Bad"})
    assert resp.status_code == 400


def test_create_product_duplicate_sku(client, product):
    resp = client.post("/products", json={"name": "Other", "sku": "KB-1", "price": 5, "stock": 1})
    assert resp.status_code == 409


def test_list_products(client, product):
    resp = client.get("/products")
    assert resp.status_code == 200
    assert len(resp.get_json()) == 1


def test_get_product(client, product):
    resp = client.get(f"/products/{product['id']}")
    assert resp.status_code == 200
    assert resp.get_json()["name"] == "Keyboard"


def test_get_product_not_found(client):
    assert client.get("/products/999").status_code == 404


def test_update_product(client, product):
    resp = client.put(f"/products/{product['id']}", json={"price": 30, "stock": 20})
    assert resp.status_code == 200
    assert float(resp.get_json()["price"]) == 30
    assert resp.get_json()["stock"] == 20


def test_delete_product(client, product):
    assert client.delete(f"/products/{product['id']}").status_code == 204
    assert client.get(f"/products/{product['id']}").status_code == 404


def test_delete_product_used_in_order(client, product, customer):
    place_order(client, customer["id"], product["id"], 1)
    assert client.delete(f"/products/{product['id']}").status_code == 409


# ---------- customers ----------

def test_create_customer(client):
    resp = client.post("/customers", json={"name": "Ravi", "email": "ravi@example.com"})
    assert resp.status_code == 201
    assert resp.get_json()["email"] == "ravi@example.com"


def test_create_customer_duplicate_email(client, customer):
    resp = client.post("/customers", json={"name": "Copy", "email": "asha@example.com"})
    assert resp.status_code == 409


# ---------- orders ----------

def test_create_order_updates_stock_and_total(client, product, customer):
    resp = place_order(client, customer["id"], product["id"], 2)
    assert resp.status_code == 201
    assert float(resp.get_json()["total"]) == 51.0
    assert client.get(f"/products/{product['id']}").get_json()["stock"] == 8


def test_create_order_insufficient_stock(client, product, customer):
    resp = place_order(client, customer["id"], product["id"], 999)
    assert resp.status_code == 409


# ---------- currency integration (external API mocked) ----------

def test_order_with_currency_conversion(client, product, customer, monkeypatch):
    monkeypatch.setattr(
        currency.requests, "get", lambda *a, **kw: FakeResponse({"rates": {"EUR": 0.9}})
    )
    order = place_order(client, customer["id"], product["id"], 2).get_json()
    resp = client.get(f"/orders/{order['id']}?currency=EUR")
    assert resp.status_code == 200
    assert float(resp.get_json()["converted_total"]) == 45.9


def test_order_currency_service_down(client, product, customer, monkeypatch):
    def boom(*args, **kwargs):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(currency.requests, "get", boom)
    order = place_order(client, customer["id"], product["id"], 1).get_json()
    resp = client.get(f"/orders/{order['id']}?currency=EUR")
    assert resp.status_code == 502
