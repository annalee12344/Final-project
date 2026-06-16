# image_utils.py
from PIL import Image

PADDING = 0.12

def crop_with_padding(image: Image.Image, bbox: list[float],
                      padding: float = PADDING) -> Image.Image:
    """Crop item từ ảnh với padding."""
    W, H = image.size
    x1, y1, x2, y2 = bbox
    pw = (x2 - x1) * padding
    ph = (y2 - y1) * padding
    return image.crop((
        max(0,   x1 - pw),
        max(0,   y1 - ph),
        min(W,   x2 + pw),
        min(H,   y2 + ph),
    ))

def remove_background(pil_image: Image.Image) -> Image.Image:
    """Background removal — fallback về ảnh gốc nếu không có rembg."""
    try:
        from rembg import remove
        output = remove(pil_image)
        bg = Image.new("RGBA", output.size, (255, 255, 255, 255))
        bg.paste(output, mask=output.split()[3])
        return bg.convert("RGB")
    except ImportError:
        return pil_image

def smart_crop(image: Image.Image, bbox: list[float],
               use_bg_removal: bool = False,
               padding: float = PADDING) -> Image.Image:
    """Crop + optional background removal."""
    cropped = crop_with_padding(image, bbox, padding)
    if use_bg_removal:
        cropped = remove_background(cropped)
    return cropped

def is_valid_crop(crop: Image.Image, min_size: int = 32) -> bool:
    return crop.size[0] >= min_size and crop.size[1] >= min_size