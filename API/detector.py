# detector.py
from PIL import Image
from ultralytics import YOLO
from schemas import DetectedItem
from image_utils import smart_crop, is_valid_crop


class FashionDetector:
    def __init__(self, model_path: str, conf: float = 0.5):
        self.model = YOLO(model_path)
        self.conf  = conf

    @property
    def class_names(self) -> dict[int, str]:
        return self.model.names

    def detect(self, image_path: str,
               image: Image.Image | None = None,
               use_bg_removal: bool = False) -> list[DetectedItem]:
        """
        Detect tất cả fashion items trong ảnh.
        Trả về list DetectedItem (chưa có attributes).
        """
        if image is None:
            image = Image.open(image_path).convert("RGB")

        results = self.model(image_path, conf=self.conf, verbose=False)[0]
        items   = []

        for det in results.boxes:
            cls_id   = int(det.cls[0])
            cls_name = self.model.names[cls_id]
            conf     = float(det.conf[0])
            bbox     = det.xyxy[0].tolist()
            crop     = smart_crop(image, bbox, use_bg_removal=use_bg_removal)

            if not is_valid_crop(crop):
                continue

            items.append(DetectedItem(
                index      = len(items),
                class_name = cls_name,
                confidence = round(conf, 3),
                bbox       = [round(v, 1) for v in bbox],
            ))

        return items

    def detect_with_crops(self, image_path: str,
                          image: Image.Image | None = None,
                          use_bg_removal: bool = False
                          ) -> list[tuple[DetectedItem, Image.Image]]:
        """
        Detect + trả về cả crop image.
        Dùng trong build_database và search pipeline.
        """
        if image is None:
            image = Image.open(image_path).convert("RGB")

        results = self.model(image_path, conf=self.conf, verbose=False)[0]
        items   = []

        for det in results.boxes:
            cls_id   = int(det.cls[0])
            cls_name = self.model.names[cls_id]
            conf     = float(det.conf[0])
            bbox     = det.xyxy[0].tolist()
            crop     = smart_crop(image, bbox, use_bg_removal=use_bg_removal)

            if not is_valid_crop(crop):
                continue

            item = DetectedItem(
                index      = len(items),
                class_name = cls_name,
                confidence = round(conf, 3),
                bbox       = [round(v, 1) for v in bbox],
            )
            items.append((item, crop))

        return items