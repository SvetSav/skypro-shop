import pytest

VALID_USER = {
    "full_name": "Ivan Ivanov",
    "email": "ivan@example.com",
    "phone": "+71234567890",
    "password": "StrongPass1!",
    "confirm_password": "StrongPass1!",
}


@pytest.fixture
async def product_factory(admin_client):
    """Хелпер: создаёт продукт через админский эндпоинт."""

    async def _create(name: str, price: int) -> dict:
        resp = await admin_client.post(
            "/api/v1/products", json={"name": name, "price": price}
        )
        assert resp.status_code == 201
        return resp.json()

    return _create


# ---------- Unauthorized ----------


async def test_get_cart_unauthorized_exact_401(client):
    resp = await client.get("/api/v1/cart")
    assert resp.status_code == 401
    assert resp.json() == {"code": 401, "message": "Unauthorized"}


async def test_get_total_unauthorized_exact_401(client):
    resp = await client.get("/api/v1/cart/total")
    assert resp.status_code == 401
    assert resp.json() == {"code": 401, "message": "Unauthorized"}


# ---------- GET /cart ----------


async def test_get_cart_before_any_add_returns_404(user_client):
    resp = await user_client.get("/api/v1/cart")
    assert resp.status_code == 404


# ---------- POST /cart/items ----------


async def test_add_single_item(user_client, product_factory):
    p = await product_factory("A", 100)
    resp = await user_client.post(
        "/api/v1/cart/items",
        json={"items": [{"product_id": p["id"], "quantity": 2}]},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["items"]) == 1
    assert body["items"][0]["product_id"] == p["id"]
    assert body["items"][0]["quantity"] == 2
    assert body["items"][0]["product"]["name"] == "A"


async def test_add_multiple_items_batch(user_client, product_factory):
    p1 = await product_factory("A", 100)
    p2 = await product_factory("B", 200)
    resp = await user_client.post(
        "/api/v1/cart/items",
        json={
            "items": [
                {"product_id": p1["id"], "quantity": 1},
                {"product_id": p2["id"], "quantity": 3},
            ]
        },
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 2
    quantities = {i["product_id"]: i["quantity"] for i in items}
    assert quantities[p1["id"]] == 1
    assert quantities[p2["id"]] == 3


async def test_add_existing_item_increments_quantity(
    user_client, product_factory
):
    """Повторное добавление увеличивает quantity (не отклоняем, не дублируем строку)."""
    p = await product_factory("A", 100)
    await user_client.post(
        "/api/v1/cart/items",
        json={"items": [{"product_id": p["id"], "quantity": 2}]},
    )
    resp = await user_client.post(
        "/api/v1/cart/items",
        json={"items": [{"product_id": p["id"], "quantity": 3}]},
    )
    assert resp.status_code == 200
    items = resp.json()["items"]
    assert len(items) == 1
    assert items[0]["quantity"] == 5


async def test_add_nonexistent_product_returns_404(
    user_client, product_factory
):
    resp = await user_client.post(
        "/api/v1/cart/items",
        json={"items": [{"product_id": 99999, "quantity": 1}]},
    )
    assert resp.status_code == 404


async def test_add_inactive_product_returns_404(
    user_client, admin_client, product_factory
):
    p = await product_factory("A", 100)
    await admin_client.delete(f"/api/v1/products/{p['id']}")
    resp = await user_client.post(
        "/api/v1/cart/items",
        json={"items": [{"product_id": p["id"], "quantity": 1}]},
    )
    assert resp.status_code == 404


async def test_add_batch_with_one_invalid_product_rolls_back(
    user_client, product_factory
):
    """Атомарность: если один product_id невалиден — ничего не добавляется."""
    p = await product_factory("A", 100)
    resp = await user_client.post(
        "/api/v1/cart/items",
        json={
            "items": [
                {"product_id": p["id"], "quantity": 1},
                {"product_id": 99999, "quantity": 1},
            ]
        },
    )
    assert resp.status_code == 404
    cart = await user_client.get("/api/v1/cart")
    assert cart.status_code == 404  # корзина не создалась


# ---------- GET /cart/total ----------


async def test_total_empty_cart_returns_zero(user_client):
    resp = await user_client.get("/api/v1/cart/total")
    assert resp.status_code == 200
    assert resp.json() == {"total": 0}


async def test_total_counts_active_products(user_client, product_factory):
    p1 = await product_factory("A", 100)
    p2 = await product_factory("B", 250)
    await user_client.post(
        "/api/v1/cart/items",
        json={
            "items": [
                {"product_id": p1["id"], "quantity": 2},  # 200
                {"product_id": p2["id"], "quantity": 1},  # 250
            ]
        },
    )
    resp = await user_client.get("/api/v1/cart/total")
    assert resp.status_code == 200
    assert resp.json() == {"total": 450}


async def test_total_ignores_inactive_product(
    user_client, admin_client, product_factory
):
    p1 = await product_factory("A", 100)
    p2 = await product_factory("B", 250)
    await user_client.post(
        "/api/v1/cart/items",
        json={
            "items": [
                {"product_id": p1["id"], "quantity": 1},
                {"product_id": p2["id"], "quantity": 1},
            ]
        },
    )
    # Делаем B неактивным
    await admin_client.delete(f"/api/v1/products/{p2['id']}")
    resp = await user_client.get("/api/v1/cart/total")
    assert resp.status_code == 200
    assert resp.json() == {"total": 100}  # только A


# ---------- DELETE /cart/items/{id} ----------


async def test_remove_item(user_client, product_factory):
    p = await product_factory("A", 100)
    add = await user_client.post(
        "/api/v1/cart/items",
        json={"items": [{"product_id": p["id"], "quantity": 1}]},
    )
    item_id = add.json()["items"][0]["id"]
    resp = await user_client.delete(f"/api/v1/cart/items/{item_id}")
    assert resp.status_code == 204
    cart = await user_client.get("/api/v1/cart")
    assert cart.json()["items"] == []


async def test_remove_item_not_found(user_client):
    resp = await user_client.delete("/api/v1/cart/items/99999")
    assert resp.status_code == 404


async def test_remove_item_of_other_user_returns_404(
    user_client, admin_client, product_factory
):
    """Чужая позиция → 404 (не 403), не раскрываем существование."""
    p = await product_factory("A", 100)
    add = await admin_client.post(
        "/api/v1/cart/items",
        json={"items": [{"product_id": p["id"], "quantity": 1}]},
    )
    foreign_item_id = add.json()["items"][0]["id"]
    resp = await user_client.delete(f"/api/v1/cart/items/{foreign_item_id}")
    assert resp.status_code == 404


# ---------- DELETE /cart ----------


async def test_clear_cart(user_client, product_factory):
    p = await product_factory("A", 100)
    await user_client.post(
        "/api/v1/cart/items",
        json={"items": [{"product_id": p["id"], "quantity": 5}]},
    )
    resp = await user_client.delete("/api/v1/cart")
    assert resp.status_code == 204
    total = await user_client.get("/api/v1/cart/total")
    assert total.json() == {"total": 0}


async def test_clear_empty_cart_is_idempotent(user_client):
    resp = await user_client.delete("/api/v1/cart")
    assert resp.status_code == 204
