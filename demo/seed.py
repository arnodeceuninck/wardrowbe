"""Add sample items to the demo account, unless it already has some."""

from io import BytesIO

import httpx
from PIL import Image, ImageDraw

API = "http://backend:8000/api/v1"
EMAIL = "demo@example.com"

TOP = [(150, 90), (250, 90), (350, 150), (315, 215), (275, 190), (275, 360), (125, 360), (125, 190), (85, 215), (50, 150)]  # fmt: skip
LONG = [(150, 70), (250, 70), (320, 110), (355, 320), (310, 330), (278, 180), (285, 370), (115, 370), (122, 180), (90, 330), (45, 320), (80, 110)]  # fmt: skip
PANTS = [(130, 50), (270, 50), (295, 365), (220, 365), (200, 150), (180, 365), (105, 365)]
SHORTS = [(120, 110), (280, 110), (310, 285), (212, 285), (200, 200), (188, 285), (90, 285)]
SHOE = [(70, 180), (160, 180), (215, 235), (320, 255), (340, 300), (70, 300)]
HAT = [(120, 220), (140, 130), (260, 130), (280, 220), (350, 240), (350, 262), (50, 262), (50, 240)]

ITEMS = [
    ("White T-shirt", "t-shirt", "white", (226, 226, 220), TOP, "Bedroom closet"),
    ("Navy Oxford shirt", "shirt", "navy", (34, 48, 92), LONG, "Bedroom closet"),
    ("Dark jeans", "jeans", "blue", (52, 74, 110), PANTS, "Bedroom closet"),
    ("Wool jumper", "sweater", "burgundy", (118, 32, 48), LONG, "Winter box"),
    ("Winter coat", "coat", "black", (38, 38, 42), LONG, "Winter box"),
    ("Beanie", "hat", "gray", (128, 128, 132), HAT, "Winter box"),
    ("Linen shorts", "shorts", "beige", (214, 194, 160), SHORTS, "Summer box, storage room"),
    ("Running shoes", "sneakers", "red", (196, 58, 48), SHOE, None),
    ("Green polo", "polo", "green", (48, 112, 72), TOP, None),
    ("Chinos", "pants", "tan", (186, 150, 104), PANTS, None),
]


def photo(shape: list[tuple[int, int]], color: tuple[int, int, int], scale: float) -> bytes:
    image = Image.new("RGB", (800, 800), (255, 255, 255))
    outline = tuple(int(c * 0.6) for c in color)
    points = [(400 + (x - 200) * scale, 400 + (y - 200) * scale) for x, y in shape]
    ImageDraw.Draw(image).polygon(points, fill=color, outline=outline, width=6)
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=92)
    return buffer.getvalue()


with httpx.Client(base_url=API, timeout=30) as client:
    login = client.post(
        "/auth/sync",
        # The id the web app's dev login derives from this address.
        json={"external_id": "demo-example-com", "email": EMAIL, "display_name": "Demo"},
    )
    login.raise_for_status()
    client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
    client.post("/users/me/onboarding/complete").raise_for_status()

    if client.get("/items").raise_for_status().json()["total"]:
        print("The demo account already has items, nothing to add.")
        raise SystemExit

    for index, (name, kind, color_name, color, shape, location) in enumerate(ITEMS):
        # Each in its own size, so the duplicate check does not take two shirts for one.
        image = photo(shape, color, scale=2.1 - index * 0.07)
        data = {"name": name, "type": kind, "primary_color": color_name, "colors": color_name}
        if location:
            data["storage_location"] = location
        client.post(
            "/items", data=data, files={"image": (f"{name}.jpg", image, "image/jpeg")}
        ).raise_for_status()
    print(f"Added sample items for {EMAIL}.")
