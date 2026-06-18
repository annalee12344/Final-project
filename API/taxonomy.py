# taxonomy.py
# ═══════════════════════════════════════════════════════════════
# SINGLE SOURCE OF TRUTH — mọi file khác import từ đây
# KHÔNG định nghĩa fashion categories ở bất kỳ file nào khác
# ═══════════════════════════════════════════════════════════════

# ── Class hierarchy ──────────────────────────────────────────
# canonical_class → list of subcategories/aliases
CLASS_HIERARCHY: dict[str, list[str]] = {
    "top": [
        "crop top", "baby tee", "oversized tee", "hoodie",
        "cardigan", "tank top", "blazer", "corset top",
        "button shirt", "polo shirt", "sweater", "vest", "blouse",
    ],
    "dress": [
        "midi dress", "mini dress", "maxi dress", "bodycon dress",
        "slip dress", "wrap dress", "shirt dress", "sundress",
        "cocktail dress", "evening dress",
    ],
    "pants": [
        "wide-leg pants", "cargo pants", "jeans", "baggy jeans",
        "straight-fit trousers", "leggings", "trousers",
    ],
    "shorts": [
        "denim shorts", "cargo shorts", "bike shorts",
    ],
    "skirt": [
        "mini skirt", "midi skirt", "maxi skirt",
        "pleated skirt", "wrap skirt", "denim skirt",
    ],
    "outer": [
        "trench coat", "leather jacket", "denim jacket",
        "puffer jacket", "windbreaker", "coat", "blazer", "cardigan",
    ],
    "footwear": [
        "sneakers", "loafers", "heels", "sandals",
        "mules", "oxfords", "flats", "platform shoes",
        "boots", "ankle boots", "knee-high boots",
        "combat boots", "chelsea boots", "cowboy boots",
    ],
    "boots": [
        "ankle boots", "knee-high boots", "combat boots",
        "chelsea boots", "cowboy boots", "platform boots",
    ],
    "bag": [
        "tote bag", "crossbody bag", "shoulder bag", "clutch",
        "backpack", "mini bag", "bucket bag", "hobo bag",
    ],
    "belt":       ["waist belt", "chain belt", "leather belt"],
    "headwear":   ["hat", "cap", "beret", "beanie", "bucket hat", "baseball cap"],
    "sunglasses": ["sunglasses", "shades", "cat-eye glasses", "round glasses"],
    "scarf-tie":  ["scarf", "tie", "necktie", "bandana"],
}

# Tất cả canonical classes (explicit, keep order)
ALL_CLASSES: list[str] = [
    "bag", "belt", "boots", "dress", "footwear",
    "headwear", "outer", "pants", "scarf-tie",
    "shorts", "skirt", "sunglasses", "top",
]

# ── Alias map: alias/subcategory → canonical class ───────────
# Build tự động từ CLASS_HIERARCHY + thêm text aliases
_alias_map: dict[str, str] = {}
for _cls, _subs in CLASS_HIERARCHY.items():
    _alias_map[_cls] = _cls          # canonical maps to itself
    for _sub in _subs:
        _alias_map[_sub] = _cls

# Thêm language aliases (Vietnamese + English synonyms)
_EXTRA_ALIASES: dict[str, str] = {
    # bag
    "bag": "bag", "túi": "bag", "handbag": "bag", "purse": "bag",
    "ví": "bag", "balo": "bag",
    # footwear
    "shoes": "footwear", "giày": "footwear", "shoe": "footwear",
    "dép": "footwear", "sandal": "footwear",
    # boots
    "boot": "boots", "bốt": "boots", "bốt cổ cao": "boots",
    # top
    "áo": "top", "shirt": "top", "áo sơ mi": "top",
    "áo phông": "top", "áo thun": "top", "áo hoodie": "top",
    "tee": "top", "blouse": "top",
    # pants
    "quần": "pants", "jeans": "pants", "quần jean": "pants",
    "trousers": "pants", "quần tây": "pants",
    # shorts
    "shorts": "shorts", "quần short": "shorts", "quần đùi": "shorts",
    # dress
    "váy liền": "dress", "đầm": "dress", "váy đầm": "dress",
    # skirt
    "chân váy": "skirt", "váy": "skirt",
    # outer
    "jacket": "outer", "coat": "outer", "áo khoác": "outer",
    "áo vest": "outer", "áo blazer": "outer",
    # belt
    "belt": "belt", "thắt lưng": "belt", "dây lưng": "belt",
    # headwear
    "hat": "headwear", "cap": "headwear", "mũ": "headwear",
    "nón": "headwear",
    # sunglasses
    "kính": "sunglasses", "glasses": "sunglasses",
    "kính mắt": "sunglasses",
    # scarf
    "scarf": "scarf-tie", "khăn": "scarf-tie", "khăn quàng": "scarf-tie",
}
_alias_map.update(_EXTRA_ALIASES)

def resolve_class(text: str) -> tuple[str | None, str | None]:
    """
    Resolve text token → (canonical_class, subcategory).

    Examples:
        "boots"       → ("boots", None)
        "ankle boots" → ("boots", "ankle boots")
        "sneakers"    → ("footwear", "sneakers")
        "giày"        → ("footwear", None)
        "unknown"     → (None, None)
    """
    text = text.strip().lower()
    if text not in _alias_map:
        return None, None
    canonical = _alias_map[text]
    # subcategory nếu text != canonical và text là subcategory thật
    subcat = text if (text != canonical and text in CLASS_HIERARCHY.get(canonical, [])) else None
    return canonical, subcat


# ── Colors ───────────────────────────────────────────────────
# Dùng cho cả attribute extraction (CLIP probing) và semantic parsing
COLORS: list[str] = [
    "black", "white", "gray", "beige", "cream", "ivory",
    "red", "pink", "coral", "salmon",
    "orange", "yellow", "mustard",
    "green", "olive", "mint",
    "blue", "navy", "sky blue", "cobalt",
    "purple", "lilac", "lavender",
    "brown", "camel", "tan",
    "burgundy", "wine", "maroon",
    "silver", "gold",
    "multicolor",
]

# Vietnamese + English → normalized color
COLOR_ALIASES: dict[str, str] = {
    # Vietnamese
    "đen": "black", "trắng": "white", "xám": "gray", "xám tro": "gray",
    "đỏ": "red", "hồng": "pink", "hồng phấn": "pink", "hồng đào": "coral",
    "cam": "orange", "vàng": "yellow", "vàng chanh": "yellow",
    "vàng đồng": "mustard", "vàng mù tạt": "mustard",
    "xanh lá": "green", "xanh lục": "green", "xanh mint": "mint",
    "xanh dương": "blue", "xanh biển": "blue", "xanh navy": "navy",
    "xanh": "blue", "tím": "purple", "tím lavender": "lavender",
    "nâu": "brown", "nâu lạc đà": "camel", "be": "beige", "kem": "cream",
    "đỏ đô": "burgundy", "rượu vang": "wine", "đỏ đậm": "burgundy",
    "bạc": "silver", "vàng kim": "gold",
    # English (normalized)
    "black": "black", "white": "white", "gray": "gray", "grey": "gray",
    "beige": "beige", "cream": "cream", "ivory": "ivory", "off white": "white",
    "red": "red", "pink": "pink", "coral": "coral", "salmon": "salmon",
    "orange": "orange", "yellow": "yellow", "mustard": "mustard",
    "green": "green", "olive": "olive", "mint": "mint",
    "blue": "blue", "navy": "navy", "cobalt": "cobalt", "sky blue": "sky blue",
    "purple": "purple", "lilac": "lilac", "lavender": "lavender",
    "brown": "brown", "camel": "camel", "tan": "tan",
    "burgundy": "burgundy", "wine": "wine", "maroon": "maroon",
    "silver": "silver", "gold": "gold",
    "multicolor": "multicolor", "colorful": "multicolor",
}

# ── Patterns ─────────────────────────────────────────────────
PATTERNS: list[str] = [
    "solid", "striped", "floral", "plaid", "checkered",
    "polka dot", "animal print", "geometric", "abstract",
    "tie-dye", "camouflage", "paisley", "graphic", "logo",
]

PATTERN_ALIASES: dict[str, str] = {
    "kẻ sọc": "striped", "sọc": "striped", "striped": "striped", "stripes": "striped",
    "hoa": "floral", "họa tiết hoa": "floral", "floral": "floral", "flower": "floral",
    "caro": "plaid", "kẻ ca rô": "plaid", "plaid": "plaid",
    "checkered": "checkered", "tartan": "plaid",
    "chấm bi": "polka dot", "chấm": "polka dot", "polka dot": "polka dot", "dotted": "polka dot",
    "trơn": "solid", "một màu": "solid", "solid": "solid", "plain": "solid",
    "da beo": "animal print", "leopard": "animal print", "animal print": "animal print",
    "snake": "animal print", "zebra": "animal print",
    "geometric": "geometric", "abstract": "abstract",
    "tie dye": "tie-dye", "tie-dye": "tie-dye",
    "camo": "camouflage", "camouflage": "camouflage",
    "paisley": "paisley", "graphic": "graphic", "logo": "logo",
}

# ── Materials ────────────────────────────────────────────────
MATERIALS: list[str] = [
    "leather", "faux leather", "suede", "velvet",
    "cotton", "linen", "silk", "satin",
    "wool", "cashmere", "knit",
    "denim", "canvas",
    "mesh", "sheer", "lace",
    "straw", "raffia",
]

MATERIAL_ALIASES: dict[str, str] = {
    # Vietnamese
    "da": "leather", "giả da": "faux leather", "da lộn": "suede",
    "nhung": "velvet", "vải": "cotton", "cotton": "cotton",
    "lanh": "linen", "lụa": "silk", "len": "wool", "cashmere": "cashmere",
    "dệt kim": "knit", "denim": "denim", "jean": "denim",
    # English
    "leather": "leather", "faux leather": "faux leather", "vegan leather": "faux leather",
    "suede": "suede", "velvet": "velvet",
    "cotton": "cotton", "linen": "linen", "silk": "silk", "satin": "satin",
    "wool": "wool", "knit": "knit", "knitted": "knit", "crochet": "knit",
    "denim": "denim", "canvas": "canvas",
    "mesh": "mesh", "sheer": "sheer", "lace": "lace",
    "straw": "straw", "raffia": "straw",
}

# ── Styles ───────────────────────────────────────────────────
STYLES: list[str] = [
    "casual", "formal", "streetwear", "bohemian",
    "minimalist", "preppy", "romantic", "edgy",
    "sporty", "vintage", "elegant", "grunge",
]

STYLE_ALIASES: dict[str, str] = {
    # Vietnamese
    "lịch sự": "formal", "công sở": "formal", "văn phòng": "formal",
    "năng động": "sporty", "thể thao": "sporty",
    "cổ điển": "vintage", "retro": "vintage",
    "đơn giản": "minimalist", "tối giản": "minimalist",
    "sang trọng": "elegant", "quý phái": "elegant",
    "đường phố": "streetwear", "phong trào": "streetwear",
    # English
    "casual": "casual", "everyday": "casual", "relaxed": "casual",
    "formal": "formal", "office": "formal", "business": "formal", "smart": "formal",
    "sporty": "sporty", "athletic": "sporty", "sport": "sporty", "gym": "sporty",
    "vintage": "vintage", "retro": "vintage", "classic": "vintage",
    "minimalist": "minimalist", "minimal": "minimalist", "clean": "minimalist",
    "elegant": "elegant", "chic": "elegant", "sophisticated": "elegant",
    "streetwear": "streetwear", "street": "streetwear", "urban": "streetwear",
    "bohemian": "bohemian", "boho": "bohemian",
    "romantic": "romantic", "feminine": "romantic", "girly": "romantic",
    "edgy": "edgy", "grunge": "edgy", "punk": "edgy", "rock": "edgy",
    "preppy": "preppy", "smart casual": "preppy",
}

# ── Aesthetics ───────────────────────────────────────────────
AESTHETICS: list[str] = [
    "y2k", "quiet luxury", "old money", "dark academia",
    "cottagecore", "coastal grandmother", "mob wife",
    "ballet core", "clean girl aesthetic",
    "dopamine dressing", "gorpcore", "barbiecore",
    "coquette", "avant garde",
]

AESTHETIC_ALIASES: dict[str, str] = {
    "y2k": "y2k", "2000s": "y2k", "y2 k": "y2k",
    "quiet luxury": "quiet luxury", "stealth wealth": "quiet luxury",
    "old money": "old money",
    "dark academia": "dark academia", "dark acad": "dark academia",
    "cottagecore": "cottagecore", "cottage core": "cottagecore",
    "coastal grandmother": "coastal grandmother", "coastal": "coastal grandmother",
    "mob wife": "mob wife",
    "ballet core": "ballet core", "balletcore": "ballet core", "ballet": "ballet core",
    "clean girl": "clean girl aesthetic", "clean girl aesthetic": "clean girl aesthetic",
    "dopamine": "dopamine dressing", "dopamine dressing": "dopamine dressing",
    "gorpcore": "gorpcore", "outdoor": "gorpcore",
    "barbiecore": "barbiecore", "barbie": "barbiecore",
    "coquette": "coquette",
    "avant garde": "avant garde", "avantgarde": "avant garde",
}

# ── CLIP prompt templates ─────────────────────────────────────
# Dùng trong attribute_extractor.py để probe CLIP
CLIP_TEMPLATES = {
    "color":     "a {value} colored clothing item",
    "pattern":   "a {value} pattern clothing item",
    "material":  "a {value} clothing item",
    "style":     "a {value} style outfit",
    "aesthetic": "{value} fashion aesthetic",
}

# ── Scoring weights (dùng trong reranker.py) ─────────────────
SEMANTIC_WEIGHTS = {
    "colors":      0.30,
    "pattern":     0.20,
    "material":    0.20,
    "styles":      0.20,
    "aesthetic":   0.20,
    "subcategory": 0.30,
}

HYBRID_WEIGHTS = {
    "visual":   0.80,
    "semantic": 0.20,
}