from app.core.config import get_settings

API = "/api/v1"
SHIP = {"name": "Sam O", "line1": "High st 9", "city": "London", "zip": "E1 6AN", "country": "GB"}


async def test_customers_are_kept_out_of_admin(client, user):
    for path in (
        "/admin/stats",
        "/admin/products",
        "/admin/orders",
        "/admin/users",
        "/admin/audit",
    ):
        assert (await client.get(API + path, headers=user["headers"])).status_code == 403
        assert (await client.get(API + path)).status_code == 401


async def test_admin_edits_are_audited(client, admin):
    r = await client.post(
        f"{API}/admin/products",
        headers=admin["headers"],
        json={
            "sku": "ACC-BRUSH",
            "kind": "accessory",
            "title": "Carbon fibre brush",
            "price_cents": 1500,
            "stock": 10,
        },
    )
    assert r.status_code == 201
    pid = r.json()["id"]
    r = await client.patch(
        f"{API}/admin/products/{pid}", headers=admin["headers"], json={"price_cents": 1200}
    )
    assert r.json()["price_cents"] == 1200

    log = (
        await client.get(
            f"{API}/admin/audit", params={"action": "admin.product"}, headers=admin["headers"]
        )
    ).json()
    updated = next(
        e for e in log["items"] if e["action"] == "admin.product_updated" and e["entity_id"] == pid
    )
    assert updated["payload"] == {"before": {"price_cents": 1500}, "after": {"price_cents": 1200}}
    assert updated["ip"] == "127.0.0.1"

    assert (
        await client.delete(f"{API}/admin/products/{pid}", headers=admin["headers"])
    ).status_code == 204
    slug = r.json()["slug"]
    assert (await client.get(f"{API}/products/{slug}")).status_code == 404


async def test_order_status_follows_the_life_cycle(client, admin, user):
    code = (
        await client.post(
            f"{API}/configurator/builds", json={"model": "acoustic", "selections": {}}
        )
    ).json()["share_code"]
    order = (
        await client.post(
            f"{API}/orders", headers=user["headers"], json={"shipping": SHIP, "builds": [code]}
        )
    ).json()

    async def move(status):
        return await client.patch(
            f"{API}/admin/orders/{order['id']}/status",
            headers=admin["headers"],
            json={"status": status},
        )

    assert (await move("shipped")).status_code == 409  # not paid yet
    for status in ("paid", "in_production", "shipped", "delivered"):
        r = await move(status)
        assert r.status_code == 200 and r.json()["status"] == status
    assert (await move("cancelled")).status_code == 409
    # the customer can not cancel a delivered order either
    assert (
        await client.post(f"{API}/orders/{order['id']}/cancel", headers=user["headers"])
    ).status_code == 409

    stats = (await client.get(f"{API}/admin/stats", headers=admin["headers"])).json()
    assert stats["revenue_cents"] >= order["total_cents"]


async def test_admin_can_not_lock_themselves_out(client, admin):
    r = await client.patch(
        f"{API}/admin/users/{admin['id']}", headers=admin["headers"], json={"role": "customer"}
    )
    assert r.status_code == 409


async def test_security_headers(client):
    r = await client.get(f"{API}/health")
    assert r.json() == {"status": "ok", "database": True}
    h = r.headers
    assert "default-src 'none'" in h["content-security-policy"]
    assert h["x-frame-options"] == "DENY"
    assert h["x-content-type-options"] == "nosniff"
    assert h["x-request-id"]


async def test_errors_have_one_shape_and_no_stack(client):
    r = await client.get(f"{API}/products/nope")
    err = r.json()["error"]
    assert set(err) == {"code", "message", "request_id"}
    assert "Traceback" not in r.text


async def test_huge_body_is_refused(client):
    big = "x" * (get_settings().max_body_bytes + 10)
    r = await client.post(
        f"{API}/auth/login", content=big, headers={"content-type": "application/json"}
    )
    assert r.status_code == 413


async def test_auth_routes_are_rate_limited(client):
    limit = get_settings().auth_rate_limit_per_min
    codes = [
        (
            await client.post(
                f"{API}/auth/login", json={"email": "x@example.com", "password": "nope"}
            )
        ).status_code
        for _ in range(limit + 1)
    ]
    assert codes[:limit] == [401] * limit
    assert codes[-1] == 429
