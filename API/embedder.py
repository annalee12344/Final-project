# embedder.py
import torch
import clip
import numpy as np
from PIL import Image

DIM = 768  # ViT-L/14 output dimension


class CLIPEmbedder:
    def __init__(self, model_name: str = "ViT-L/14", device: str | None = None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model, self.preprocess = clip.load(model_name, device=self.device)
        self.model.eval()
        self.dim = DIM

    @torch.no_grad()
    def encode_image(self, pil_image: Image.Image) -> np.ndarray:
        """Encode single image → normalized float32 vector."""
        tensor = self.preprocess(pil_image).unsqueeze(0).to(self.device)
        feat   = self.model.encode_image(tensor)
        feat   = feat / feat.norm(dim=-1, keepdim=True)
        return feat.cpu().numpy().astype(np.float32)

    @torch.no_grad()
    def encode_images_batch(self, pil_images: list[Image.Image]) -> np.ndarray:
        """Encode batch of images → (N, dim) float32 array."""
        tensors = torch.stack([self.preprocess(img) for img in pil_images]).to(self.device)
        feats   = self.model.encode_image(tensors)
        feats   = feats / feats.norm(dim=-1, keepdim=True)
        return feats.cpu().numpy().astype(np.float32)

    @torch.no_grad()
    def encode_texts(self, texts: list[str]) -> np.ndarray:
        """Encode list of text prompts → (N, dim) float32 array."""
        tokens = clip.tokenize(texts, truncate=True).to(self.device)
        feats  = self.model.encode_text(tokens)
        feats  = feats / feats.norm(dim=-1, keepdim=True)
        return feats.cpu().numpy().astype(np.float32)