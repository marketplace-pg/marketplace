import json
import urllib.error
import urllib.request


BASE = "http://127.0.0.1:8000"


def request(method, path, payload=None, token=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = json.loads(exc.read().decode("utf-8"))
        raise AssertionError("%s %s -> %s: %s" % (method, path, exc.code, body)) from exc


def expect_status(method, path, expected, payload=None, token=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        urllib.request.urlopen(req, timeout=10).read()
        raise AssertionError("Expected HTTP %s for %s %s" % (expected, method, path))
    except urllib.error.HTTPError as exc:
        assert exc.code == expected, "Expected %s but received %s" % (expected, exc.code)


def run():
    status, health = request("GET", "/api/health")
    assert status == 200 and health["status"] == "ok"

    sectors_status, sectors = request("GET", "/api/sectors")
    provinces_status, provinces = request("GET", "/api/provinces")
    assert sectors_status == 200 and len(sectors) == 21
    assert provinces_status == 200 and len(provinces) == 22
    _, shared_search = request("GET", "/api/search?q=coffee")
    assert "listings" in shared_search and "activities" in shared_search
    _, payment_status = request("GET", "/api/payments/status")
    assert payment_status["live_processing"] is False

    suffix = "workflow"
    _, buyer = request("POST", "/api/auth/register", {
        "email": "buyer+" + suffix + "@example.com",
        "password": "StrongBuyerPassword123",
        "role": "buyer",
        "full_name": "Workflow Buyer",
    })
    _, seller = request("POST", "/api/auth/register", {
        "email": "seller+" + suffix + "@example.com",
        "password": "StrongSellerPassword123",
        "role": "seller",
        "full_name": "Workflow Seller",
        "business_name": "Workflow PNG Supplies",
        "province": "National Capital District",
        "town": "Port Moresby",
    })
    buyer_token = buyer["access_token"]
    seller_token = seller["access_token"]
    _, password_change = request("POST", "/api/me/password", {
        "current_password": "StrongSellerPassword123",
        "new_password": "UpdatedSellerPassword123",
    }, seller_token)
    assert password_change["status"] == "updated"
    _, business = request("GET", "/api/me/business", token=seller_token)
    assert business["business_name"] == "Workflow PNG Supplies"
    _, business_update = request("PATCH", "/api/me/business", {
        "business_name": "Workflow PNG Supplies",
        "description": "Updated workflow business profile.",
        "province": "National Capital District",
        "town": "Port Moresby",
        "address": "Waigani",
        "business_type": "Wholesaler",
    }, seller_token)
    assert business_update["status"] == "updated"

    _, outsider = request("POST", "/api/auth/register", {
        "email": "outsider+" + suffix + "@example.com",
        "password": "StrongOutsiderPassword123",
        "role": "buyer",
        "full_name": "Authorization Outsider",
    })
    outsider_token = outsider["access_token"]
    expect_status("GET", "/api/admin/summary", 403, token=outsider_token)

    _, listing = request("POST", "/api/listings", {
        "title": "Workflow Coffee Beans",
        "description": "Locally sourced coffee beans for automated workflow testing.",
        "listing_type": "product",
        "price": 25,
        "currency": "PGK",
        "quantity": 100,
        "location": "Port Moresby",
    }, seller_token)
    assert listing["status"] == "pending"

    _, admin_login = request("POST", "/api/auth/login", {
        "email": "admin@boxion.local",
        "password": "Test-Admin-Password-2026!",
    })
    admin_token = admin_login["access_token"]
    _, moderated = request("PATCH", "/api/admin/listings/%s/status?status=active" % listing["id"], token=admin_token)
    assert moderated["status"] == "active"

    _, cart_item = request("POST", "/api/cart/items", {
        "listing_id": listing["id"],
        "quantity": 2,
    }, buyer_token)
    assert cart_item["status"] == "added"
    _, cart = request("GET", "/api/cart", token=buyer_token)
    assert len(cart["items"]) == 1 and cart["total"] == 50
    _, cart_checkout = request("POST", "/api/cart/checkout", token=buyer_token)
    assert len(cart_checkout["orders"]) == 1
    assert cart_checkout["payment_status"] == "unpaid"

    _, rfq = request("POST", "/api/rfqs", {
        "listing_id": listing["id"],
        "title": "Coffee supply quotation",
        "details": "Please quote 20 bags.",
        "quantity": 20,
        "target_price": 500,
    }, buyer_token)
    _, quote = request("POST", "/api/quotes", {
        "rfq_id": rfq["id"],
        "price": 24,
        "quantity": 20,
        "terms": "Collection in Port Moresby",
    }, seller_token)
    _, accepted = request("POST", "/api/quotes/%s/accept" % quote["id"], token=buyer_token)
    assert accepted["status"] == "accepted"

    _, order = request("POST", "/api/orders", {
        "listing_id": listing["id"],
        "quantity": 5,
    }, buyer_token)
    assert order["status"] == "placed" and order["total"] == 125

    _, updated = request("PATCH", "/api/orders/%s" % order["id"], {
        "status": "delivered",
        "delivery_status": "dispatched",
        "delivery_reference": "TEST-DELIVERY-001",
    }, seller_token)
    assert updated["status"] == "delivered"

    _, review = request("POST", "/api/reviews", {
        "order_id": order["id"],
        "rating": 5,
        "comment": "Workflow test review",
    }, buyer_token)
    assert "id" in review

    _, summary = request("GET", "/api/admin/summary", token=admin_token)
    assert summary["orders"] >= 1 and summary["reviews"] >= 1

    _, analytics = request("GET", "/api/admin/analytics", token=admin_token)
    assert analytics["data_basis"] == "actual_database_records"
    assert analytics["orders"] >= 1

    _, dispute = request("POST", "/api/disputes", {
        "order_id": order["id"],
        "category": "delivery_disagreement",
        "description": "Automated workflow delivery dispute test.",
    }, buyer_token)
    assert dispute["status"] == "submitted"

    _, dispute_update = request("PATCH", "/api/admin/disputes/%s" % dispute["id"], {
        "status": "under_review",
        "resolution_notes": "Initial automated workflow review.",
    }, admin_token)
    assert dispute_update["status"] == "under_review"

    _, archived = request("DELETE", "/api/me/listings/%s" % listing["id"], token=seller_token)
    assert archived["status"] == "archived"

    print("PASS: health")
    print("PASS: 21 sectors and 22 provinces")
    print("PASS: buyer and seller registration")
    print("PASS: listing moderation")
    print("PASS: RFQ and quote acceptance")
    print("PASS: order, delivery and review workflow")
    print("PASS: admin summary")
    print("PASS: analytics and dispute workflow")


if __name__ == "__main__":
    run()
