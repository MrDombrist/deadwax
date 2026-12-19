import json
from pathlib import Path

from tests.conftest import signup

API = "/api/v1"
CATALOG = json.loads(
    (Path(__file__).parents[1] / "app/seed/configurator.json").read_text(encoding="utf-8")
)
SHIP = {"name": "Theo B", "line1": "Main st 5", "city": "Paris", "zip": "75001", "country": "FR"}


def expected_default_price(code: str) -> int:
    m = next(x for x in CATALOG["models"] if x["code"] == code)
    price = m["base_price_cents"]
    for g in m["groups"]:
        price += next((o for o in g["options"] if o.get("is_default")), g["options"][0])[
            "price_delta_cents"
        ]
    return price


async def test_models_and_details(client):
    models = (await client.get(f"{API}/configurator/models")).json()
    assert {m["code"] for m in models} == {"electric", "acoustic", "turntable"}
    m = (await client.get(f"{API}/configurator/models/electric")).json()
    assert [g["code"] for g in m["groups"]][:2] == ["body", "wood"]
    assert any(r["kind"] == "requires" for r in m["rules"])


async def test_quote_matches_the_catalog(client):
    for code in ("electric", "acoustic", "turntable"):
        r = await client.post(f"{API}/configurator/quote", json={"model": code, "selections": {}})
        q = r.json()
        assert q["valid"] and q["price_cents"] == expected_default_price(code)


async def test_rules_are_enforced_on_the_server(client):
    r = await client.post(
        f"{API}/configurator/quote",
        json={
            "model": "electric",
            "selections": {"body": "offset", "pickups": "hh", "bridge": "fixed"},
        },
    )
    q = r.json()
    assert q["valid"] is False and q["problems"]

    r = await client.post(
        f"{API}/configurator/builds",
        json={"model": "electric", "selections": {"body": "offset", "pickups": "hh"}},
    )
    assert r.status_code == 422


async def test_client_can_not_set_the_price(client):
    r = await client.post(
        f"{API}/configurator/quote", json={"model": "electric", "selections": {}, "price_cents": 1}
    )
    assert r.status_code == 422
    r = await client.post(
        f"{API}/configurator/quote", json={"model": "electric", "selections": {"body": "<b>x</b>"}}
    )
    assert r.status_code == 422


async def test_unknown_option_is_a_problem_not_a_crash(client):
    r = await client.post(
        f"{API}/configurator/quote", json={"model": "turntable", "selections": {"drive": "magic"}}
    )
    assert r.status_code == 200 and not r.json()["valid"]
    r = await client.post(
        f"{API}/configurator/quote", json={"model": "spaceship", "selections": {}}
    )
    assert r.status_code == 404


async def test_share_claim_and_order_a_build(client):
    sel = {
        "body": "offset",
        "wood": "solid",
        "finish": "pelham-blue",
        "pickups": "sss",
        "bridge": "tremolo",
        "hardware": "gold",
    }
    r = await client.post(
        f"{API}/configurator/builds", json={"model": "electric", "selections": sel, "title": "Surf"}
    )
    assert r.status_code == 201
    build = r.json()
    quoted = (
        await client.post(
            f"{API}/configurator/quote", json={"model": "electric", "selections": sel}
        )
    ).json()
    assert build["price_cents"] == quoted["price_cents"] and build["still_buildable"]

    shared = (await client.get(f"{API}/configurator/builds/{build['share_code']}")).json()
    assert shared["selections"] == sel and "user" not in json.dumps(shared)

    owner = await signup(client, "Owner")
    r = await client.post(
        f"{API}/configurator/builds/{build['share_code']}/claim", headers=owner["headers"]
    )
    assert r.status_code == 200
    mine = (await client.get(f"{API}/configurator/me/builds", headers=owner["headers"])).json()
    assert [b["share_code"] for b in mine] == [build["share_code"]]

    thief = await signup(client, "Thief")
    r = await client.post(
        f"{API}/configurator/builds/{build['share_code']}/claim", headers=thief["headers"]
    )
    assert r.status_code == 404

    r = await client.post(
        f"{API}/orders",
        headers=owner["headers"],
        json={"shipping": SHIP, "builds": [build["share_code"]]},
    )
    assert r.status_code == 201
    order = r.json()
    assert order["total_cents"] == quoted["price_cents"]
    assert order["items"][0]["build_code"] == build["share_code"]
    assert "Surf" in order["items"][0]["title"]

    # ordered builds stay for the record
    r = await client.delete(
        f"{API}/configurator/builds/{build['share_code']}", headers=owner["headers"]
    )
    assert r.status_code == 409


async def test_bad_share_codes(client):
    assert (await client.get(f"{API}/configurator/builds/zzzzzzzz")).status_code == 404
    assert (await client.get(f"{API}/configurator/builds/..%2F..%2Fetc")).status_code in (404, 422)
