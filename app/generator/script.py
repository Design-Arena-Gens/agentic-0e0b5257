from __future__ import annotations

import random
from typing import Iterable

from app.models import Listing

OPENERS = [
    "Take a look at",
    "Discover",
    "Introducing",
    "Don't miss",
    "Explore",
]

FEATURE_PHRASES = [
    "featuring {beds} and {baths}",
    "offering {beds} alongside {baths}",
    "complete with {beds}, {baths}",
    "with {beds} and {baths} waiting inside",
]

AMENITY_PHRASES = [
    "Enjoy {amenity} and a relaxed Florida lifestyle.",
    "You'll love {amenity}, perfect for sunny days.",
    "Step outside to find {amenity} ready for entertaining.",
    "{amenity} makes this home stand out in its neighborhood.",
]

DEFAULT_AMENITIES = [
    "a spacious backyard",
    "a resort-style pool",
    "sun-drenched living areas",
    "a modern chef-inspired kitchen",
    "bright open-concept living",
    "lush landscaping with palm trees",
]


def build_script(listing: Listing, keyword: str) -> str:
    opener = random.choice(OPENERS)
    feature = random.choice(FEATURE_PHRASES).format(
        beds=listing.beds or "generous living space",
        baths=listing.baths or "spa-inspired bathrooms",
    )
    amenity = random.choice(DEFAULT_AMENITIES)
    amenity_sentence = random.choice(AMENITY_PHRASES).format(amenity=amenity)
    descriptor = f"{listing.price}" if listing.price else "an incredible price point"
    script = (
        f"{opener} {listing.title} in {listing.address}. "
        f"This Florida property is listed at {descriptor}, {feature}. "
        f"{amenity_sentence} Perfect for anyone searching for {keyword.lower()}."
    )
    return " ".join(script.split())
