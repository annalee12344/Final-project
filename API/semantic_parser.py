# semantic_parser.py
# Phân tích semantic query của người dùng
# Dùng taxonomy.py làm single source of truth
import re
from taxonomy import (
    COLOR_ALIASES, PATTERN_ALIASES, MATERIAL_ALIASES,
    STYLE_ALIASES, AESTHETIC_ALIASES,
    resolve_class,
)
from schemas import ParsedQuery

NEGATIONS = {"not", "without", "no", "except", "avoid", "never",
             "không", "không có", "bỏ", "trừ"}

OCCASION_KW  = {"party", "office", "work", "wedding", "date", "beach",
                "gym", "tiệc", "đám cưới", "đi làm", "dạo phố"}
SEASON_KW    = {"winter", "summer", "spring", "fall", "autumn",
                "mùa đông", "mùa hè", "mùa thu", "mùa xuân"}
COMPAT_KW    = {"goes with", "match", "pair with", "phối với", "hợp với"}


def _tokenize(text: str) -> list[str]:
    """Lowercase + split, giữ nguyên dấu tiếng Việt."""
    return re.sub(r"[^\w\s]", " ", text.lower()).split()


def _match(keyword: str, tokens: list[str]) -> bool:
    """Word boundary match — tránh false positive substring."""
    kw_tokens = keyword.split()
    n         = len(kw_tokens)
    for i in range(len(tokens) - n + 1):
        if tokens[i:i+n] == kw_tokens:
            return True
    return False


def _is_negated(keyword: str, tokens: list[str]) -> bool:
    """Kiểm tra keyword bị phủ định bởi negation token trước đó."""
    kw_tokens = keyword.split()
    n         = len(kw_tokens)
    for i in range(len(tokens) - n + 1):
        if tokens[i:i+n] == kw_tokens:
            window = tokens[max(0, i - 2):i]
            if any(neg in window for neg in NEGATIONS):
                return True
    return False


def _scan_dict(alias_dict: dict[str, str],
               tokens: list[str],
               allow_multi: bool = False) -> list[str] | str | None:
    """
    Scan alias dict theo thứ tự dài → ngắn.
    allow_multi: True → trả list, False → trả string đầu tiên match
    """
    results   = []
    negated   = []
    sorted_kw = sorted(alias_dict.keys(), key=len, reverse=True)

    for kw in sorted_kw:
        if _match(kw, tokens):
            normalized = alias_dict[kw]
            if _is_negated(kw, tokens):
                negated.append(normalized)
            elif normalized not in results:
                results.append(normalized)

    if allow_multi:
        return results, negated
    return (results[0] if results else None), negated


def parse(text: str) -> ParsedQuery:
    """
    Parse user text → ParsedQuery.

    Examples:
        "yellow bag"              → class=bag, colors=[yellow]
        "black leather boots"     → class=boots, colors=[black], material=leather
        "quiet luxury heels"      → class=footwear, subcategory=heels, aesthetic=quiet luxury
        "casual sneakers not black" → class=footwear, styles=[casual], negations=[color:black]
        "túi da màu nâu"          → class=bag, material=leather, colors=[brown]
    """
    query  = ParsedQuery(raw_input=text)
    tokens = _tokenize(text)

    # ── Intent type ───────────────────────────────────
    if any(_match(k, tokens) for k in OCCASION_KW):
        query.intent_type = "occasion"
    elif any(_match(k, tokens) for k in SEASON_KW):
        query.intent_type = "season"
    elif any(_match(k, tokens) for k in COMPAT_KW):
        query.intent_type = "compatibility"

    # ── Target class + subcategory ────────────────────
    # Thử match từ dài → ngắn để ưu tiên "ankle boots" hơn "boots"
    from taxonomy import _alias_map
    sorted_aliases = sorted(_alias_map.keys(), key=len, reverse=True)
    for alias in sorted_aliases:
        if _match(alias, tokens) and not _is_negated(alias, tokens):
            canonical, subcat = resolve_class(alias)
            if canonical:
                if query.class_name is None:
                    query.class_name = canonical
                if subcat and query.subcategory is None:
                    query.subcategory = subcat
                break

    # ── Colors ────────────────────────────────────────
    colors, neg_colors = _scan_dict(COLOR_ALIASES, tokens, allow_multi=True)
    query.colors = colors
    query.negations += [f"color:{c}" for c in neg_colors]

    # ── Pattern ───────────────────────────────────────
    pattern, _ = _scan_dict(PATTERN_ALIASES, tokens, allow_multi=False)
    query.pattern = pattern

    # ── Material ──────────────────────────────────────
    material, neg_mats = _scan_dict(MATERIAL_ALIASES, tokens, allow_multi=False)
    query.material = material
    query.negations += [f"material:{m}" for m in neg_mats]

    # ── Styles ────────────────────────────────────────
    styles, _ = _scan_dict(STYLE_ALIASES, tokens, allow_multi=True)
    query.styles = styles

    # ── Aesthetic ─────────────────────────────────────
    aesthetic, _ = _scan_dict(AESTHETIC_ALIASES, tokens, allow_multi=False)
    query.aesthetic = aesthetic

    return query