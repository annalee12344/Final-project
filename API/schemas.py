# schemas.py
# ═══════════════════════════════════════════════════════════════
# SINGLE SOURCE OF TRUTH — mọi data models dùng trong hệ thống
# ═══════════════════════════════════════════════════════════════
from dataclasses import dataclass, field
from typing import Optional

# ── Metadata lưu trong DB (1 item = 1 entry) ─────────────────
@dataclass
class ItemMetadata:
    outfit_id:   str
    image_path:  str
    image_size:  list[int]        # [W, H]
    class_name:  str
    class_id:    int
    confidence:  float
    bbox:        list[float]      # [x1, y1, x2, y2]
    vector_idx:  int
    # Attributes (optional — chỉ có nếu build DB với attribute extraction)
    subcategory: str = ""
    colors:      list[str] = field(default_factory=list)
    pattern:     str = ""
    material:    str = ""
    styles:      list[str] = field(default_factory=list)
    aesthetic:   str = ""

    def to_dict(self) -> dict:
        return self.__dict__.copy()

    @staticmethod
    def from_dict(d: dict) -> "ItemMetadata":
        return ItemMetadata(
            outfit_id   = d.get("outfit_id", ""),
            image_path  = d.get("image_path", ""),
            image_size  = d.get("image_size", [0, 0]),
            class_name  = d.get("class_name", ""),
            class_id    = d.get("class_id", 0),
            confidence  = d.get("confidence", 0.0),
            bbox        = d.get("bbox", []),
            vector_idx  = d.get("vector_idx", 0),
            subcategory = d.get("subcategory", ""),
            colors      = d.get("colors", []),
            pattern     = d.get("pattern", ""),
            material    = d.get("material", ""),
            styles      = d.get("styles", []),
            aesthetic   = d.get("aesthetic", ""),
        )

# ── Outfit index entries ──────────────────────────────────────
@dataclass
class OutfitItemEntry:
    vector_idx:  int
    class_name:  str
    class_id:    int
    subcategory: str = ""
    colors:      list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return self.__dict__.copy()

# ── Detection result (1 item detected từ YOLO) ───────────────
@dataclass
class DetectedItem:
    index:      int
    class_name: str
    confidence: float
    bbox:       list[float]
    # Attributes (extracted sau khi detect)
    subcategory: str = ""
    colors:      list[str] = field(default_factory=list)
    pattern:     str = ""
    material:    str = ""
    styles:      list[str] = field(default_factory=list)
    aesthetic:   str = ""

    def to_dict(self) -> dict:
        return self.__dict__.copy()

# ── Parsed user query ─────────────────────────────────────────
@dataclass
class ParsedQuery:
    raw_input:   str = ""
    class_name:  Optional[str] = None
    subcategory: Optional[str] = None
    colors:      list[str] = field(default_factory=list)
    pattern:     Optional[str] = None
    material:    Optional[str] = None
    styles:      list[str] = field(default_factory=list)
    aesthetic:   Optional[str] = None
    negations:   list[str] = field(default_factory=list)
    intent_type: str = "attribute"  # attribute | occasion | season | compatibility

    def has_constraints(self) -> bool:
        return any([
            self.colors, self.pattern, self.material,
            self.styles, self.aesthetic, self.subcategory,
        ])

    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v}

# ── Visual retrieval result (1 outfit từ FAISS) ───────────────
@dataclass
class RetrievedOutfit:
    outfit_id:  str
    score:      float     # visual similarity score
    hit_count:  int = 0   # số items match

# ── Final recommendation result ───────────────────────────────
@dataclass
class RecommendationResult:
    outfit_id:      str
    image_url:      str
    visual_score:   float
    semantic_score: float
    final_score:    float
    query_class:    str
    target_class:   str
    target_attrs:   dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return self.__dict__.copy()