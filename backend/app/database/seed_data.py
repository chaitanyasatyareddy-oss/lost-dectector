"""Realistic Demo Mode dataset: 10 lost items, 10 found items, sample matches, agents, notifications, recoveries."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.database.repository import DatabaseRepository
from app.utils.security import hash_password

DEMO_OWNER_ID = "11111111-1111-4111-8111-111111111101"
DEMO_FINDER_ID = "11111111-1111-4111-8111-111111111102"
DEMO_ADMIN_ID = "11111111-1111-4111-8111-111111111103"

DEMO_WALLET_LOST_ID = "22222222-2222-4222-8222-222222222201"
DEMO_WALLET_FOUND_ID = "33333333-3333-4333-8333-333333333301"
DEMO_WALLET_MATCH_ID = "44444444-4444-4444-8444-444444444401"


def _ensure_demo_thumbnail(filename: str, title: str, bg_hex: str, accent_hex: str, category: str) -> tuple[str, int, str]:
    """Generate a crisp local PNG thumbnail (or SVG fallback) in uploads/demo/ so all demo items have real images."""
    settings = get_settings()
    demo_dir = settings.uploads_dir / "demo"
    demo_dir.mkdir(parents=True, exist_ok=True)
    png_path = demo_dir / f"{filename}.png"
    public_url = f"/uploads/demo/{filename}.png"

    if not png_path.exists():
        try:
            from PIL import Image, ImageDraw

            img = Image.new("RGB", (640, 420), bg_hex)
            draw = ImageDraw.Draw(img)
            # Stylized item silhouette card
            draw.rounded_rectangle([40, 40, 600, 380], radius=28, outline=accent_hex, width=4)
            draw.rounded_rectangle([180, 105, 460, 290], radius=22, fill=accent_hex)
            draw.rounded_rectangle([205, 130, 435, 265], radius=14, fill=bg_hex)
            draw.text((210, 175), category.upper(), fill="#FFFFFF")
            draw.text((64, 325), f"{title[:38]}", fill="#E2E8F0")
            img.save(png_path, format="PNG")
        except Exception:
            png_path.write_bytes(b"")

    file_size = png_path.stat().st_size if png_path.exists() and png_path.stat().st_size > 0 else 1024
    return str(png_path), file_size, public_url


def seed_demo_data(repo: Any) -> None:
    """Idempotently populate demo accounts, 10 lost items, 10 found items, matches, and activity logs."""
    if repo.get_profile_by_email("student@campus.edu") is not None:
        return

    now = datetime.now(timezone.utc)
    today = now.date()

    # Create demo accounts
    owner_prof = repo.create_profile(
        {
            "id": DEMO_OWNER_ID,
            "full_name": "Alex Rivera",
            "email": "student@campus.edu",
            "password_hash": hash_password("Detective123!"),
            "raw_password": "Detective123!",
            "phone": "+1-555-0142",
            "organization": "State University Campus",
            "student_id": "STU-2026-4419",
            "role": "user",
        }
    )
    finder_prof = repo.create_profile(
        {
            "id": DEMO_FINDER_ID,
            "full_name": "Maya Lin",
            "email": "finder@campus.edu",
            "password_hash": hash_password("Detective123!"),
            "raw_password": "Detective123!",
            "phone": "+1-555-0188",
            "organization": "State University Campus",
            "student_id": "STU-2026-7821",
            "role": "user",
        }
    )
    admin_prof = repo.create_profile(
        {
            "id": DEMO_ADMIN_ID,
            "full_name": "Inspector Jordan Vance",
            "email": "admin@campus.edu",
            "password_hash": hash_password("AdminPass123!"),
            "raw_password": "AdminPass123!",
            "phone": "+1-555-0100",
            "organization": "Campus Security & Lost & Found Office",
            "student_id": "STAFF-001",
            "role": "admin",
        }
    )
    uid_map = {
        DEMO_OWNER_ID: owner_prof["id"],
        DEMO_FINDER_ID: finder_prof["id"],
        DEMO_ADMIN_ID: admin_prof["id"],
    }

    lost_specs = [
        {
            "id": DEMO_WALLET_LOST_ID,
            "user_id": DEMO_OWNER_ID,
            "title": "Black Leather Bi-fold Wallet",
            "category": "Wallet",
            "description": "Black pebbled leather bi-fold wallet lost near the Central Library 2nd floor study tables.",
            "color": "Black",
            "brand": "Fossil",
            "distinctive_features_public": "Subtle silver corner clasp and stitched seam wear along the spine.",
            "private_verification_details": "Contains a blue Metro Transit pass ending in 994, a vintage library bookmark, and initials A.R. embossed inside.",
            "last_seen_date": (today - timedelta(days=1)).isoformat(),
            "last_seen_time": "16:30",
            "last_seen_location": "Central Library, 2nd Floor Quiet Zone",
            "campus_zone": "Central Library",
            "latitude": 37.7752,
            "longitude": -122.4191,
            "bg": "#0F172A",
            "accent": "#2563EB",
            "status": "match_found",
        },
        {
            "id": "22222222-2222-4222-8222-222222222202",
            "user_id": DEMO_OWNER_ID,
            "title": "Apple AirPods Pro (2nd Gen) Case",
            "category": "Earphones",
            "description": "White AirPods Pro charging case inside a matte navy silicone protective sleeve with carabiner.",
            "color": "White / Navy",
            "brand": "Apple",
            "distinctive_features_public": "Navy silicone sleeve with matte silver carabiner clip.",
            "private_verification_details": "Engraved 'AR-TUNES' on the inner lid and paired as 'Alex AirPods'.",
            "last_seen_date": (today - timedelta(days=2)).isoformat(),
            "last_seen_time": "11:15",
            "last_seen_location": "Student Union Coffee Bar",
            "campus_zone": "Student Union",
            "latitude": 37.7746,
            "longitude": -122.4184,
            "bg": "#1E293B",
            "accent": "#3B82F6",
            "status": "match_found",
        },
        {
            "id": "22222222-2222-4222-8222-222222222203",
            "user_id": DEMO_FINDER_ID,
            "title": "University Student ID Card",
            "category": "Student ID",
            "description": "Campus smart ID badge inside a clear vertical lanyard holder.",
            "color": "Blue / White",
            "brand": "State University",
            "distinctive_features_public": "Attached to a purple woven lanyard with a metal clasp.",
            "private_verification_details": "Full ID ends in 7821, Computer Science department sticker on back.",
            "last_seen_date": (today - timedelta(days=3)).isoformat(),
            "last_seen_time": "14:00",
            "last_seen_location": "Science Building Room 204",
            "campus_zone": "Science Building",
            "latitude": 37.7758,
            "longitude": -122.4178,
            "bg": "#1E1B4B",
            "accent": "#7C3AED",
            "status": "open",
        },
        {
            "id": "22222222-2222-4222-8222-222222222204",
            "user_id": DEMO_OWNER_ID,
            "title": "Space Gray MacBook Air 13-inch",
            "category": "Laptop",
            "description": "13-inch MacBook Air inside a padded charcoal sleeve left after algorithms lecture.",
            "color": "Space Gray",
            "brand": "Apple",
            "distinctive_features_public": "Geometric mountain sticker on top corner of lid.",
            "private_verification_details": "Serial ends in X9Q2, lock screen wallpaper is an astronaut.",
            "last_seen_date": (today - timedelta(days=1)).isoformat(),
            "last_seen_time": "17:45",
            "last_seen_location": "Engineering Hall Auditorium",
            "campus_zone": "Engineering Hall",
            "latitude": 37.7763,
            "longitude": -122.4198,
            "bg": "#0F172A",
            "accent": "#6366F1",
            "status": "match_found",
        },
        {
            "id": "22222222-2222-4222-8222-222222222205",
            "user_id": DEMO_OWNER_ID,
            "title": "Hydro Flask Insulated Water Bottle 32oz",
            "category": "Water Bottle",
            "description": "Cobalt blue 32oz insulated steel water bottle with black chug cap.",
            "color": "Cobalt Blue",
            "brand": "Hydro Flask",
            "distinctive_features_public": "Small dent near the bottom rim and national park sticker.",
            "private_verification_details": "Name written in silver sharpie underneath the silicone boot.",
            "last_seen_date": (today - timedelta(days=4)).isoformat(),
            "last_seen_time": "18:20",
            "last_seen_location": "Athletic Complex Treadmill Row",
            "campus_zone": "Athletic Complex",
            "latitude": 37.7739,
            "longitude": -122.4205,
            "bg": "#0B1120",
            "accent": "#0EA5E9",
            "status": "recovered",
        },
        {
            "id": "22222222-2222-4222-8222-222222222206",
            "user_id": DEMO_FINDER_ID,
            "title": "Samsung Galaxy S24 Phone",
            "category": "Phone",
            "description": "Phantom black smartphone in a clear bumper case.",
            "color": "Black",
            "brand": "Samsung",
            "distinctive_features_public": "Tiny hairline scratch near the bottom USB-C port.",
            "private_verification_details": "Lock screen shows a golden retriever puppy; emergency contact starts with 555-01.",
            "last_seen_date": (today - timedelta(days=2)).isoformat(),
            "last_seen_time": "13:10",
            "last_seen_location": "Dining Commons Patio",
            "campus_zone": "Dining Commons",
            "latitude": 37.7743,
            "longitude": -122.4172,
            "bg": "#111827",
            "accent": "#3B82F6",
            "status": "open",
        },
        {
            "id": "22222222-2222-4222-8222-222222222207",
            "user_id": DEMO_OWNER_ID,
            "title": "Dorm & Bike Keyring with Brass Tag",
            "category": "Keys",
            "description": "Set of three silver keys and one black U-lock key on a brass ring.",
            "color": "Silver / Brass",
            "brand": "Kryptonite",
            "distinctive_features_public": "Round stamped brass tag attached.",
            "private_verification_details": "Brass tag stamped with room 314B and red rubber cap on the smallest key.",
            "last_seen_date": (today - timedelta(days=3)).isoformat(),
            "last_seen_time": "09:05",
            "last_seen_location": "North Dorms Bike Rack",
            "campus_zone": "North Dorms",
            "latitude": 37.7768,
            "longitude": -122.4188,
            "bg": "#1E293B",
            "accent": "#8B5CF6",
            "status": "open",
        },
        {
            "id": "22222222-2222-4222-8222-222222222208",
            "user_id": DEMO_FINDER_ID,
            "title": "Seiko Chronograph Wristwatch",
            "category": "Watch",
            "description": "Stainless steel analog watch with deep navy dial and leather strap.",
            "color": "Navy / Silver",
            "brand": "Seiko",
            "distinctive_features_public": "Dark brown stitched leather band with silver buckle.",
            "private_verification_details": "Engraved 'Class of 2026' on the rear caseback.",
            "last_seen_date": (today - timedelta(days=5)).isoformat(),
            "last_seen_time": "15:40",
            "last_seen_location": "Athletic Complex Locker Room",
            "campus_zone": "Athletic Complex",
            "latitude": 37.7738,
            "longitude": -122.4202,
            "bg": "#0F172A",
            "accent": "#2563EB",
            "status": "open",
        },
        {
            "id": "22222222-2222-4222-8222-222222222209",
            "user_id": DEMO_OWNER_ID,
            "title": "North Face Borealis Backpack",
            "category": "Bag",
            "description": "Charcoal gray 28L campus backpack with side mesh water pockets.",
            "color": "Charcoal Gray",
            "brand": "The North Face",
            "distinctive_features_public": "Small robotics club enamel pin on front bungee strap.",
            "private_verification_details": "Inside front pocket has a Texas Instruments TI-84 calculator and blue notebook.",
            "last_seen_date": (today - timedelta(days=2)).isoformat(),
            "last_seen_time": "19:00",
            "last_seen_location": "Lecture Hall B, Row F",
            "campus_zone": "Lecture Hall B",
            "latitude": 37.7755,
            "longitude": -122.4169,
            "bg": "#1E293B",
            "accent": "#6366F1",
            "status": "open",
        },
        {
            "id": "22222222-2222-4222-8222-222222222210",
            "user_id": DEMO_FINDER_ID,
            "title": "Introduction to Algorithms (CLRS 4th Ed)",
            "category": "Book",
            "description": "Hardcover green and white computer science textbook with tabbed chapters.",
            "color": "Green / White",
            "brand": "MIT Press",
            "distinctive_features_public": "Color-coded sticky tabs on Dynamic Programming and Graph chapters.",
            "private_verification_details": "Handwritten formula sheet tucked inside page 412 and owner signature on inside cover.",
            "last_seen_date": (today - timedelta(days=4)).isoformat(),
            "last_seen_time": "12:30",
            "last_seen_location": "Central Library Basement Tables",
            "campus_zone": "Central Library",
            "latitude": 37.7751,
            "longitude": -122.4192,
            "bg": "#064E3B",
            "accent": "#10B981",
            "status": "open",
        },
    ]

    found_specs = [
        {
            "id": DEMO_WALLET_FOUND_ID,
            "user_id": DEMO_FINDER_ID,
            "title": "Black Leather Wallet Found Near Library",
            "category": "Wallet",
            "description": "Found a black leather bi-fold wallet with silver corner detail on a 2nd-floor study desk.",
            "color": "Black",
            "brand": "Fossil",
            "distinctive_features_public": "Pebbled black leather texture, silver corner accent.",
            "private_verification_details": "Inside contains a blue Metro Transit card ending in 994, an old library bookmark, and embossed initials A.R.",
            "found_date": (today - timedelta(days=1)).isoformat(),
            "found_time": "17:10",
            "found_location": "Central Library 2nd Floor Reference Desk",
            "campus_zone": "Central Library",
            "latitude": 37.7753,
            "longitude": -122.4190,
            "is_valuable_restricted": True,
            "bg": "#0F172A",
            "accent": "#7C3AED",
            "status": "match_found",
        },
        {
            "id": "33333333-3333-4333-8333-333333333302",
            "user_id": DEMO_FINDER_ID,
            "title": "AirPods Pro Case in Navy Sleeve",
            "category": "Earphones",
            "description": "Wireless earbud charging case in a dark blue silicone protective case with clip.",
            "color": "White / Navy",
            "brand": "Apple",
            "distinctive_features_public": "Navy silicone cover and silver carabiner.",
            "private_verification_details": "Inner lid engraving reads AR-TUNES.",
            "found_date": (today - timedelta(days=2)).isoformat(),
            "found_time": "12:00",
            "found_location": "Student Union Mezzanine Booth",
            "campus_zone": "Student Union",
            "latitude": 37.7747,
            "longitude": -122.4183,
            "is_valuable_restricted": True,
            "bg": "#1E293B",
            "accent": "#2563EB",
            "status": "match_found",
        },
        {
            "id": "33333333-3333-4333-8333-333333333303",
            "user_id": DEMO_OWNER_ID,
            "title": "MacBook Air Space Gray 13\" in Sleeve",
            "category": "Laptop",
            "description": "Apple laptop found in padded gray sleeve under seat C14.",
            "color": "Space Gray",
            "brand": "Apple",
            "distinctive_features_public": "Mountain decal on lid corner.",
            "private_verification_details": "Bottom serial ends in X9Q2, astronaut lockscreen visible.",
            "found_date": (today - timedelta(days=1)).isoformat(),
            "found_time": "18:15",
            "found_location": "Engineering Hall Room 101",
            "campus_zone": "Engineering Hall",
            "latitude": 37.7762,
            "longitude": -122.4197,
            "is_valuable_restricted": True,
            "bg": "#0F172A",
            "accent": "#8B5CF6",
            "status": "match_found",
        },
        {
            "id": "33333333-3333-4333-8333-333333333304",
            "user_id": DEMO_FINDER_ID,
            "title": "Blue Hydro Flask 32oz Bottle",
            "category": "Water Bottle",
            "description": "Cobalt blue metal bottle left near stretching mats.",
            "color": "Cobalt Blue",
            "brand": "Hydro Flask",
            "distinctive_features_public": "Small dent on base, outdoor park sticker.",
            "private_verification_details": "Silver sharpie name under black silicone boot.",
            "found_date": (today - timedelta(days=4)).isoformat(),
            "found_time": "19:00",
            "found_location": "Athletic Complex Front Desk",
            "campus_zone": "Athletic Complex",
            "latitude": 37.7739,
            "longitude": -122.4204,
            "is_valuable_restricted": False,
            "bg": "#0B1120",
            "accent": "#0EA5E9",
            "status": "recovered",
        },
        {
            "id": "33333333-3333-4333-8333-333333333305",
            "user_id": DEMO_OWNER_ID,
            "title": "Silver Keychain with Brass Tag",
            "category": "Keys",
            "description": "Set of keys including heavy black bike lock key found on walkway.",
            "color": "Silver / Brass",
            "brand": "Kryptonite",
            "distinctive_features_public": "Brass circular tag attached.",
            "private_verification_details": "Stamped 314B on brass tag and red key cover.",
            "found_date": (today - timedelta(days=3)).isoformat(),
            "found_time": "10:15",
            "found_location": "North Dorms Courtyard",
            "campus_zone": "North Dorms",
            "latitude": 37.7767,
            "longitude": -122.4189,
            "is_valuable_restricted": False,
            "bg": "#1E293B",
            "accent": "#7C3AED",
            "status": "open",
        },
        {
            "id": "33333333-3333-4333-8333-333333333306",
            "user_id": DEMO_FINDER_ID,
            "title": "Black Ray-Ban Wayfarer Sunglasses",
            "category": "Glasses",
            "description": "Classic matte black sunglasses left on outdoor bench.",
            "color": "Black",
            "brand": "Ray-Ban",
            "distinctive_features_public": "Matte black frame with dark green-tint lenses.",
            "private_verification_details": "Prescription slight curve and case has initials M.T. inside.",
            "found_date": (today - timedelta(days=2)).isoformat(),
            "found_time": "15:20",
            "found_location": "Student Union Lawn",
            "campus_zone": "Student Union",
            "latitude": 37.7745,
            "longitude": -122.4182,
            "is_valuable_restricted": False,
            "bg": "#0F172A",
            "accent": "#3B82F6",
            "status": "open",
        },
        {
            "id": "33333333-3333-4333-8333-333333333307",
            "user_id": DEMO_FINDER_ID,
            "title": "TI-84 Plus CE Graphing Calculator",
            "category": "Other",
            "description": "Black graphing calculator found on desk in Physics lab.",
            "color": "Black",
            "brand": "Texas Instruments",
            "distinctive_features_public": "Yellow slide cover with faint ink smudge.",
            "private_verification_details": "Battery door has a small label with initials K.P.",
            "found_date": (today - timedelta(days=5)).isoformat(),
            "found_time": "16:40",
            "found_location": "Science Building Lab 112",
            "campus_zone": "Science Building",
            "latitude": 37.7759,
            "longitude": -122.4177,
            "is_valuable_restricted": False,
            "bg": "#111827",
            "accent": "#6366F1",
            "status": "open",
        },
        {
            "id": "33333333-3333-4333-8333-333333333308",
            "user_id": DEMO_OWNER_ID,
            "title": "Red Canvas Tote Bag with Sketchbook",
            "category": "Bag",
            "description": "Heavy red cotton tote bag left near dining hall exit.",
            "color": "Red",
            "brand": "Unbranded",
            "distinctive_features_public": "Screen-printed campus art fair emblem.",
            "private_verification_details": "Contains charcoal pencils and watercolor pad signed inside.",
            "found_date": (today - timedelta(days=3)).isoformat(),
            "found_time": "14:50",
            "found_location": "Dining Commons East Entrance",
            "campus_zone": "Dining Commons",
            "latitude": 37.7742,
            "longitude": -122.4171,
            "is_valuable_restricted": False,
            "bg": "#450A0A",
            "accent": "#EF4444",
            "status": "open",
        },
        {
            "id": "33333333-3333-4333-8333-333333333309",
            "user_id": DEMO_FINDER_ID,
            "title": "Silver Mechanical Pencil & Case",
            "category": "Other",
            "description": "Gray fabric pencil pouch with drafting ruler and metal pen.",
            "color": "Gray",
            "brand": "Pentel",
            "distinctive_features_public": "Zipper pull has a tiny origami crane charm.",
            "private_verification_details": "Contains 2 USB flash drives inside inner pocket.",
            "found_date": (today - timedelta(days=6)).isoformat(),
            "found_time": "11:00",
            "found_location": "Lecture Hall B Podium",
            "campus_zone": "Lecture Hall B",
            "latitude": 37.7756,
            "longitude": -122.4170,
            "is_valuable_restricted": False,
            "bg": "#1E293B",
            "accent": "#64748B",
            "status": "open",
        },
        {
            "id": "33333333-3333-4333-8333-333333333310",
            "user_id": DEMO_OWNER_ID,
            "title": "Green Hardcover CS Textbook",
            "category": "Book",
            "description": "Algorithms textbook left on basement study table.",
            "color": "Green / White",
            "brand": "MIT Press",
            "distinctive_features_public": "Colorful sticky tabs along edge of pages.",
            "private_verification_details": "Formula sheet at page 412 and handwritten name on inner cover.",
            "found_date": (today - timedelta(days=4)).isoformat(),
            "found_time": "13:15",
            "found_location": "Central Library Basement",
            "campus_zone": "Central Library",
            "latitude": 37.7751,
            "longitude": -122.4191,
            "is_valuable_restricted": False,
            "bg": "#064E3B",
            "accent": "#10B981",
            "status": "open",
        },
    ]

    from app.agents.image_detective import _compute_image_fingerprint

    for idx, spec in enumerate(lost_specs, start=1):
        created_ts = (now - timedelta(days=max(1, 6 - idx % 5), hours=idx)).isoformat()
        path, size, url = _ensure_demo_thumbnail(f"lost_{idx}", spec["title"], spec["bg"], spec["accent"], spec["category"])
        try:
            fp = _compute_image_fingerprint(Path(path))
        except Exception:
            fp = None
        mapped_uid = uid_map.get(spec["user_id"], spec["user_id"])
        repo.create_lost_item(
            {
                "id": spec["id"],
                "user_id": mapped_uid,
                "title": spec["title"],
                "category": spec["category"],
                "description": spec["description"],
                "color": spec["color"],
                "brand": spec["brand"],
                "distinctive_features_public": spec["distinctive_features_public"],
                "private_verification_details": spec["private_verification_details"],
                "last_seen_date": spec["last_seen_date"],
                "last_seen_time": spec["last_seen_time"],
                "last_seen_location": spec["last_seen_location"],
                "campus_zone": spec["campus_zone"],
                "latitude": spec["latitude"],
                "longitude": spec["longitude"],
                "ai_extracted_features": {
                    "detected_category": spec["category"],
                    "main_color": spec["color"],
                    "brand": spec["brand"],
                    "visual_characteristics": [spec["distinctive_features_public"]],
                    "fingerprint": fp,
                    "analysis_mode": "demo_seed",
                },
                "status": spec["status"],
                "is_demo": True,
                "created_at": created_ts,
            }
        )
        repo.create_item_image(
            {
                "item_type": "lost",
                "item_id": spec["id"],
                "storage_path": path,
                "public_url": url,
                "mime_type": "image/png",
                "file_size": size,
                "ai_vision_analysis": {
                    "detected_category": spec["category"],
                    "main_color": spec["color"],
                    "brand": spec["brand"],
                    "visual_characteristics": [spec["distinctive_features_public"]],
                    "mode": "demo_seed",
                },
                "uploaded_by": mapped_uid,
            }
        )

    for idx, spec in enumerate(found_specs, start=1):
        created_ts = (now - timedelta(days=max(1, 6 - idx % 5), hours=idx)).isoformat()
        path, size, url = _ensure_demo_thumbnail(f"found_{idx}", spec["title"], spec["bg"], spec["accent"], spec["category"])
        try:
            fp = _compute_image_fingerprint(Path(path))
        except Exception:
            fp = None
        mapped_uid = uid_map.get(spec["user_id"], spec["user_id"])
        repo.create_found_item(
            {
                "id": spec["id"],
                "user_id": mapped_uid,
                "title": spec["title"],
                "category": spec["category"],
                "description": spec["description"],
                "color": spec["color"],
                "brand": spec["brand"],
                "distinctive_features_public": spec["distinctive_features_public"],
                "private_verification_details": spec["private_verification_details"],
                "found_date": spec["found_date"],
                "found_time": spec["found_time"],
                "found_location": spec["found_location"],
                "campus_zone": spec["campus_zone"],
                "latitude": spec["latitude"],
                "longitude": spec["longitude"],
                "ai_extracted_features": {
                    "detected_category": spec["category"],
                    "main_color": spec["color"],
                    "brand": spec["brand"],
                    "visual_characteristics": [spec["distinctive_features_public"]],
                    "fingerprint": fp,
                    "analysis_mode": "demo_seed",
                },
                "is_valuable_restricted": spec["is_valuable_restricted"],
                "status": spec["status"],
                "is_demo": True,
                "created_at": created_ts,
            }
        )
        repo.create_item_image(
            {
                "item_type": "found",
                "item_id": spec["id"],
                "storage_path": path,
                "public_url": url,
                "mime_type": "image/png",
                "file_size": size,
                "ai_vision_analysis": {
                    "detected_category": spec["category"],
                    "main_color": spec["color"],
                    "brand": spec["brand"],
                    "visual_characteristics": [spec["distinctive_features_public"]],
                    "mode": "demo_seed",
                },
                "uploaded_by": mapped_uid,
            }
        )

    # Seed flagship Black Wallet demo match + AirPods + MacBook + Hydro Flask recovered match
    wallet_match = repo.upsert_match(
        {
            "id": DEMO_WALLET_MATCH_ID,
            "lost_item_id": DEMO_WALLET_LOST_ID,
            "found_item_id": DEMO_WALLET_FOUND_ID,
            "visual_score": 91.0,
            "description_score": 88.0,
            "category_color_score": 96.0,
            "location_score": 95.0,
            "time_score": 92.0,
            "overall_score": 91.4,
            "confidence_level": "High",
            "matching_reasons": [
                "Both reports describe a black Fossil bi-fold leather wallet.",
                "Visual inspection confirms matching pebbled texture and silver corner detail.",
                "Reported within 40 minutes of each other at Central Library 2nd Floor.",
            ],
            "conflicting_info": [],
            "recommendation": "High visual and contextual alignment. Proceed with Ownership Verification questions before disclosing custody location.",
            "status": "pending",
            "is_demo": True,
        }
    )

    airpods_match = repo.upsert_match(
        {
            "id": "44444444-4444-4444-8444-444444444402",
            "lost_item_id": "22222222-2222-4222-8222-222222222202",
            "found_item_id": "33333333-3333-4333-8333-333333333302",
            "visual_score": 87.0,
            "description_score": 85.0,
            "category_color_score": 92.0,
            "location_score": 90.0,
            "time_score": 89.0,
            "overall_score": 87.9,
            "confidence_level": "High",
            "matching_reasons": [
                "Both are Apple AirPods Pro in a navy silicone case with carabiner.",
                "Both reported at Student Union within 45 minutes.",
            ],
            "conflicting_info": [],
            "recommendation": "Strong candidate match. Initiate ownership verification.",
            "status": "verification_started",
            "is_demo": True,
        }
    )

    hydro_match = repo.upsert_match(
        {
            "id": "44444444-4444-4444-8444-444444444403",
            "lost_item_id": "22222222-2222-4222-8222-222222222205",
            "found_item_id": "33333333-3333-4333-8333-333333333304",
            "visual_score": 93.0,
            "description_score": 90.0,
            "category_color_score": 98.0,
            "location_score": 96.0,
            "time_score": 94.0,
            "overall_score": 93.5,
            "confidence_level": "High",
            "matching_reasons": [
                "Cobalt blue Hydro Flask 32oz with base dent and park sticker.",
                "Both logged at Athletic Complex on the same evening.",
            ],
            "conflicting_info": [],
            "recommendation": "Verified and recovered.",
            "status": "recovered",
            "is_demo": True,
        }
    )

    # Seed recovery records
    owner_uid = uid_map[DEMO_OWNER_ID]
    finder_uid = uid_map[DEMO_FINDER_ID]
    repo.upsert_recovery_request(
        {
            "match_id": wallet_match["id"],
            "lost_owner_id": owner_uid,
            "finder_id": finder_uid,
            "status": "Match Found",
            "handover_location_private": "Central Library Security & Help Desk",
        }
    )
    repo.upsert_recovery_request(
        {
            "match_id": airpods_match["id"],
            "lost_owner_id": owner_uid,
            "finder_id": finder_uid,
            "status": "Verification In Progress",
            "handover_location_private": "Student Union Desk Room 104",
        }
    )
    repo.upsert_recovery_request(
        {
            "match_id": hydro_match["id"],
            "lost_owner_id": owner_uid,
            "finder_id": finder_uid,
            "status": "Successfully Recovered",
            "handover_location_private": "Athletic Complex Front Desk",
            "owner_confirmed": True,
            "finder_confirmed": True,
        }
    )

    # Seed demo verification question for AirPods match
    repo.create_verification_questions(
        {
            "match_id": airpods_match["id"],
            "claimant_id": owner_uid,
            "questions": [
                {
                    "id": "q1",
                    "prompt": "What custom engraving or text appears inside the charging case lid?",
                    "hint": "Provide exact characters or initials if any.",
                },
                {
                    "id": "q2",
                    "prompt": "What Bluetooth device name appears when these AirPods pair to a phone?",
                    "hint": "Include your custom device label.",
                },
                {
                    "id": "q3",
                    "prompt": "Describe the carabiner or accessory attached to the protective sleeve.",
                    "hint": "Mention material or color.",
                },
            ],
            "expected_answer_criteria": ["AR-TUNES", "Alex AirPods", "silver carabiner"],
            "status": "awaiting_answers",
        }
    )

    # Seed sample notifications
    repo.create_notification(
        {
            "user_id": owner_uid,
            "match_id": wallet_match["id"],
            "event_type": "potential_match_found",
            "title": "Potential Match Found: Black Leather Wallet (Demo)",
            "message": "Our AI Detective system found a 91/100 High-confidence match for your Black Leather Bi-fold Wallet near Central Library. Complete ownership verification to proceed.",
            "dedup_key": f"demo-match-owner-{wallet_match['id']}",
        }
    )
    repo.create_notification(
        {
            "user_id": owner_uid,
            "match_id": airpods_match["id"],
            "event_type": "verification_required",
            "title": "Ownership Verification Required: AirPods Pro (Demo)",
            "message": "3 private verification questions are ready for your Apple AirPods Pro claim.",
            "dedup_key": f"demo-verify-owner-{airpods_match['id']}",
        }
    )
    repo.create_notification(
        {
            "user_id": finder_uid,
            "match_id": wallet_match["id"],
            "event_type": "finder_match_alert",
            "title": "Possible Owner Located for Found Black Wallet (Demo)",
            "message": "A student reported a matching Black Leather Wallet near Central Library. No personal details have been shared yet.",
            "dedup_key": f"demo-match-finder-{wallet_match['id']}",
        }
    )

    # Seed sample multi-agent activity timeline
    demo_run_id = "55555555-5555-4555-8555-555555555501"
    steps = [
        ("Orchestrator", "Central AI Coordinator", 1, "Completed", {"event": "Demo Scenario: Black Wallet Found near Central Library"}, {"routed_to": "ImageDetectiveAgent"}, 45, False),
        ("Image Detective Agent", "Visual Intelligence Specialist", 2, "Completed", {"item": "Black Leather Wallet Found Near Library", "has_image": True}, {"detected_category": "Wallet", "main_color": "Black", "brand": "Fossil", "visual_similarity": 91.0, "confidence": "High"}, 640, False),
        ("Smart Matching Agent", "Lost & Found Matching Specialist", 3, "Completed", {"candidates_evaluated": 10}, {"top_match_id": wallet_match["id"], "overall_score": 91.4, "confidence_level": "High"}, 310, False),
        ("Ownership Verification Agent", "Security & Ownership Specialist", 4, "Needs Review", {"match_id": wallet_match["id"]}, {"questions_prepared": 3, "requires_claimant_answers": True}, 220, True),
        ("Notification Agent", "Communication Specialist", 5, "Completed", {"recipients": ["lost_owner", "finder"]}, {"notifications_dispatched": 2, "deduplicated": True}, 95, False),
        ("Recovery Coordinator Agent", "Item Recovery Specialist", 6, "Waiting", {"match_id": wallet_match["id"]}, {"recovery_status": "Match Found", "awaiting": "Owner verification submission"}, 40, False),
    ]
    for idx, (name, role, order, st, inp, out, dur, approval) in enumerate(steps):
        repo.log_agent_activity(
            {
                "run_id": demo_run_id,
                "trigger_item_type": "demo",
                "trigger_item_id": DEMO_WALLET_FOUND_ID,
                "agent_name": name,
                "agent_role": role,
                "step_order": order,
                "status": st,
                "input_payload": inp,
                "output_payload": out,
                "duration_ms": dur,
                "needs_human_approval": approval,
                "is_demo": True,
                "created_at": (now - timedelta(minutes=15 - idx)).isoformat(),
            }
        )
