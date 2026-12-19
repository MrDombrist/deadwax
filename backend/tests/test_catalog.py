import pytest

API = "/api/v1"


async def test_catalog_lists_everything_seeded(client):
    r = await client.get(f"{API}/products", params={"size": 100})
    assert r.status_code == 200
    assert r.json()["total"] == 32  # 24 records + 8 pieces of hardware


async def test_filters_combine(client):
    r = await client.get(
        f"{API}/products", params={"kind": "record", "genre": "hip-hop", "size": 100}
    )
    items = r.json()["items"]
    assert items and all(i["kind"] == "record" for i in items)

    r = await client.get(f"{API}/products", params={"artist": "kendrick-lamar"})
    assert {i["artist"] for i in r.json()["items"]} == {"Kendrick Lamar"}

    r = await client.get(f"{API}/products", params={"kind": "record", "year_to": 1970, "size": 100})
    assert all(i["year"] <= 1970 for i in r.json()["items"])

    r = await client.get(
        f"{API}/products", params={"kind": "record", "min_grade": "NM", "size": 100}
    )
    assert all(i["grade"] in ("M", "NM") for i in r.json()["items"])


async def test_sort_by_price(client):
    r = await client.get(f"{API}/products", params={"sort": "price_asc", "size": 100})
    prices = [i["price_cents"] for i in r.json()["items"]]
    assert prices == sorted(prices)


@pytest.mark.parametrize(
    "params",
    [{"sort": "price; drop table products"}, {"size": 101}, {"page": 0}, {"kind": "spaceship"}],
)
async def test_bad_query_params_are_422(client, params):
    r = await client.get(f"{API}/products", params=params)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


async def test_product_page_has_record_details_and_rating(client):
    r = await client.get(f"{API}/products/kendrick-lamar-to-pimp-a-butterfly")
    assert r.status_code == 200
    p = r.json()
    assert p["record"]["artist"]["name"] == "Kendrick Lamar"
    assert p["record"]["year"] == 2015
    assert p["image_url"].startswith("https://coverartarchive.org/")
    assert (await client.get(f"{API}/products/no-such-thing")).status_code == 404


async def test_related_never_returns_itself(client):
    slug = "kendrick-lamar-to-pimp-a-butterfly"
    r = await client.get(f"{API}/products/{slug}/related")
    items = r.json()
    assert items and slug not in {i["slug"] for i in items}
    assert items[0]["artist"] == "Kendrick Lamar"


@pytest.mark.parametrize("q", ["kendrick", "Kendrik Lamr", "butterfly"])
async def test_search_finds_with_and_without_typos(client, q):
    r = await client.get(f"{API}/search", params={"q": q})
    assert r.status_code == 200
    assert any(h["artist"] == "Kendrick Lamar" for h in r.json())


@pytest.mark.parametrize(
    "q",
    ["' OR 1=1 --", "a & | ! :* ()", '"unclosed', "-", "%_%", "'); drop table products; --", "\\"],
)
async def test_search_survives_hostile_input(client, q):
    r = await client.get(f"{API}/search", params={"q": q})
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    assert (await client.get(f"{API}/products", params={"size": 1})).json()["total"] == 32


async def test_suggest_prefix(client):
    r = await client.get(f"{API}/search/suggest", params={"q": "illm"})
    assert any(s["label"] == "Illmatic" for s in r.json())
    r = await client.get(f"{API}/search/suggest", params={"q": "kendr"})
    assert r.json()[0] == {"type": "artist", "slug": "kendrick-lamar", "label": "Kendrick Lamar"}


async def test_genres_and_artists(client):
    genres = (await client.get(f"{API}/genres")).json()
    assert sum(g["products"] for g in genres) == 24
    r = await client.get(f"{API}/artists/nas")
    assert r.status_code == 200
    assert r.json()["records"][0]["title"] == "Illmatic"
