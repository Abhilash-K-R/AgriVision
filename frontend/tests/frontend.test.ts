import assert from "node:assert/strict";
import test from "node:test";
import { api, ApiError } from "../src/services/api.ts";
import {
  formatDiseaseLabel,
  getDiseasePresentation,
  TOMATO_DISEASE_CLASSES,
  TRUST_DISCLOSURES,
} from "../src/utils/diseaseMetadata.ts";
import {
  compressImageForUpload,
  prepareImageForSelection,
} from "../src/utils/imageCompressor.ts";
import { getOrCreateSessionId } from "../src/utils/session.ts";

test("TOMATO_DISEASE_CLASSES contains all 10 supported tomato conditions", () => {
  assert.equal(TOMATO_DISEASE_CLASSES.length, 10);
  assert.ok(TOMATO_DISEASE_CLASSES.includes("healthy"));
  assert.ok(TOMATO_DISEASE_CLASSES.includes("yellow_leaf_curl_virus"));
  assert.ok(TOMATO_DISEASE_CLASSES.includes("septoria_leaf_spot"));
});

test("formatDiseaseLabel converts multi-underscore keys cleanly", () => {
  assert.equal(
    formatDiseaseLabel("yellow_leaf_curl_virus"),
    "Yellow Leaf Curl Virus"
  );
  assert.equal(formatDiseaseLabel("septoria_leaf_spot"), "Septoria Leaf Spot");
  assert.equal(formatDiseaseLabel(null), "Unknown");
  assert.equal(formatDiseaseLabel("custom_leaf_issue"), "Custom Leaf Issue");
});

test("getDiseasePresentation resolves every tomato class and rejected state", () => {
  for (const cls of TOMATO_DISEASE_CLASSES) {
    const info = getDiseasePresentation(cls);
    assert.ok(info.label.length > 0);
    assert.ok(info.cardClass.length > 0);
    assert.ok(info.badgeClass.length > 0);
  }
  const rejectedInfo = getDiseasePresentation(null);
  assert.equal(rejectedInfo.label, "Rejected");
});

test("TRUST_DISCLOSURES document tomato scope, privacy, and disclaimer", () => {
  assert.match(TRUST_DISCLOSURES.scopeNotice, /tomato/i);
  assert.match(TRUST_DISCLOSURES.privacyNotice, /exif|gps/i);
  assert.match(TRUST_DISCLOSURES.privacyNotice, /90 days/i);
  assert.match(TRUST_DISCLOSURES.advisoryDisclaimer, /agronomist|decision-support/i);
  assert.match(TRUST_DISCLOSURES.domainGapDisclosure, /PlantVillage/i);
});

test("compressImageForUpload skips small files, SVG/GIF, and falls back in non-DOM runtimes", async () => {
  const smallPng = new File([new Uint8Array(1024)], "leaf.png", {
    type: "image/png",
  });
  const resSmall = await compressImageForUpload(smallPng);
  assert.equal(resSmall, smallPng);

  const largeSvg = new File([new Uint8Array(300 * 1024)], "diagram.svg", {
    type: "image/svg+xml",
  });
  const resSvg = await compressImageForUpload(largeSvg);
  assert.equal(resSvg, largeSvg);

  // In Node (no window/document canvas), large raster file safely returns original
  const largeJpg = new File([new Uint8Array(300 * 1024)], "leaf.jpg", {
    type: "image/jpeg",
  });
  const resNodeFallback = await compressImageForUpload(largeJpg);
  assert.equal(resNodeFallback, largeJpg);
});

test("prepareImageForSelection compresses >5MB photos before checking upload limit", async () => {
  const bigPhonePhoto = new File([new Uint8Array(8 * 1024 * 1024)], "camera.jpg", {
    type: "image/jpeg",
  });
  const compressedStub = new File([new Uint8Array(150 * 1024)], "camera.jpg", {
    type: "image/jpeg",
  });

  const accepted = await prepareImageForSelection(bigPhonePhoto, async () => compressedStub);
  assert.equal(accepted.error, undefined);
  assert.equal(accepted.file, compressedStub);

  const incompressibleFile = new File([new Uint8Array(6 * 1024 * 1024)], "huge.png", {
    type: "image/png",
  });
  const rejected = await prepareImageForSelection(
    incompressibleFile,
    async (f) => f
  );
  assert.equal(rejected.file, undefined);
  assert.match(rejected.error ?? "", /5 MB/i);
});

test("api client parses successful responses and propagates ApiError cleanly", async () => {
  const originalFetch = globalThis.fetch;

  try {
    globalThis.fetch = async (input: string | URL | Request) => {
      const url = String(input);
      if (url.endsWith("/api/v1/health")) {
        return new Response(
          JSON.stringify({
            status: "healthy",
            version: "1.0.0",
            environment: "development",
            uptime_seconds: 12.5,
            model_loaded: true,
            database_connected: true,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({ detail: "Unsupported file type." }),
        { status: 415, headers: { "Content-Type": "application/json" } }
      );
    };

    const health = await api.health();
    assert.equal(health.status, "healthy");
    assert.equal(health.model_loaded, true);

    const file = new File([new Uint8Array(100)], "fake.txt", {
      type: "text/plain",
    });
    await assert.rejects(
      () => api.predict(file),
      (err: unknown) =>
        err instanceof ApiError &&
        err.status === 415 &&
        err.message.includes("Unsupported file type")
    );
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test("getOrCreateSessionId persists anonymous session ID and handles missing storage", () => {
  assert.equal(getOrCreateSessionId(null), null);

  const mem = new Map<string, string>();
  const mockStorage = {
    getItem: (k: string) => mem.get(k) ?? null,
    setItem: (k: string, v: string) => {
      mem.set(k, v);
    },
  };

  const first = getOrCreateSessionId(mockStorage);
  assert.ok(first && first.length >= 8);
  const second = getOrCreateSessionId(mockStorage);
  assert.equal(second, first);
});
