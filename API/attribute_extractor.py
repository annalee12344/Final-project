#Trích xuất semantic fashion attributes từ image crop
#Dùng taxonomy.py làm single source of truth
import numpy as np
from PIL import Image
from embedder import CLIPEmbedder
from taxonomy import (
    CLASS_HIERARCHY, COLORS, PATTERNS, MATERIALS,
    STYLES, AESTHETICS, CLIP_TEMPLATES,
)


class AttributeExtractor:
    def __init__(self, embedder: CLIPEmbedder):
        self.embedder     = embedder
        self._text_cache  = {}  # cache CLIP text embeddings

    def _get_text_embeddings(self, prompts: list[str]) -> np.ndarray:
        """Cached text encoding."""
        key = tuple(prompts)
        if key not in self._text_cache:
            self._text_cache[key] = self.embedder.encode_texts(prompts)
        return self._text_cache[key]

    def _classify(self, image_feat: np.ndarray,
                  candidates: list[str],
                  template: str,
                  top_k: int = 1) -> list[str]:
        """
        Zero-shot classify image → top_k candidates.
        template: key từ CLIP_TEMPLATES (color/pattern/material/style/aesthetic)
        """
        prompts    = [CLIP_TEMPLATES[template].format(value=c) for c in candidates]
        text_feats = self._get_text_embeddings(prompts)
        scores     = image_feat @ text_feats.T   # (1, N)
        top_idxs   = scores[0].argsort()[::-1][:top_k]
        return [candidates[i] for i in top_idxs]

    def extract(self, pil_image: Image.Image, class_name: str) -> dict:
        """
        Extract fashion attributes từ crop image.
        Returns dict với keys: subcategory, colors, pattern, material, styles, aesthetic.
        """
        image_feat = self.embedder.encode_image(pil_image)  # (1, 768)

        attrs = {}

        # Subcategory — chỉ classify trong class đúng
        subcats = CLASS_HIERARCHY.get(class_name, [])
        if subcats:
            attrs["subcategory"] = self._classify(
                image_feat, subcats, "style", top_k=1
            )[0]
        else:
            attrs["subcategory"] = class_name

        # Colors (top 2)
        attrs["colors"] = self._classify(image_feat, COLORS, "color", top_k=2)

        # Pattern
        attrs["pattern"] = self._classify(image_feat, PATTERNS, "pattern", top_k=1)[0]

        # Material
        attrs["material"] = self._classify(image_feat, MATERIALS, "material", top_k=1)[0]

        # Styles (top 2)
        attrs["styles"] = self._classify(image_feat, STYLES, "style", top_k=2)

        # Aesthetic
        attrs["aesthetic"] = self._classify(image_feat, AESTHETICS, "aesthetic", top_k=1)[0]

        return attrs