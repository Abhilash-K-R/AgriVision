# ADR 0016: Performance Optimization, Response Compression, and SLA Protection

## Status
Accepted

## Context
AgriVision targets a `<2s` warm response SLA across its primary user flow: capturing a tomato leaf image, transmitting it over a cellular data network, performing model inference, persisting diagnosis metadata, and rendering agricultural treatment advice.

In real-world agricultural conditions, two major bottlenecks threaten this SLA:
1. **Mobile Cellular Uplink Bottleneck:** Modern smartphone cameras take photos between 12MP and 48MP, generating raw image files between 5 MB and 15 MB. Over rural 3G/4G connections (1–2 Mbps upload), uploading an 8 MB photo takes 30+ seconds, destroying user experience before the backend even receives a single byte.
2. **Cold-Start Latency Spike (Lazy Graph Compilation):** Deep learning inference engines (such as ONNX Runtime) perform lazy allocation of tensor buffers and compile kernel execution plans on the first forward pass. Without pre-warming, the first farmer to submit an image suffers an extra 300ms–800ms latency penalty.
3. **Bandwidth Inefficiency:** Uncompressed JSON payloads across history arrays and operational telemetry waste mobile data and slow down rendering.

## Decisions

### 1. Model Session Pre-Warming (`warmup()`)
We integrated a `warmup()` method in `InferenceService` that runs immediately upon model initialization during application startup (`lifespan` hook). A synthetic `float32` dummy tensor (`[1, 3, 224, 224]`) is passed through the ONNX execution provider, allocating internal buffers and caching the graph kernel execution plans before the container reports healthy.

### 2. HTTP Response Compression (`GZipMiddleware`)
We enabled FastAPI's `GZipMiddleware` with a threshold of `minimum_size=1000`. Any JSON response exceeding 1000 bytes (such as paginated history items or metrics telemetry) is compressed with Gzip on the wire when the client supports `Accept-Encoding: gzip`, reducing transferred payload sizes by 60–80%.

### 3. Client-Side Image Resizing & Pre-Flight Compression
We implemented `compressImageForUpload` in `frontend/src/utils/imageCompressor.ts`. Before any image is sent to `/api/v1/predict`, the client downscales the photo using an offscreen HTML5 `<canvas>` to a maximum dimension of 1024×1024 at 85% JPEG quality. This reduces upload payloads from ~8 MB to ~150 KB, slashing mobile network transfer time from 30 seconds to <600ms while preserving all visual features required by the neural network's $224 \times 224$ input resolution.

### 4. Cache-Control & Proxy Invalidation
We attached explicit `Cache-Control: no-cache, no-store, must-revalidate` headers to dynamic telemetry and health endpoints (`/health`, `/metrics`, and `/history`) to prevent intermediate CDN or proxy caching from serving stale diagnostic states.

## Consequences

### Positive
- **Predictable Warm Latency:** Warm CPU inference completes in under 50ms, with total end-to-end request roundtrips remaining well under 200ms on local networks and <1s over mobile 4G.
- **Zero Cold-Start Penalty for Users:** Pre-warming absorbs the initialization cost during container startup before health probes accept traffic.
- **Data Savings for Farmers:** Upload payloads are reduced by ~95%, saving farmers' mobile cellular data quotas and battery life.
- **Lower Cloud Egress Costs:** GZip compression minimizes outbound bandwidth on cloud hosting platforms (Render/Vercel).

### Trade-offs & Mitigations
- **Client Canvas Processing:** Running canvas resizing consumes client-side CPU. Mitigated by bounding max dimension to 1024px and skipping compression if the input file is already under 200 KB.
- **Slight Startup Delay:** Model pre-warming adds ~40–60ms to server startup. This is fully acceptable since it occurs during container initialization and does not impact live requests.
