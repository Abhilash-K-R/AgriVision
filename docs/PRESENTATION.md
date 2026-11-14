# AgriVision: Project Presentation & Defense Guide 🚀

This comprehensive guide is designed for your final-year project defense, portfolio demo, or engineering interview. It equips you to present AgriVision with the technical depth, architectural authority, and honesty of an SDE-3.

---

## 1. The 5-Minute Live Demo Walkthrough Script

Follow this exact sequence when showing the live application to an interviewer, professor, or hiring panel:

### Step 1: Set the Stage (0:00 – 1:00)
- **What to say:**
  > *"AgriVision is an edge-optimized agricultural diagnostic web app designed for tomato farmers. In rural farming, blights can destroy an entire season's harvest within days, but farmers lack instant access to plant pathologists. AgriVision lets a farmer snap a photo on their phone browser and receive an immediate diagnosis, confidence score, and actionable care advice in under 100 milliseconds of CPU inference time."*
- **What to show:** Open the mobile-responsive web app on your browser (open Chrome DevTools and toggle mobile view mode, e.g., iPhone 12 / Pixel 7).

### Step 2: Live Inference & Diagnosis (1:00 – 2:30)
- **What to do:**
  1. Click **"Select Photo"** and choose a sample tomato leaf with Early Blight symptoms (e.g. concentric brown target spots).
  2. Click **"Run Diagnosis"**.
- **What to highlight while it loads:**
  > *"Notice how the request is processed: the frontend streams the raw image bytes to our FastAPI backend. The image is validated against a 5MB threshold, preprocessed into a normalized $(1, 3, 224, 224)$ tensor, and run through an ONNX-optimized MobileNetV2 graph. Notice our loading state: if the cloud backend is waking up from an idle cold start, the app informs the farmer rather than hanging silently."*
- **What to show upon completion:**
  - The **Diagnosis Card** displaying: Class (**Early Blight**), Confidence (**e.g., 94%**), and specific **Immediate Treatment Guidance** (e.g., *Remove lower infected leaves, apply copper-based fungicide, avoid overhead irrigation*).

### Step 3: Demonstrating Safety & The Domain Gap (2:30 – 3:45)
- **What to do:**
  1. Click the **Retake** button.
  2. Upload a blurry image or a non-leaf picture (e.g. a desk or a shoe).
  3. Click **"Run Diagnosis"**.
- **What to show & say:**
  > *"A critical engineering challenge in agricultural ML is the 'Domain Gap.' Standard neural networks are often overconfident on images they've never seen before. Rather than giving a farmer dangerous advice on a blurry image, AgriVision enforces an automated 0.70 confidence rejection gate. As you can see on the screen, the system safely rejects the upload with an informative message: 'Confidence too low. Please take a clearer photo in good lighting.'"*

### Step 4: Closed Feedback Loop & Prediction History (3:45 – 5:00)
- **What to do:**
  1. Navigate to the **History** tab.
  2. Show the log of past diagnoses.
  3. Return to the result card and tap the **"Was this correct?"** feedback button.
- **What to say:**
  > *"We don't just predict; we build an audit trail. For privacy and cost efficiency, we do not store raw images. Instead, we hash the image using SHA-256 and store prediction metadata alongside farmer feedback in our Neon PostgreSQL database. This feedback loop provides our engineering team with labeled field failure modes for continuous model retraining."*

---

## 2. Slide-by-Slide Presentation Outline (10 Slides)

| Slide # | Slide Title | Core Visual & Content |
|---|---|---|
| **Slide 1** | **AgriVision: AI-Powered Tomato Leaf Disease Diagnosis** | Project title, candidate name, degree, and live application URL. |
| **Slide 2** | **The Problem: The Agricultural Disease Bottleneck** | Smallholder farming statistics, economic loss from Early/Late Blight, lack of rural agronomists. |
| **Slide 3** | **Product Overview & Non-Goals** | Tomato leaf diagnosis, care tips, rejection gate. Explicitly list non-goals (no accounts, single crop v1). |
| **Slide 4** | **System Architecture** | Decoupled architecture diagram: React PWA $\rightarrow$ FastAPI REST API $\rightarrow$ ONNX Runtime $\rightarrow$ Neon PostgreSQL. |
| **Slide 5** | **Machine Learning Pipeline** | Transfer learning with MobileNetV2, leak-free 70/15/15 splitting with fixed seed `42`, ImageNet normalization. |
| **Slide 6** | **The Lab-to-Farm Domain Gap** | PlantVillage lab backgrounds vs real-world field photos; the 0.70 confidence threshold heuristic. |
| **Slide 7** | **Performance & Inference Optimization** | PyTorch vs. ONNX Runtime comparison; sub-100ms CPU inference; container memory reduction from >1GB to <150MB. |
| **Slide 8** | **Software Reliability & Quality Gates** | 100% passing test suite (pytest), strict mypy type checking, Ruff linting, structured UUID Request-ID tracing. |
| **Slide 9** | **Live Demonstration** | Switching to browser for the 5-minute live demo. |
| **Slide 10** | **Future Roadmap (v2) & Conclusion** | Multi-crop expansion, offline on-device WASM inference, active learning retraining pipeline. |

---

## 3. Tough Defense Q&A: Master the Panel Questions

### Q1: "Why did you choose MobileNetV2 instead of heavier state-of-the-art models like ResNet-50, EfficientNet-B7, or Vision Transformers (ViT)?"
**Answer:**
> *"In production systems engineering, we optimize for operational non-functional requirements (NFRs). ResNet-50 and Vision Transformers require tens of millions of parameters and heavy GPU memory, which incurs high cloud infrastructure costs and introduces significant inference latency. MobileNetV2 utilizes inverted residual blocks and depthwise separable convolutions, shrinking parameter count to ~3.5M. By pairing MobileNetV2 with ONNX Runtime, we achieved sub-100ms CPU inference and 92.5% lab validation accuracy, fitting comfortably inside free-tier 512MB RAM server constraints without requiring costly GPU instances."*

### Q2: "What is the 'Domain Gap' in computer vision, and how does your application address it?"
**Answer:**
> *"The domain gap occurs when training data distribution diverges from production test distribution. Public benchmarks like PlantVillage feature leaves placed flat against clean, sterile grey backdrops. In real farm conditions, photos have complex backgrounds (soil, weeds), direct sunlight, shadows, and varying phone sensors. If unaddressed, models become wildly overconfident on noisy backgrounds. In AgriVision v1, we mitigate this by implementing a 0.70 softmax confidence threshold that rejects out-of-distribution or noisy images, paired with a farmer feedback loop ('Was this correct?') to capture real-world failure cases for future fine-tuning."*

### Q3: "Why did you export your PyTorch model to ONNX instead of serving it directly with PyTorch in FastAPI?"
**Answer:**
> *"PyTorch is designed for model development and autograd backpropagation; it introduces massive dependencies exceeding 1GB in container images. In production, we only execute forward passes. ONNX (Open Neural Network Exchange) extracts the computation graph into an optimized format that executes on ONNX Runtime—a high-performance, C++-backed engine. This decoupled our backend from PyTorch, slashed memory usage by over 80%, accelerated cold start speeds, and delivered deterministic CPU throughput."*

### Q4: "How does your backend handle database connection failures or third-party outages?"
**Answer:**
> *"We decoupled prediction from persistence. In `backend/app/api/router.py`, the core inference engine computes the diagnosis first. If the Neon PostgreSQL database is temporarily unreachable, the API gracefully catches the exception, logs a warning with the request ID, and still returns the diagnosis and care advice to the farmer. The farmer's emergency in the field is never blocked by a database network hiccup."*

### Q5: "How do you trace and debug errors across distributed requests?"
**Answer:**
> *"We built structured JSON logging paired with our custom `RequestIdMiddleware`. Every incoming HTTP request receives a unique UUID in the `X-Request-ID` header. This token is stored in Python `contextvars` and automatically injected into every log record across route handling, inference, and database calls. If a farmer reports an unexpected prediction, we simply query that single UUID to inspect the exact input dimensions, confidence score, and execution timeline."*

### Q6: "Why did you use PostgreSQL rather than a NoSQL document database like MongoDB?"
**Answer:**
> *"Our core domain model has strict relational integrity requirements: each `Feedback` record strictly references an existing `Prediction` UUID with foreign key constraints. PostgreSQL provides ACID compliance, structured schemas via SQLAlchemy, and efficient indexing on timestamps and image hashes. Furthermore, serverless PostgreSQL with Neon offers seamless connection scaling with `NullPool` to prevent connection exhaustion in serverless cloud environments."*

### Q7: "What are the security safeguards in your API?"
**Answer:**
> *"We enforce multi-layered defense-in-depth:
> 1. **Payload Validation:** MIME-type inspection and a hard 5MB image size limit in FastAPI before memory allocation.
> 2. **DoS Protection:** IP-based rate limiting via `slowapi` capping prediction requests at 5 calls per minute.
> 3. **Privacy by Design:** Raw user photos are never saved to disk or database; only SHA-256 image hashes are persisted.
> 4. **No Hardcoded Secrets:** Configuration is strictly injected via environment variables through `pydantic-settings`."*

