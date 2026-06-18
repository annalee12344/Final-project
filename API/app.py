# app.py
import os, uuid, io, json, random, threading
from datetime import datetime, timezone
from PIL import Image
from fastapi import FastAPI, File, UploadFile, Form, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
import uvicorn
from huggingface_hub import snapshot_download
from detector  import FashionDetector
from embedder  import CLIPEmbedder
from attribute_extractor import AttributeExtractor
from database  import VectorDatabase
from reranker  import rerank
from semantic_parser import parse
from taxonomy  import (
    ALL_CLASSES, CLASS_HIERARCHY,
    COLORS, PATTERNS, MATERIALS, STYLES, AESTHETICS,
)

# ── Config ────────────────────────────────────────────────────
DATASET_DIR = snapshot_download(
    repo_id="annalee12345/Outift",
    repo_type="dataset",
    token=os.getenv("HF_TOKEN"),
)

IMAGE_DIR = os.path.join(DATASET_DIR, "Đã lọc 1")
DB_DIR = os.path.join(DATASET_DIR, "vector_db")

YOLO_PATH = "./best.pt"
UPLOAD_DIR = "./uploads"
ANNOTATIONS_FILE   = "./data/annotations.json"
RATINGS_FILE       = "./data/ratings.json"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs("./data", exist_ok=True)
_ann_lock = threading.Lock()
_rating_lock = threading.Lock()


# ── Init ──────────────────────────────────────────────────────
app = FastAPI(title="Fashion Visual Retrieval API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

print("Loading YOLO...")
detector = FashionDetector(YOLO_PATH, conf=0.5)

print("Loading CLIP...")
embedder = CLIPEmbedder("ViT-L/14")

print("Loading attribute extractor...")
attr_extractor = AttributeExtractor(embedder)

print("Loading database...")
db = VectorDatabase(DB_DIR, dim=embedder.dim)
try:
    db.load()
    print(f"Ready — {db.total_vectors} vectors | {db.total_outfits} outfits")
except Exception as e:
    print(f"Warning: Could not load vector database: {e}")

# ── Endpoints ─────────────────────────────────────────────────
@app.get("/api")
def api_info():
    return {
        "status": "Fashion Visual Retrieval API",
        "vectors": db.total_vectors,
        "outfits": db.total_outfits,
    }

@app.post("/detect")
async def detect(file: UploadFile = File(...)):
    """
    Upload ảnh → detect fashion items → extract attributes.
    Frontend dùng để hiển thị items cho user chọn.
    """
    contents = await file.read()
    img_path = f"{UPLOAD_DIR}/{uuid.uuid4()}.jpg"
    image    = Image.open(io.BytesIO(contents)).convert("RGB")
    image.save(img_path)

    pairs = detector.detect_with_crops(img_path, image=image)
    items = []

    for detected_item, crop in pairs:
        attrs = attr_extractor.extract(crop, detected_item.class_name)
        detected_item.subcategory = attrs.get("subcategory", "")
        detected_item.colors      = attrs.get("colors", [])
        detected_item.pattern     = attrs.get("pattern", "")
        detected_item.material    = attrs.get("material", "")
        detected_item.styles      = attrs.get("styles", [])
        detected_item.aesthetic   = attrs.get("aesthetic", "")
        items.append(detected_item.to_dict())

    return {"image_id": img_path, "items": items}


@app.post("/search")
async def search(
    image_id:     str = Form(...),
    selected_idx: int = Form(...),
    target_input: str = Form(...),
    top_n:        int = Form(5),
):
    """
    Visual retrieval + hybrid reranking.

    target_input: free-text từ user
    Ví dụ: "yellow bag", "black leather boots", "quiet luxury heels"
    """
    if not target_input or not target_input.strip():
        return {
            "error": "target_input is empty",
            "hint": "Vui lòng nhập loại item muốn tìm, ví dụ 'yellow bag'",
            "results": [],
        }
    # Parse target text
    query = parse(target_input)
    if not query.class_name:
        return {
            "error":   f"Không nhận ra loại item trong '{target_input}'",
            "hint":    "Thử: 'yellow bag', 'black sneakers', 'quiet luxury heels'",
            "results": [],
        }

    # Detect source image
    image = Image.open(image_id).convert("RGB")
    pairs = detector.detect_with_crops(image_id, image=image)

    if not pairs or selected_idx >= len(pairs):
        return {"error": "Invalid selected_idx", "results": []}

    selected_item, selected_crop = pairs[selected_idx]
    query_class = selected_item.class_name

    # Visual embedding + FAISS search
    query_vec   = embedder.encode_image(selected_crop)
    outfit_pool = db.search_visual(query_vec, top_k_items=200, top_k_outfits=100)

    # Hybrid rerank
    results = rerank(
        outfit_pool    = outfit_pool,
        query          = query,
        target_class   = query.class_name,
        query_class    = query_class,
        db             = db,
        top_n          = top_n,
        image_base_url = "/image?path=",
    )

    return {
        "parsed": query.to_dict(),
        "query_class":  query_class,
        "target_class": query.class_name,
        "total":        len(results),
        "results":      [r.to_dict() for r in results],
    }


@app.get("/image")
def get_image(path: str):
    filename = os.path.basename(path)
    image_path = os.path.join(IMAGE_DIR, filename)

    if os.path.exists(image_path):
        return FileResponse(image_path)

    return JSONResponse(
        status_code=404,
        content={
            "error": f"Image not found: {filename}"
        },
    )

@app.get("/taxonomy")
def get_taxonomy():
    """Trả về full taxonomy — dùng cho frontend filter UI."""
    return {
        "classes":       ALL_CLASSES,
        "subcategories": CLASS_HIERARCHY,
        "colors":        COLORS,
        "patterns":      PATTERNS,
        "materials":     MATERIALS,
        "styles":        STYLES,
        "aesthetics":    AESTHETICS,
    }

@app.get("/health")
def health():
    return {
        "status":        "ok",
        "total_vectors": db.total_vectors,
        "total_outfits": db.total_outfits,
    }


# ── Annotation helper I/O ──────────────────────────────────────
def _load_annotations() -> list:
    if not os.path.exists(ANNOTATIONS_FILE):
        return []
    with open(ANNOTATIONS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def _save_annotations(anns: list):
    with open(ANNOTATIONS_FILE, "w", encoding="utf-8") as f:
        json.dump(anns, f, indent=2, ensure_ascii=False)

def _load_ratings() -> list:
    if not os.path.exists(RATINGS_FILE):
        return []
    with open(RATINGS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def _save_ratings(ratings: list):
    with open(RATINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(ratings, f, indent=2, ensure_ascii=False)

# ── Dataset Studio Endpoints ───────────────────────────────────
@app.get("/api/dataset/random-unlabeled")
def random_unlabeled(user_id: str = Query(..., description="User ID requesting an image")):
    """
    Return a random image from Dataset/ that the user hasn't annotated yet.
    Prefers images with zero annotations from any user.
    """
    with _ann_lock:
        annotations = _load_annotations()

    # Build set of image_ids already annotated by this user
    user_annotated = {a["image_id"] for a in annotations if a.get("user_id") == user_id}

    # Count annotations per image
    ann_count: dict[str, int] = {}
    for a in annotations:
        ann_count[a["image_id"]] = ann_count.get(a["image_id"], 0) + 1

    # Scan dataset directory
    if not os.path.exists(IMAGE_DIR):
        return JSONResponse(
            status_code=404,
            content={"error": "Images directory not found"}  
    )

    all_images = [
        f
        for f in os.listdir(IMAGE_DIR)
        if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    ]
    if not all_images:
        return JSONResponse(status_code=404, content={"error": "No images in dataset"})

    # Filter out images already annotated by this user
    candidates = [img for img in all_images if img not in user_annotated]
    if not candidates:
        return JSONResponse(
            status_code=200,
            content={"done": True, "message": "You have annotated all available images!"}
        )

    # Prefer unannotated images (zero global annotations)
    unannotated = [img for img in candidates if ann_count.get(img, 0) == 0]
    pool = unannotated if unannotated else candidates
    chosen = random.choice(pool)

    return {
        "image_id": chosen,
        "image_url": f"/image?path={chosen}",
        "annotation_count": ann_count.get(chosen, 0),    
    }


class AnnotationLabels(BaseModel):
    category: str
    subcategory: Optional[str] = None
    colors: list[str] = []
    styles: list[str] = []
    material: Optional[str] = None
    pattern: Optional[str] = None
    aesthetic: Optional[str] = None

class AnnotatedItem(BaseModel):
    item_id: int
    bbox: list[float]
    labels: AnnotationLabels

class AnnotationRequest(BaseModel):
    image_id: str
    user_id: str
    items: list[AnnotatedItem]

class RatingRequest(BaseModel):
    query_text: str
    recommendation_id: str
    recommendation_title: str
    rank: int
    rating: int

@app.post("/api/ratings")
def post_rating(req: RatingRequest):
    """Save a 1-5 point rating for a recommendation result."""
    if not req.query_text.strip():
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=400, content={"error": "query_text is required"})
    if not req.recommendation_id.strip():
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=400, content={"error": "recommendation_id is required"})
    if not (1 <= req.rating <= 5):
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=400, content={"error": "rating must be between 1 and 5"})
        
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "query_text": req.query_text,
        "recommendation_id": req.recommendation_id,
        "recommendation_title": req.recommendation_title,
        "rank": req.rank,
        "rating": req.rating,
    }
    with _rating_lock:
        ratings = _load_ratings()
        ratings.append(record)
        _save_ratings(ratings)
    return {"success": True}

@app.get("/api/ratings")
def get_ratings():
    """Return all stored ratings."""
    with _rating_lock:
        return _load_ratings()

@app.post("/api/annotations")
def post_annotation(req: AnnotationRequest):
    """Save a human annotation for an image."""
    record = {
        "image_id":  req.image_id,
        "user_id":   req.user_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "items": [
            {
                "item_id": item.item_id,
                "bbox": item.bbox,
                "labels": {
                    "category":    item.labels.category,
                    "subcategory": item.labels.subcategory,
                    "colors":      item.labels.colors,
                    "styles":      item.labels.styles,
                    "material":    item.labels.material,
                    "pattern":     item.labels.pattern,
                    "aesthetic":   item.labels.aesthetic,
                }
            }
            for item in req.items
        ]
    }
    with _ann_lock:
        anns = _load_annotations()
        anns.append(record)
        _save_annotations(anns)

    return {"success": True, "annotation_id": f"{req.user_id}_{req.image_id}"}

@app.get("/api/dataset/detect-image")
def detect_dataset_image(image_id: str = Query(...)):
    """Run YOLO on a dataset image and return detected items with bounding boxes."""
    raw_path = os.path.join(IMAGE_DIR, os.path.basename(image_id))
    if not os.path.exists(raw_path):
        return JSONResponse(status_code=404, content={"error": "Image not found"})

    image = Image.open(raw_path).convert("RGB")
    
    if detector is None:
        # Fallback if no YOLO: return full image as 1 item
        width, height = image.size
        return {
            "image_id": image_id,
            "items": [{
                "item_id": 1,
                "bbox": [0, 0, width, height],
                "class_name": "Unknown"
            }]
        }

    pairs = detector.detect_with_crops(raw_path, image=image)
    items = []
    for idx, (detected_item, _) in enumerate(pairs):
        items.append({
            "item_id": idx + 1,
            "bbox": detected_item.bbox,
            "class_name": detected_item.class_name
        })
    return {"image_id": image_id, "items": items}


@app.get("/api/annotations/user-history")
def user_history(user_id: str = Query(..., description="User ID")):
    """Return the last 20 annotations submitted by a user."""
    with _ann_lock:
        anns = _load_annotations()

    user_anns = [a for a in anns if a.get("user_id") == user_id]
    # Most recent first
    user_anns.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return {"user_id": user_id, "total": len(user_anns), "history": user_anns[:20]}


# ── Static Frontend Serving ────────────────────────────────────
if os.path.exists("static/assets"):
    app.mount("/assets", StaticFiles(directory="static/assets"), name="assets")
    
@app.get("/")
async def index():
    return FileResponse("static/index.html")

@app.exception_handler(404)
async def custom_404_handler(request, exc):
    if request.url.path.startswith("/api/") or request.url.path in ["/detect", "/search", "/health", "/image", "/taxonomy"]:
        return JSONResponse({"detail": "Not Found"}, status_code=404)
    index_path = os.path.join("static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return JSONResponse({"detail": "Not Found"}, status_code=404)

@app.get("/{file_path:path}")
async def serve_static_root(file_path: str):
    if not file_path:
        file_path = "index.html"
    full_path = os.path.join("static", file_path)
    if os.path.isfile(full_path):
        return FileResponse(full_path)
    raise HTTPException(status_code=404)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)