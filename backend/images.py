"""Perceptual hashes of product photos: extra evidence for matching.

Both shops usually show the manufacturer's pack shot, so two photos of the same product
have almost the same perceptual hash (pHash). The hash is only used when the name-based
checks already agree on type, size and brand (see matching.compare)."""
import io, time

import requests
from PIL import Image
import imagehash


def phash_of(url: str, session: requests.Session):
    r = session.get(url, timeout=20)
    r.raise_for_status()
    img = Image.open(io.BytesIO(r.content)).convert("RGBA")
    bg = Image.new("RGBA", img.size, (255, 255, 255, 255))   # transparent PNG -> white, like on the shop page
    flat = Image.alpha_composite(bg, img).convert("RGB")
    # pHash sees only shapes in grey; same-brand cartons share a layout and differ by colour,
    # so the pack's main colour (average of the non-white pixels) is stored next to it.
    px = [p for p in flat.resize((64, 64)).getdata() if sum(p) < 720]
    avg = tuple(sum(c[i] for c in px) // len(px) for i in range(3)) if px else (255, 255, 255)
    return f"{imagehash.phash(flat.convert('L'))}{avg[0]:02x}{avg[1]:02x}{avg[2]:02x}"


COLOUR_LIMIT = 40   # RGB distance above which two packs are "different colour"


def distance(h1: str, h2: str):
    """pHash distance (0..64); 64 if the main colours clearly differ."""
    if not h1 or not h2:
        return None
    d = imagehash.hex_to_hash(h1[:16]) - imagehash.hex_to_hash(h2[:16])
    if len(h1) >= 22 and len(h2) >= 22:
        c1 = [int(h1[16 + i:18 + i], 16) for i in (0, 2, 4)]
        c2 = [int(h2[16 + i:18 + i], 16) for i in (0, 2, 4)]
        if sum((a - b) ** 2 for a, b in zip(c1, c2)) ** 0.5 > COLOUR_LIMIT:
            return 64
    return d


def hash_missing(conn, pause=0.3) -> int:
    """Download each photo once and store its hash."""
    s = requests.Session(); s.headers["user-agent"] = "Mozilla/5.0"
    done = 0
    with conn.cursor() as cur:
        cur.execute("SELECT id, image_url FROM shop_items WHERE image_url IS NOT NULL AND image_hash IS NULL")
        for row in cur.fetchall():
            try:
                cur.execute("UPDATE shop_items SET image_hash=%s WHERE id=%s", (phash_of(row["image_url"], s), row["id"]))
                done += 1
            except Exception as e:
                print(f"WARN photo {row['id']}: {e}")
            time.sleep(pause)
    conn.commit()
    return done
