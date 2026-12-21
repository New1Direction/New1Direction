"""Which repos stand in the city, and the palettes it is drawn in."""

OWNER = "New1Direction"

# Each tower's neon colour, as (at night, at dawn).
HUES = {
    "coral": ("#ff7a59", "#e2553a"),
    "mint": ("#5fe3a1", "#1c9a5f"),
    "cyan": ("#7ad7f0", "#2a86a6"),
    "violet": ("#a99bff", "#6a55d8"),
    "amber": ("#ffc857", "#c4850f"),
    "pink": ("#ff8fb3", "#d2487a"),
    "cream": ("#f6e7c8", "#8a6f3c"),
    "red": ("#ff6470", "#c8323f"),
    "ice": ("#a9d8ff", "#2f6fb0"),
}

# Left to right. Flagship towers are the main projects: they stand in the middle,
# three floors taller and two windows wider than the rest.
# `crown` is the shape of the top: flat (with something on the roof),
# step (one setback) or spire (two setbacks and a tall mast). `lift` adds floors.
# `rooftop: can` swaps a flat roof's kit for a billboard of a 9% lemon chuhai.
TOWERS = [
    {"repo": "korg", "url": "https://github.com/New1Direction/korg", "hue": "coral", "crown": "step"},
    {"repo": "OntologyEX", "url": "https://github.com/New1Direction/OntologyEX", "hue": "violet", "crown": "flat"},
    {"repo": "ningen-shikkaku", "url": "https://github.com/New1Direction/ningen-shikkaku", "hue": "pink", "crown": "flat", "rooftop": "can"},
    {"repo": "korgex", "url": "https://github.com/New1Direction/korgex", "hue": "amber", "crown": "step"},
    {"repo": "metalpuffer", "url": "https://github.com/New1Direction/metalpuffer", "flagship": True, "hue": "ice", "crown": "step"},
    {"repo": "repo.ing", "url": "https://repo.ing", "flagship": True, "lift": 2, "hue": "mint", "crown": "spire"},
    {"repo": "Recodeing", "url": "https://github.com/New1Direction/Recodeing", "flagship": True, "hue": "red", "crown": "step"},
    {"repo": "ohiyo", "url": "https://ohiyo.gg", "hue": "cream", "crown": "spire"},
    {"repo": "webmcp-anything", "url": "https://github.com/New1Direction/webmcp-anything", "hue": "cyan", "crown": "flat"},
    {"repo": "RepoLens", "url": "https://github.com/New1Direction/RepoLens", "hue": "coral", "crown": "step"},
    {"repo": "okto", "url": "https://github.com/New1Direction/okto", "hue": "violet", "crown": "flat"},
    {"repo": "thumper", "url": "https://github.com/New1Direction/korg/tree/main/apps/thumper", "hue": "amber", "crown": "flat"},
]

# Night for GitHub's dark theme, dawn for its light theme.
THEMES = {
    "dark": {
        "sky": ["#06051a", "#17102f", "#4a1f42", "#e0603c"],
        "ink": "#f6f1e7",
        "soft": "#a9a4c2",
        "accent": "#ff7a59",
        "spark": "#7ad7f0",
        "cell_a": "#1c1733",
        "cell_b": "#241d40",
        "lit_star": "#ff7a59",
        "lit_guest": "#f6f1e7",
        "ground": "#2b2545",
        "orb": "#f6f1e7",
        "glow": "#ff7a59",
        "far": "#4a2040",
        "mid": "#28142f",
        "near": "#1b1230",
        "body": "#151129",
        "side": "#0e0b1e",
        "roof": "#2a2247",
        "plate": "#0b0918",
    },
    "light": {
        "sky": ["#cfd9f2", "#f3d9cf", "#ffd1b3", "#ffb38a"],
        "ink": "#2a2440",
        "soft": "#6b6585",
        "accent": "#e2553a",
        "spark": "#2f7f9c",
        "cell_a": "#e6dfd0",
        "cell_b": "#dcd4c2",
        "lit_star": "#e2553a",
        "lit_guest": "#33473c",
        "ground": "#cfc7b4",
        "orb": "#fff6e6",
        "glow": "#ff9d6e",
        "far": "#f6c1a9",
        "mid": "#e9a48c",
        "near": "#dc937b",
        "body": "#f3eee2",
        "side": "#d3cab6",
        "roof": "#fbf8f0",
        "plate": "#fffdf8",
    },
}
