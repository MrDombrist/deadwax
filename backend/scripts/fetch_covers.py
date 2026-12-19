"""Resolves album covers for the demo catalog

Takes the curated list below, finds each release group in MusicBrainz and checks
that Cover Art Archive has a front image. Result goes to app/seed/records.json
Covers are not stored in the repo, the site loads them from coverartarchive.org
Already resolved albums are kept, so the script can be rerun after a network hiccup

    poetry run python scripts/fetch_covers.py
"""

import json
import time
from pathlib import Path

import httpx

OUT = Path(__file__).resolve().parents[1] / "app" / "seed" / "records.json"
UA = {"User-Agent": "deadwax-demo/0.1 (student project)"}

# artist, album, genre
ALBUMS = [
    ("Kendrick Lamar", "To Pimp a Butterfly", "hip-hop"),
    ("Kendrick Lamar", "good kid, m.A.A.d city", "hip-hop"),
    ("Kendrick Lamar", "DAMN.", "hip-hop"),
    ("Nas", "Illmatic", "hip-hop"),
    ("A Tribe Called Quest", "The Low End Theory", "hip-hop"),
    ("Madvillain", "Madvillainy", "hip-hop"),
    ("J Dilla", "Donuts", "hip-hop"),
    ("Wu-Tang Clan", "Enter the Wu-Tang (36 Chambers)", "hip-hop"),
    ("Lauryn Hill", "The Miseducation of Lauryn Hill", "hip-hop"),
    ("OutKast", "Aquemini", "hip-hop"),
    ("Tyler, the Creator", "IGOR", "hip-hop"),
    ("Mac Miller", "Swimming", "hip-hop"),
    ("Frank Ocean", "Blonde", "soul"),
    ("Erykah Badu", "Baduizm", "soul"),
    ("Marvin Gaye", "What's Going On", "soul"),
    ("Stevie Wonder", "Songs in the Key of Life", "soul"),
    ("Miles Davis", "Kind of Blue", "jazz"),
    ("John Coltrane", "A Love Supreme", "jazz"),
    ("Bill Evans Trio", "Waltz for Debby", "jazz"),
    ("Pink Floyd", "The Dark Side of the Moon", "rock"),
    ("Fleetwood Mac", "Rumours", "rock"),
    ("Radiohead", "In Rainbows", "rock"),
    ("Daft Punk", "Random Access Memories", "electronic"),
    ("Burial", "Untrue", "electronic"),
]


def call(client: httpx.Client, method: str, url: str, **kw) -> httpx.Response:
    """musicbrainz answers 503 when we are too fast, archive.org sometimes drops connection"""
    for attempt in range(6):
        try:
            r = client.request(method, url, **kw)
            if r.status_code not in (502, 503, 504):
                return r
        except httpx.TransportError:
            pass
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"gave up on {url}")


def find(client: httpx.Client, artist: str, album: str) -> dict | None:
    query = f'releasegroup:"{album}" AND artist:"{artist}" AND primarytype:album'
    r = call(
        client,
        "GET",
        "https://musicbrainz.org/ws/2/release-group/",
        params={"query": query, "fmt": "json", "limit": 5},
    )
    r.raise_for_status()
    for rg in r.json().get("release-groups", []):
        cover = f"https://coverartarchive.org/release-group/{rg['id']}/front-500"
        if call(client, "HEAD", cover, follow_redirects=True).status_code == 200:
            return {
                "mbid": rg["id"],
                "title": rg["title"],
                "artist": rg["artist-credit"][0]["name"],
                "year": int(rg.get("first-release-date", "0")[:4] or 0),
                "cover_url": cover,
            }
        time.sleep(1.1)
    return None


def main() -> None:
    done = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else []
    seen = {(d["artist"].lower(), d["query"].lower()) for d in done}
    with httpx.Client(headers=UA, timeout=20) as client:
        for artist, album, genre in ALBUMS:
            if (artist.lower(), album.lower()) in seen:
                continue
            item = find(client, artist, album)
            print(("ok   " if item else "miss ") + f"{artist} - {album}", flush=True)
            if item:
                item.update(genre=genre, query=album, artist=artist)
                done.append(item)
                OUT.parent.mkdir(parents=True, exist_ok=True)
                OUT.write_text(
                    json.dumps(done, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
            time.sleep(1.1)  # musicbrainz allows 1 request per second
    print(f"{len(done)} records -> {OUT}")


if __name__ == "__main__":
    main()
