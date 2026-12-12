from sqlalchemy import select

from app.models.product import Product

# ---------- GET /products ----------


async def test_list_products_unauthorized_exact_401(client):
    resp = await client.get("/api/v1/products")
    assert resp.status_code == 401
    assert resp.json() == {"code": 401, "message": "Unauthorized"}


async def test_list_products_as_user_returns_only_active(
    admin_client, user_client
):
    await admin_client.post("/api/v1/products", json={"name": "A", "price": 100})
    await admin_client.post("/api/v1/products", json={"name": "B", "price": 200})
    resp = await admin_client.post(
        "/api/v1/products", json={"name": "C", "price": 300}
    )
    c_id = resp.json()["id"]
    await admin_client.delete(f"/api/v1/products/{c_id}")

    resp = await user_client.get("/api/v1/products")
    assert resp.status_code == 200
    names = {p["name"] for p in resp.json()}
    assert names == {"A", "B"}


# ---------- POST /products ----------


async def test_create_product_as_admin(admin_client):
    resp = await admin_client.post(
        "/api/v1/products", json={"name": "New", "price": 500}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "New"
    assert body["price"] == 500
    assert body["is_active"] is True


async def test_create_product_as_user_forbidden(user_client):
    resp = await user_client.post(
        "/api/v1/products", json={"name": "New", "price": 500}
    )
    assert resp.status_code == 403


async def test_create_product_unauthorized_exact_401(client):
    resp = await client.post(
        "/api/v1/products", json={"name": "New", "price": 500}
    )
    assert resp.status_code == 401
    assert resp.json() == {"code": 401, "message": "Unauthorized"}


async def test_create_product_negative_price(admin_client):
    resp = await admin_client.post(
        "/api/v1/products", json={"name": "X", "price": -1}
    )
    assert resp.status_code == 422


# ---------- PATCH /products/{id} ----------


async def test_update_product_as_admin(admin_client):
    resp = await admin_client.post(
        "/api/v1/products", json={"name": "Old", "price": 100}
    )
    pid = resp.json()["id"]
    resp = await admin_client.patch(
        f"/api/v1/products/{pid}", json={"name": "New", "price": 999}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == "New"
    assert body["price"] == 999


async def test_update_product_as_user_forbidden(user_client, admin_client):
    resp = await admin_client.post(
        "/api/v1/products", json={"name": "Old", "price": 100}
    )
    pid = resp.json()["id"]
    resp = await user_client.patch(
        f"/api/v1/products/{pid}", json={"price": 999}
    )
    assert resp.status_code == 403


async def test_update_product_not_found(admin_client):
    resp = await admin_client.patch(
        "/api/v1/products/99999", json={"price": 1}
    )
    assert resp.status_code == 404


# ---------- DELETE /products/{id} (soft delete) ----------


async def test_soft_delete_product_as_admin(admin_client):
    resp = await admin_client.post(
        "/api/v1/products", json={"name": "Tmp", "price": 1}
    )
    pid = resp.json()["id"]
    resp = await admin_client.delete(f"/api/v1/products/{pid}")
    assert resp.status_code == 204


async def test_soft_delete_keeps_row_in_db(admin_client, db_session):
    resp = await admin_client.post(
        "/api/v1/products", json={"name": "Tmp", "price": 1}
    )
    pid = resp.json()["id"]
    await admin_client.delete(f"/api/v1/products/{pid}")

    result = await db_session.execute(select(Product).where(Product.id == pid))
    product = result.scalar_one_or_none()
    assert product is not None  # физически НЕ удалён
    assert product.is_active is False


async def test_soft_delete_as_user_forbidden(user_client, admin_client):
    resp = await admin_client.post(
        "/api/v1/products", json={"name": "Tmp", "price": 1}
    )
    pid = resp.json()["id"]
    resp = await user_client.delete(f"/api/v1/products/{pid}")
    assert resp.status_code == 403


async def test_soft_delete_not_found(admin_client):
    resp = await admin_client.delete("/api/v1/products/99999")
    assert resp.status_code == 404
