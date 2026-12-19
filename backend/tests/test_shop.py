import asyncio
import uuid

from tests.conftest import signup

API = "/api/v1"
SHIP = {
    "name": "Mira K",
    "line1": "Hauptstrasse 1",
    "city": "Berlin",
    "zip": "10115",
    "country": "DE",
}


async def make_product(client, admin, stock: int, price: int = 5000) -> dict:
    sku = f"ACC-{uuid.uuid4().hex[:8].upper()}"
    r = await client.post(
        f"{API}/admin/products",
        headers=admin["headers"],
        json={
            "sku": sku,
            "kind": "accessory",
            "title": f"Slipmat {sku}",
            "price_cents": price,
            "stock": stock,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


async def test_cart_totals_are_counted_by_server(client, user, admin):
    p = await make_product(client, admin, stock=5, price=1999)
    r = await client.put(f"{API}/me/cart/{p['id']}", headers=user["headers"], json={"quantity": 3})
    assert r.status_code == 200
    cart = r.json()
    assert cart["count"] == 3 and cart["subtotal_cents"] == 3 * 1999

    r = await client.put(f"{API}/me/cart/{p['id']}", headers=user["headers"], json={"quantity": 6})
    assert r.status_code == 409  # only 5 in stock

    r = await client.put(
        f"{API}/me/cart/{p['id']}", headers=user["headers"], json={"quantity": 2, "price_cents": 1}
    )
    assert r.status_code == 422


async def test_checkout_takes_stock_clears_cart_and_pays(client, user, admin):
    p = await make_product(client, admin, stock=2, price=2500)
    await client.put(f"{API}/me/cart/{p['id']}", headers=user["headers"], json={"quantity": 2})
    r = await client.post(f"{API}/orders", headers=user["headers"], json={"shipping": SHIP})
    assert r.status_code == 201, r.text
    order = r.json()
    assert order["total_cents"] == 5000 and order["status"] == "pending"
    assert order["number"].startswith("DW-")

    assert (await client.get(f"{API}/me/cart", headers=user["headers"])).json()["count"] == 0
    stock = (await client.get(f"{API}/products/{p['slug']}")).json()["stock"]
    assert stock == 0

    r = await client.post(f"{API}/orders/{order['id']}/pay", headers=user["headers"])
    assert r.json()["status"] == "paid"

    r = await client.post(f"{API}/orders/{order['id']}/cancel", headers=user["headers"])
    assert r.json()["status"] == "cancelled"
    assert (await client.get(f"{API}/products/{p['slug']}")).json()[
        "stock"
    ] == 2  # back on the shelf


async def test_last_copy_goes_to_one_buyer_only(client, admin):
    p = await make_product(client, admin, stock=1)
    a, b = await signup(client, "Alice"), await signup(client, "Bob")
    for u in (a, b):
        r = await client.put(f"{API}/me/cart/{p['id']}", headers=u["headers"], json={"quantity": 1})
        assert r.status_code == 200

    results = await asyncio.gather(
        *(
            client.post(f"{API}/orders", headers=u["headers"], json={"shipping": SHIP})
            for u in (a, b)
        )
    )
    assert sorted(r.status_code for r in results) == [201, 409]


async def test_someone_elses_order_is_not_found(client, user):
    other = await signup(client, "Other")
    r = await client.post(
        f"{API}/configurator/builds",
        json={"model": "turntable", "selections": {}},
        headers=other["headers"],
    )
    code = r.json()["share_code"]
    order = (
        await client.post(
            f"{API}/orders", headers=other["headers"], json={"shipping": SHIP, "builds": [code]}
        )
    ).json()

    assert (
        await client.get(f"{API}/orders/{order['id']}", headers=user["headers"])
    ).status_code == 404
    assert (
        await client.post(f"{API}/orders/{order['id']}/pay", headers=user["headers"])
    ).status_code == 404
    # and their build can not be ordered by me
    r = await client.post(
        f"{API}/orders", headers=user["headers"], json={"shipping": SHIP, "builds": [code]}
    )
    assert r.status_code == 404


async def test_empty_checkout_and_bad_shipping(client, user):
    r = await client.post(f"{API}/orders", headers=user["headers"], json={"shipping": SHIP})
    assert r.status_code == 422
    r = await client.post(
        f"{API}/orders", headers=user["headers"], json={"shipping": {**SHIP, "country": "Germany"}}
    )
    assert r.status_code == 422


async def test_wishlist_is_idempotent(client, user):
    pid = (await client.get(f"{API}/products", params={"size": 1})).json()["items"][0]["id"]
    for _ in range(2):
        assert (
            await client.put(f"{API}/me/wishlist/{pid}", headers=user["headers"])
        ).status_code == 204
    assert len((await client.get(f"{API}/me/wishlist", headers=user["headers"])).json()) == 1
    assert (
        await client.delete(f"{API}/me/wishlist/{pid}", headers=user["headers"])
    ).status_code == 204
    assert (await client.get(f"{API}/me/wishlist", headers=user["headers"])).json() == []


async def test_reviews_one_per_person_and_only_own_edits(client, user):
    slug = "nas-illmatic"
    body = {"rating": 5, "body": "Still the best rap record ever pressed"}
    r = await client.post(f"{API}/products/{slug}/reviews", headers=user["headers"], json=body)
    assert r.status_code == 201
    review = r.json()
    assert review["verified"] is False
    assert (
        await client.post(f"{API}/products/{slug}/reviews", headers=user["headers"], json=body)
    ).status_code == 409

    stranger = await signup(client, "Stranger")
    r = await client.patch(
        f"{API}/reviews/{review['id']}", headers=stranger["headers"], json={"rating": 1}
    )
    assert r.status_code == 404
    r = await client.delete(f"{API}/reviews/{review['id']}", headers=stranger["headers"])
    assert r.status_code == 404

    r = await client.patch(
        f"{API}/reviews/{review['id']}", headers=user["headers"], json={"rating": 4}
    )
    assert r.json()["rating"] == 4
    page = (await client.get(f"{API}/products/{slug}/reviews")).json()
    assert review["id"] in {x["id"] for x in page["items"]}


async def test_review_text_is_stored_as_plain_text(client, user):
    evil = "<script>alert(1)</script> nice record"
    r = await client.post(
        f"{API}/products/miles-davis-kind-of-blue/reviews",
        headers=user["headers"],
        json={"rating": 3, "body": evil},
    )
    assert r.status_code == 201
    assert r.json()["body"] == evil  # stored as is, React escapes it on output
