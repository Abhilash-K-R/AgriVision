"""FastAPI router with API endpoints for prediction, health, and feedback.

Handles image uploading, model inference, and database interactions.
"""

import re
import time
import uuid
from typing import Annotated

from backend.app.core.config import settings
from backend.app.core.logging import get_logger
from backend.app.core.metrics import START_TIME, metrics_collector
from backend.app.core.rate_limit import limiter
from backend.app.core.security import (
    detect_and_validate_mime,
    validate_and_strip_image,
)
from backend.app.db.database import get_db
from backend.app.db.models import Feedback as FeedbackModel
from backend.app.db.models import Prediction as PredictionModel
from backend.app.schemas.prediction import (
    DatabaseHealthInfo,
    DiagnosisResponse,
    DiseaseClass,
    FeedbackSchema,
    HealthResponse,
    MetricsResponse,
    ModelHealthInfo,
    PredictionHistoryItem,
    PredictionHistoryResponse,
)
from backend.app.services.inference import get_inference_service
from fastapi import (
    APIRouter,
    Depends,
    File,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api/v1")
logger = get_logger(__name__)
_SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


def _sanitize_session_id(raw: str | None) -> str | None:
    """Validate optional anonymous browser session IDs without failing requests."""
    if not raw:
        return None
    cleaned = raw.strip()
    return cleaned if _SESSION_ID_RE.match(cleaned) else None


@router.get("/health", response_model=HealthResponse)
async def health_check(
    db: Annotated[AsyncSession, Depends(get_db)],
    response: Response,
) -> HealthResponse:
    """Liveness/readiness probe reporting DB latency and ML model status."""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    db_ok = False
    db_latency: float | None = None
    t0 = time.perf_counter()
    try:
        await db.execute(select(1))
        db_latency = round((time.perf_counter() - t0) * 1000.0, 2)
        db_ok = True
    except Exception as e:
        logger.warning(f"Database health check probe failed: {e}")
        db_ok = False

    # Check model service readiness
    model_loaded = False
    model_checksum: str | None = None
    model_pre_warmed = False
    try:
        svc = get_inference_service()
        model_loaded = svc.session is not None
        model_checksum = svc.model_checksum
        model_pre_warmed = getattr(svc, "is_warmed", False)
    except Exception as e:
        logger.warning(f"Model health probe inspection warning: {e}")
        model_loaded = False

    is_prod = settings.environment.lower() in ("production", "prod")
    status_str = "healthy" if (not is_prod or db_ok) else "degraded"
    uptime_sec = round(time.time() - START_TIME, 2)

    return HealthResponse(
        status=status_str,
        version="1.0.0",
        environment=settings.environment,
        uptime_seconds=uptime_sec,
        model_loaded=model_loaded,
        database_connected=db_ok,
        model=ModelHealthInfo(
            loaded=model_loaded,
            checksum=model_checksum,
            architecture="MobileNetV2 (10-class)",
            pre_warmed=model_pre_warmed,
        ),
        database=DatabaseHealthInfo(
            connected=db_ok,
            latency_ms=db_latency,
        ),
    )


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics(response: Response) -> MetricsResponse:
    """Operational metrics reporting throughput, latency, and triage stats."""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    return MetricsResponse(**metrics_collector.get_summary())


@router.post("/predict", response_model=DiagnosisResponse)
@limiter.limit("5/minute")
async def predict(
    image: Annotated[UploadFile, File(...)],
    db: Annotated[AsyncSession, Depends(get_db)],
    request: Request,
    x_session_id: Annotated[str | None, Header(alias="X-Session-ID")] = None,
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

    t_inf_start = time.perf_counter()
    predicted_class, confidence = service.predict(sanitized_bytes)
    inf_latency_ms = round((time.perf_counter() - t_inf_start) * 1000.0, 2)
    probabilities = service.get_all_probabilities(sanitized_bytes)
    rejected = service.should_reject(confidence)

    # Record operational metrics
    metrics_collector.record_prediction(rejected, inf_latency_ms)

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
            f"Inconclusive scan ({round(confidence * 100)}% vs "
            f"{int(settings.confidence_threshold * 100)}% required). "
            "Zoom closely on ONE well-lit tomato leaf; non-tomato plants are rejected."
        )
        if rejected
        else None
    )

    session_id = _sanitize_session_id(x_session_id)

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
                session_id=session_id,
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
            await db.rollback()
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
        metrics_collector.record_feedback()

    except Exception as e:
        if settings.environment.lower() in ("production", "prod"):
            logger.error(f"Feedback persist failed in production: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database unavailable for storing feedback",
            ) from e
        await db.rollback()
        logger.warning(
            f"Could not persist feedback to database (dev fallback active): {e}"
        )
    return {"message": "Feedback submitted successfully"}


@router.get("/history", response_model=PredictionHistoryResponse)
@limiter.limit("30/minute")
async def get_history(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    session_id: Annotated[str | None, Query(max_length=64)] = None,
    x_session_id: Annotated[str | None, Header(alias="X-Session-ID")] = None,
) -> PredictionHistoryResponse:
    """Retrieve prediction history, scoped to anonymous session_id when provided."""
    response.headers["Cache-Control"] = "private, no-cache, no-store, must-revalidate"
    active_session_id = _sanitize_session_id(session_id or x_session_id)
    try:
        count_stmt = select(func.count(PredictionModel.id))
        stmt = select(PredictionModel)
        if active_session_id is not None:
            count_stmt = count_stmt.where(
                PredictionModel.session_id == active_session_id
            )
            stmt = stmt.where(PredictionModel.session_id == active_session_id)

        total = await db.scalar(count_stmt)
        stmt = (
            stmt.order_by(PredictionModel.timestamp.desc())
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
        await db.rollback()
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
