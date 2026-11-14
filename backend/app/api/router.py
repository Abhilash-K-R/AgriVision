"""FastAPI router with API endpoints for prediction, health, and feedback.

Handles image uploading, model inference, and database interactions.
"""

import uuid
from typing import Annotated

from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.core.rate_limit import limiter
from backend.app.core.security import (
    detect_and_validate_mime,
    validate_and_strip_image,
)
from backend.app.db.database import get_db
from backend.app.db.models import Feedback as FeedbackModel
from backend.app.db.models import Prediction as PredictionModel
from backend.app.schemas.prediction import (
    DiagnosisResponse,
    DiseaseClass,
    FeedbackSchema,
    HealthResponse,
    PredictionHistoryItem,
    PredictionHistoryResponse,
)
from backend.app.services.inference import get_inference_service
from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    UploadFile,
    status,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api/v1")
logger = get_logger(__name__)


@router.get("/health", response_model=HealthResponse)
async def health_check(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> HealthResponse:
    """Liveness/readiness check with genuine database connectivity probe."""
    db_ok = False
    try:
        await db.execute(select(1))
        db_ok = True
    except Exception as e:
        logger.warning(f"Database health check probe failed: {e}")
        db_ok = False

    is_prod = settings.environment.lower() in ("production", "prod")
    status_str = "healthy" if (not is_prod or db_ok) else "degraded"

    return HealthResponse(
        status=status_str,
        model_loaded=True,
        database_connected=db_ok,
    )


@router.post("/predict", response_model=DiagnosisResponse)
@limiter.limit("5/minute")
async def predict(
    image: Annotated[UploadFile, File(...)],
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
) -> DiagnosisResponse:
    """Run disease diagnosis on uploaded image."""
    # Validate file size
    image_bytes = await image.read()
    if len(image_bytes) > settings.max_image_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Image size exceeds limit of {settings.max_image_size_mb}MB",
        )

    # Upload hardening: Validate magic bytes (JPEG/PNG/WebP)
    detect_and_validate_mime(image_bytes)

    # Sanitize image: Check dimensions (max 4096px / 16MP) and strip EXIF GPS metadata
    sanitized_bytes, _, _ = validate_and_strip_image(image_bytes)

    # Perform inference on sanitized, privacy-safe image
    service = get_inference_service()

    # Compute image hash for persistence
    img_hash = service.compute_image_hash(sanitized_bytes)

    predicted_class, confidence = service.predict(sanitized_bytes)
    probabilities = service.get_all_probabilities(sanitized_bytes)
    rejected = service.should_reject(confidence)

    try:
        result_class = DiseaseClass(predicted_class)
    except ValueError:
        result_class = None
        rejected = True

    care_advice = service.get_care_advice(result_class.value) if result_class else None

    # Log prediction details with request ID
    logger.info(
        "Prediction completed",
        extra={
            "request_id": request.state.request_id,
            "predicted_class": predicted_class,
            "confidence": confidence,
            "rejected": rejected,
        },
    )

    pred_id = str(uuid.uuid4())
    from datetime import datetime, timezone

    ts = datetime.now(timezone.utc)
    rejection_msg = (
        (
            f"Not recognized as a tomato plant (confidence: {round(confidence * 100)}% "
            f"vs {int(settings.confidence_threshold * 100)}% threshold). "
            "AgriVision exclusively analyzes tomato plants. Please upload a clear "
            "photo of a tomato leaf to proceed with diagnosis."
        )
        if rejected
        else None
    )

    # Persist to database if available
    if db is not None:
        try:
            prediction = PredictionModel(
                id=pred_id,
                disease_class=result_class.value if result_class else None,
                confidence=confidence,
                rejected=rejected,
                rejection_reason=rejection_msg,
                care_advice=care_advice,
                image_hash=img_hash,
                timestamp=ts,
            )
            db.add(prediction)
            await db.commit()
        except Exception as e:
            if settings.environment.lower() in ("production", "prod"):
                logger.error(f"Database write failure in production: {e}")
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Database unavailable for storing prediction",
                ) from e
            logger.warning(
                f"Could not persist prediction to database (dev fallback active): {e}"
            )

    return DiagnosisResponse(
        prediction_id=pred_id,
        disease_class=result_class,
        confidence=confidence,
        rejected=rejected,
        rejection_reason=rejection_msg,
        care_advice=care_advice,
        probabilities=probabilities,
        timestamp=ts,
    )


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
async def submit_feedback(
    feedback: FeedbackSchema,
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
) -> dict[str, str]:
    """Submit farmer feedback on a prediction."""
    try:
        new_feedback = FeedbackModel(
            id=str(uuid.uuid4()),
            prediction_id=feedback.prediction_id,
            is_correct=feedback.is_correct,
            notes=feedback.notes,
        )
        db.add(new_feedback)
        await db.commit()
    except Exception as e:
        if settings.environment.lower() in ("production", "prod"):
            logger.error(f"Feedback persist failed in production: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database unavailable for storing feedback",
            ) from e
        logger.warning(
            f"Could not persist feedback to database (dev fallback active): {e}"
        )
    return {"message": "Feedback submitted successfully"}


@router.get("/history", response_model=PredictionHistoryResponse)
@limiter.limit("30/minute")
async def get_history(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PredictionHistoryResponse:
    """Retrieve prediction history."""
    try:
        total = await db.scalar(select(func.count(PredictionModel.id)))

        stmt = (
            select(PredictionModel)
            .order_by(PredictionModel.timestamp.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        predictions = result.scalars().all()
    except Exception as e:
        if settings.environment.lower() in ("production", "prod"):
            logger.error(f"History retrieval failed in production: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database unavailable for retrieving history",
            ) from e
            logger.warning(
                f"Could not retrieve history from database (dev fallback active): {e}"
            )
        total = 0
        predictions = []

    return PredictionHistoryResponse(
        predictions=[
            PredictionHistoryItem(
                prediction_id=p.id,
                disease_class=p.disease_class,
                confidence=p.confidence,
                rejected=p.rejected,
                timestamp=p.timestamp,
            )
            for p in predictions
        ],
        total_count=total or 0,
        page=page,
        page_size=page_size,
    )
