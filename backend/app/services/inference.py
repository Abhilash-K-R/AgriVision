"""ONNX Runtime inference service for tomato disease classification.

Handles model loading, image preprocessing, and inference with confidence thresholding.
"""

from __future__ import annotations

import hashlib
import time
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING, Any

import numpy as np
from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from numpy.typing import NDArray
from PIL import Image
from PIL.Image import Resampling

if TYPE_CHECKING:
    import onnxruntime as ort

logger = get_logger(__name__)

# Disease class mapping for comprehensive 10-class tomato diagnostics
DISEASE_CLASSES = {
    0: "bacterial_spot",
    1: "early_blight",
    2: "healthy",
    3: "late_blight",
    4: "leaf_mold",
    5: "septoria_leaf_spot",
    6: "spider_mites",
    7: "target_spot",
    8: "mosaic_virus",
    9: "yellow_leaf_curl_virus",
}

# Care advice and actionable next steps per tomato health condition
CARE_ADVICE = {
    "healthy": (
        "Your tomato plant is healthy and in good condition with no disease detected! "
        "Continue regular watering at the base and inspect leaves weekly."
    ),
    "early_blight": (
        "Early Blight detected on tomato foliage. Next Steps: "
        "1) Prune and safely dispose of affected lower leaves. "
        "2) Apply an approved copper or chlorothalonil fungicide. "
        "3) Mulch around plant base and water at soil level."
    ),
    "late_blight": (
        "Late Blight detected on tomato foliage (High Urgency). Next Steps: "
        "1) Immediately isolate and prune water-soaked dark lesions. "
        "2) Apply protectant or systemic fungicides promptly. "
        "3) Keep tomato foliage dry and maximize air circulation between plants."
    ),
    "bacterial_spot": (
        "Bacterial Spot detected on tomato foliage. Next Steps: "
        "1) Apply copper-based bactericide sprays during early infection. "
        "2) Avoid overhead irrigation to prevent bacteria spreading via water splash. "
        "3) Sanitize pruning shears and remove severely spotted leaves."
    ),
    "leaf_mold": (
        "Leaf Mold detected on tomato foliage. Next Steps: "
        "1) Increase spacing and pruning to maximize canopy airflow. "
        "2) Lower humidity levels below 85% in greenhouses. "
        "3) Apply preventative bio-fungicides or copper sprays if infection spreads."
    ),
    "septoria_leaf_spot": (
        "Septoria Leaf Spot detected on tomato foliage. Next Steps: "
        "1) Remove diseased leaves with small circular spots and dark borders. "
        "2) Apply organic copper spray or appropriate fungicide. "
        "3) Avoid working with wet foliage and practice crop rotation."
    ),
    "spider_mites": (
        "Two-Spotted Spider Mites detected on tomato foliage. Next Steps: "
        "1) Spray undersides of leaves with insecticidal soap or neem oil. "
        "2) Increase plant humidity to deter mite reproduction. "
        "3) Introduce predatory beneficial insects (e.g. Phytoseiulus) for biocontrol."
    ),
    "target_spot": (
        "Target Spot detected on tomato foliage. Next Steps: "
        "1) Remove necrotic foliage showing target-like concentric lesions. "
        "2) Improve sunlight penetration and plant row spacing. "
        "3) Apply protective fungicides containing azoxystrobin or copper."
    ),
    "mosaic_virus": (
        "Tomato Mosaic Virus detected on foliage (Viral Infection). Next Steps: "
        "1) Immediately remove and destroy infected plants (do not compost). "
        "2) Disinfect all pruning tools with 10% bleach solution. "
        "3) Control aphid vectors and wash hands before handling healthy plants."
    ),
    "yellow_leaf_curl_virus": (
        "Tomato Yellow Leaf Curl Virus (TYLCV) detected (Vector-Borne). Next Steps: "
        "1) Aggressively control whitefly vectors with yellow traps and soap. "
        "2) Rogue out and destroy stunted, curled plants immediately. "
        "3) Use reflective silver mulches to repel whitefly populations."
    ),
}


class InferenceService:
    """Service for ONNX model inference.

    Loads ONNX model once at startup and provides prediction methods.
    """

    def __init__(self, model_path: str):
        """Initialize inference service.

        Args:
            model_path: Path to ONNX model file
        """
        self.model_path = Path(model_path)
        self.session: ort.InferenceSession | None = None
        self.input_name: str | None = None
        self.output_name: str | None = None
        self.model_checksum: str = ""
        self.is_warmed: bool = False
        self.warmup_latency_ms: float = 0.0
        self._load_model()

    def warmup(self) -> float:
        """Execute synthetic dummy inference pass to pre-warm ONNX session buffers.

        Allocates execution provider memory, compiles internal kernel graphs,
        and avoids the cold-start first-request latency penalty.

        Returns:
            Warmup execution latency in milliseconds.
        """
        if self.session is None or self.input_name is None:
            return 0.0

        t0 = time.perf_counter()
        dummy_tensor = np.zeros((1, 3, 224, 224), dtype=np.float32)
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)
        normalized_dummy = (dummy_tensor - mean) / std

        self.session.run(None, {self.input_name: normalized_dummy})
        self.warmup_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.is_warmed = True
        logger.info(
            f"ONNX model pre-warmed successfully in {self.warmup_latency_ms}ms",
            extra={"warmup_latency_ms": self.warmup_latency_ms},
        )
        return self.warmup_latency_ms

    def compute_checksum(self) -> str:
        """Compute SHA-256 checksum of model artifact for integrity verification."""
        if not self.model_path.exists():
            return ""
        sha256 = hashlib.sha256()
        with open(self.model_path, "rb") as f:
            while chunk := f.read(65536):
                sha256.update(chunk)
        return sha256.hexdigest()

    def _load_model(self) -> None:
        """Load ONNX model into memory and verify cryptographic checksum.

        Raises:
            FileNotFoundError: If model file doesn't exist
            RuntimeError: If model fails to load or checksum verification fails
        """
        try:
            import onnxruntime as ort

            if not self.model_path.exists():
                raise FileNotFoundError(f"Model file not found: {self.model_path}")

            self.model_checksum = self.compute_checksum()
            logger.info(
                f"Model file: {self.model_path} (SHA-256: {self.model_checksum})"
            )

            # Cryptographic checksum integrity check
            if settings.expected_model_checksum:
                expected = settings.expected_model_checksum.lower()
                actual = self.model_checksum.lower()
                if actual != expected:
                    msg = (
                        f"Model checksum verification failed! Expected {expected}, "
                        f"computed {actual}. File may be corrupted or truncated."
                    )
                    if settings.environment == "production":
                        logger.critical(f"FATAL: {msg}")
                        raise RuntimeError(msg)
                    logger.warning(msg)

            self.session = ort.InferenceSession(
                str(self.model_path), providers=["CPUExecutionProvider"]
            )

            # Get input/output names
            self.input_name = self.session.get_inputs()[0].name
            self.output_name = self.session.get_outputs()[0].name

            # Pre-warm session to eliminate cold-start latency spike
            self.warmup()

            logger.info(
                "ONNX model loaded successfully",
                extra={
                    "model_path": str(self.model_path),
                    "checksum": self.model_checksum,
                },
            )
        except ImportError as err:
            raise RuntimeError(
                "onnxruntime is not installed. Install with: pip install onnxruntime"
            ) from err
        except Exception as e:
            logger.error(f"Failed to load ONNX model: {e}")
            raise

    def preprocess_image(self, image_bytes: bytes) -> NDArray[np.float32]:
        """Preprocess image bytes for model inference.

        Args:
            image_bytes: Raw image bytes

        Returns:
            Preprocessed image tensor [1, 3, 224, 224]
        """
        image: Image.Image = Image.open(BytesIO(image_bytes))

        # Convert to RGB if needed
        if image.mode != "RGB":
            image = image.convert("RGB")

        # Resize to model input size
        image = image.resize((224, 224), Resampling.LANCZOS)

        # Convert to numpy array and normalize
        img_array = np.array(image).astype(np.float32) / 255.0

        # ImageNet normalization
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        img_array = (img_array - mean) / std

        # Change to CHW format
        img_array = np.transpose(img_array, (2, 0, 1))

        # Add batch dimension
        img_array = np.expand_dims(img_array, axis=0)

        return np.asarray(img_array, dtype=np.float32)

    def _extract_probabilities(self, outputs: list[Any]) -> NDArray[np.float32]:
        """Extract and normalize probabilities with softmax fallback."""
        raw = np.asarray(outputs[0][0], dtype=np.float32)
        if np.isclose(float(np.sum(raw)), 1.0, atol=1e-2) and bool((raw >= 0).all()):
            return np.asarray(raw, dtype=np.float32)
        exp_logits = np.exp(raw - np.max(raw))
        probs: NDArray[np.float32] = np.asarray(
            exp_logits / np.sum(exp_logits), dtype=np.float32
        )
        return probs

    def predict(self, image_bytes: bytes) -> tuple[str, float]:
        """Run inference on image bytes.

        Args:
            image_bytes: Raw image bytes

        Returns:
            Tuple of (predicted_class, confidence_score)
        """
        if self.session is None:
            raise RuntimeError("Model not loaded")
        if self.input_name is None or self.output_name is None:
            raise RuntimeError("Model input/output names are unavailable")

        # Preprocess
        input_tensor = self.preprocess_image(image_bytes)

        # Run inference
        outputs = self.session.run([self.output_name], {self.input_name: input_tensor})

        # Get probabilities
        probabilities = self._extract_probabilities(outputs)
        predicted_idx = int(np.argmax(probabilities))
        confidence = float(np.max(probabilities))

        predicted_class = DISEASE_CLASSES.get(predicted_idx, "unknown")

        logger.info(
            "Inference completed",
            extra={
                "predicted_class": predicted_class,
                "confidence": confidence,
            },
        )

        return predicted_class, confidence

    def get_all_probabilities(self, image_bytes: bytes) -> dict[str, float]:
        """Return the probability distribution across all disease classes."""
        if self.session is None:
            raise RuntimeError("Model not loaded")
        if self.input_name is None or self.output_name is None:
            raise RuntimeError("Model input/output names are unavailable")

        input_tensor = self.preprocess_image(image_bytes)
        outputs = self.session.run([self.output_name], {self.input_name: input_tensor})
        probabilities = self._extract_probabilities(outputs)
        return {
            DISEASE_CLASSES[i]: float(p)
            for i, p in enumerate(probabilities)
            if i in DISEASE_CLASSES
        }

    def should_reject(self, confidence: float) -> bool:
        """Check if prediction should be rejected due to low confidence.

        Args:
            confidence: Confidence score from model

        Returns:
            True if prediction should be rejected
        """
        return confidence < settings.confidence_threshold

    def get_care_advice(self, disease_class: str) -> str:
        """Get care advice for predicted disease class.

        Args:
            disease_class: Disease class name

        Returns:
            Care advice string
        """
        return CARE_ADVICE.get(
            disease_class,
            "No specific care advice available. Please consult a local agronomist.",
        )

    def compute_image_hash(self, image_bytes: bytes) -> str:
        """Compute SHA-256 hash of image bytes for deduplication.

        Args:
            image_bytes: Raw image bytes

        Returns:
            Hexadecimal hash string
        """
        return hashlib.sha256(image_bytes).hexdigest()


# Global service instance
inference_service: InferenceService | None = None


def initialize_inference_service(model_path: str | None = None) -> InferenceService:
    """Initialize global inference service instance.

    Args:
        model_path: Optional override for model path

    Returns:
        Initialized InferenceService instance
    """
    global inference_service
    if inference_service is None:
        path = model_path or settings.model_path
        inference_service = InferenceService(path)
    return inference_service


def get_inference_service() -> InferenceService:
    """Get global inference service instance.

    Returns:
        InferenceService instance

    Raises:
        RuntimeError: If service not initialized
    """
    if inference_service is None:
        raise RuntimeError("Inference service not initialized")
    return inference_service
