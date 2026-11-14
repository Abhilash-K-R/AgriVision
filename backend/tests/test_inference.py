"""Tests for model inference, preprocessing, and checksum verification."""

from io import BytesIO
from unittest.mock import patch

import numpy as np
import pytest
from backend.app.core.config import settings
from backend.app.schemas.prediction import DiseaseClass
from backend.app.services.inference import DISEASE_CLASSES, InferenceService
from PIL import Image


def test_preprocess_image_returns_float32_nchw_tensor() -> None:
    """Keep preprocessing output compatible with the ONNX model input."""
    image_bytes = BytesIO()
    Image.new("RGB", (16, 16), color=(40, 120, 40)).save(image_bytes, format="PNG")

    service = InferenceService.__new__(InferenceService)
    tensor = service.preprocess_image(image_bytes.getvalue())

    assert tensor.shape == (1, 3, 224, 224)
    assert tensor.dtype == np.float32
    assert np.isfinite(tensor).all()


def test_onnx_model_predict_pipeline() -> None:
    """Verify that full ONNX inference runs and returns one of the 10 tomato classes."""
    image_bytes = BytesIO()
    Image.new("RGB", (224, 224), color=(60, 140, 60)).save(image_bytes, format="PNG")

    service = InferenceService(model_path="ml/models/agrivision_mobilenetv2.onnx")
    predicted_class, confidence = service.predict(image_bytes.getvalue())

    assert predicted_class in DISEASE_CLASSES.values()
    assert 0.0 <= confidence <= 1.0


def test_confidence_rejection_logic() -> None:
    """Verify that confidence below threshold is marked for rejection."""
    service = InferenceService.__new__(InferenceService)

    with patch.object(settings, "confidence_threshold", 0.70):
        assert service.should_reject(0.69) is True
        assert service.should_reject(0.50) is True
        assert service.should_reject(0.70) is False
        assert service.should_reject(0.95) is False


def test_care_advice_lookup() -> None:
    """Verify care advice strings are populated for all 10 tomato classes."""
    service = InferenceService.__new__(InferenceService)

    for disease in DiseaseClass:
        advice = service.get_care_advice(disease.value)
        assert advice is not None
        assert len(advice) > 15

    healthy_advice = service.get_care_advice(DiseaseClass.HEALTHY.value)
    assert "healthy" in healthy_advice.lower()


def test_model_checksum_verification_fail_fast_in_production() -> None:
    """Verify that checksum mismatch in production raises RuntimeError."""
    dummy_checksum = "0" * 64
    with (
        patch.object(settings, "environment", "production"),
        patch.object(settings, "expected_model_checksum", dummy_checksum),
    ):
        with pytest.raises(RuntimeError) as exc_info:
            InferenceService(model_path="ml/models/agrivision_mobilenetv2.onnx")
        assert "Model checksum verification failed" in str(exc_info.value)


