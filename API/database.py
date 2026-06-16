# database.py
import json
import numpy as np
import faiss
from collections import defaultdict
from schemas import ItemMetadata, OutfitItemEntry, RetrievedOutfit


class VectorDatabase:
    def __init__(self, db_dir: str, dim: int = 768):
        self.db_dir   = db_dir
        self.dim      = dim
        self.index    = None
        self._metadata:        list[ItemMetadata]             = []
        self._outfit_to_items: dict[str, list[OutfitItemEntry]] = {}
        self._item_to_outfit:  dict[int, str]                 = {}

    # ── Build (gọi sau 1_build_database.py) ──────────────────
    def build_index(self) -> None:
        """Build FAISS index từ vectors.npy, lưu faiss.index."""
        vectors = np.load(f"{self.db_dir}/vectors.npy")
        self.index = faiss.IndexFlatIP(self.dim)
        if faiss.get_num_gpus() > 0:
            res        = faiss.StandardGpuResources()
            self.index = faiss.index_cpu_to_gpu(res, 0, self.index)
        self.index.add(vectors)
        cpu_idx = faiss.index_gpu_to_cpu(self.index) \
                  if hasattr(self.index, "getDevice") else self.index
        faiss.write_index(cpu_idx, f"{self.db_dir}/faiss.index")
        print(f"Index built: {self.index.ntotal} vectors")

    # ── Load (gọi khi start server) ───────────────────────────
    def load(self) -> None:
        self.index = faiss.read_index(f"{self.db_dir}/faiss.index")
        with open(f"{self.db_dir}/metadata.json") as f:
            raw = json.load(f)
        self._metadata = [ItemMetadata.from_dict(d) for d in raw]
        with open(f"{self.db_dir}/outfit_to_items.json") as f:
            raw_o = json.load(f)
        self._outfit_to_items = {
            oid: [OutfitItemEntry(**e) for e in entries]
            for oid, entries in raw_o.items()
        }
        with open(f"{self.db_dir}/item_to_outfit.json") as f:
            self._item_to_outfit = {int(k): v for k, v in json.load(f).items()}
        print(f"DB loaded: {self.index.ntotal} vectors | "
              f"{len(self._outfit_to_items)} outfits")

    # ── Visual search ─────────────────────────────────────────
    def search_visual(self, query_vec: np.ndarray,
                      top_k_items: int = 200,
                      top_k_outfits: int = 100) -> list[RetrievedOutfit]:
        """Nearest-neighbor search → ranked outfit list."""
        scores, indices = self.index.search(query_vec, top_k_items)
        outfit_scores   = defaultdict(float)
        outfit_hits     = defaultdict(int)

        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            oid = self._item_to_outfit.get(idx)
            if oid is None:
                continue
            outfit_scores[oid] += float(score)
            outfit_hits[oid]   += 1

        # Normalize by hit count để tránh bias outfit nhiều items
        for oid in outfit_scores:
            outfit_scores[oid] /= outfit_hits[oid]

        top = sorted(outfit_scores, key=outfit_scores.get, reverse=True)[:top_k_outfits]
        return [
            RetrievedOutfit(
                outfit_id = oid,
                score     = round(outfit_scores[oid], 4),
                hit_count = outfit_hits[oid],
            )
            for oid in top
        ]

    # ── Outfit accessors ──────────────────────────────────────
    def get_outfit_items(self, outfit_id: str) -> list[ItemMetadata]:
        entries = self._outfit_to_items.get(str(outfit_id), [])
        result  = []
        for entry in entries:
            if entry.vector_idx < len(self._metadata):
                meta = self._metadata[entry.vector_idx]
                result.append(meta)
        return result

    def get_outfit_classes(self, outfit_id: str) -> set[str]:
        return {item.class_name for item in self.get_outfit_items(outfit_id)}

    def get_item_metadata(self, vector_idx: int) -> ItemMetadata | None:
        if 0 <= vector_idx < len(self._metadata):
            return self._metadata[vector_idx]
        return None

    @property
    def total_vectors(self) -> int:
        return self.index.ntotal if self.index else 0

    @property
    def total_outfits(self) -> int:
        return len(self._outfit_to_items)