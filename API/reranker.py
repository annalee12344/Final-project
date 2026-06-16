# reranker.py
from schemas import RetrievedOutfit, RecommendationResult, ParsedQuery, ItemMetadata
from database import VectorDatabase
from taxonomy import SEMANTIC_WEIGHTS, HYBRID_WEIGHTS


def _semantic_score(item: ItemMetadata, query: ParsedQuery) -> float:
    """
    Tính semantic match score (0.0 → 1.0) giữa item và query.
    Soft scoring — không hard filter.
    """
    if not query.has_constraints():
        return 0.0

    score   = 0.0
    total_w = 0.0

    # Colors
    if query.colors:
        w        = SEMANTIC_WEIGHTS["colors"]
        total_w += w
        if any(c in item.colors for c in query.colors):
            score += w

    # Pattern
    if query.pattern:
        w        = SEMANTIC_WEIGHTS["pattern"]
        total_w += w
        if query.pattern == item.pattern:
            score += w

    # Material
    if query.material:
        w        = SEMANTIC_WEIGHTS["material"]
        total_w += w
        if query.material in item.material:
            score += w

    # Styles
    if query.styles:
        w        = SEMANTIC_WEIGHTS["styles"]
        total_w += w
        if any(s in item.styles for s in query.styles):
            score += w

    # Aesthetic
    if query.aesthetic:
        w        = SEMANTIC_WEIGHTS["aesthetic"]
        total_w += w
        if query.aesthetic == item.aesthetic:
            score += w

    # Subcategory
    if query.subcategory:
        w        = SEMANTIC_WEIGHTS["subcategory"]
        total_w += w
        if query.subcategory in item.subcategory:
            score += w

    # Negation penalty
    for neg in query.negations:
        field, value = neg.split(":", 1)
        if field == "color"    and value in item.colors:   score -= 0.3
        if field == "material" and value in item.material: score -= 0.3

    return score / total_w if total_w > 0 else 0.0


def rerank(
    outfit_pool:  list[RetrievedOutfit],
    query:        ParsedQuery,
    target_class: str,
    query_class:  str,
    db:           VectorDatabase,
    top_n:        int = 5,
    image_base_url: str = "/image?path=",
) -> list[RecommendationResult]:
    """
    Hybrid reranking:
    1. Filter: outfit phải có cả query_class và target_class
    2. Score: final = 0.8 * visual + 0.2 * semantic
    3. Deduplicate by image_path
    4. Return top_n
    """
    vw = HYBRID_WEIGHTS["visual"]
    sw = HYBRID_WEIGHTS["semantic"]

    scored      = []
    seen_images = set()

    for r in outfit_pool:
        classes = db.get_outfit_classes(r.outfit_id)

        # Hard filter: phải có cả 2 class
        if query_class not in classes or target_class not in classes:
            continue

        # Lấy target items
        target_items = [
            item for item in db.get_outfit_items(r.outfit_id)
            if item.class_name == target_class
        ]
        if not target_items:
            continue

        img_path = target_items[0].image_path
        if img_path in seen_images:
            continue
        seen_images.add(img_path)

        # Best semantic score trong các target items
        best_sem = max(
            _semantic_score(item, query)
            for item in target_items
        )

        final = round(vw * r.score + sw * best_sem, 4)
        t     = target_items[0]

        scored.append(RecommendationResult(
            outfit_id      = r.outfit_id,
            image_url      = f"{image_base_url}{img_path}",
            visual_score   = r.score,
            semantic_score = round(best_sem, 4),
            final_score    = final,
            query_class    = query_class,
            target_class   = target_class,
            target_attrs   = {
                "subcategory": t.subcategory,
                "colors":      t.colors,
                "pattern":     t.pattern,
                "material":    t.material,
                "styles":      t.styles,
                "aesthetic":   t.aesthetic,
            },
        ))

    # Sort theo final_score
    scored.sort(key=lambda x: x.final_score, reverse=True)
    return scored[:top_n]