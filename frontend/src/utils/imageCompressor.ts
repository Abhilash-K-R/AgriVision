/**
 * Client-side image downscaling and compression utility for mobile uploads.
 *
 * Pre-processes high-resolution smartphone camera captures (12MP-48MP / 5MB-15MB)
 * directly in the browser canvas before transmission, compressing payloads down
 * to ~150KB to preserve the <2s warm SLA over rural 3G/4G cellular connections.
 */

export interface CompressionOptions {
  /** Maximum allowable width or height in pixels (default: 1024) */
  maxDimension?: number;
  /** JPEG compression quality between 0.0 and 1.0 (default: 0.85) */
  quality?: number;
}

/**
 * Resizes and compresses an image File using an offscreen HTML5 Canvas.
 *
 * @param file The original image File object from an input element or camera stream.
 * @param options Compression configuration (maxDimension, quality).
 * @returns A Promise resolving to the compressed File, or original file if fallback occurs.
 */
export async function compressImageForUpload(
  file: File,
  options: CompressionOptions = {}
): Promise<File> {
  const { maxDimension = 1024, quality = 0.85 } = options;

  // Only compress standard raster images (skip SVG, GIF, non-images)
  if (!file.type.startsWith("image/") || file.type.includes("svg") || file.type.includes("gif")) {
    return file;
  }

  // If already under 200KB and small enough, skip compression
  if (file.size < 200 * 1024) {
    return file;
  }

  return new Promise((resolve) => {
    // Check for window/browser environment (safe for SSR or Node test runners)
    if (typeof window === "undefined" || typeof document === "undefined") {
      resolve(file);
      return;
    }

    const img = new Image();
    const objectUrl = URL.createObjectURL(file);

    img.onload = () => {
      URL.revokeObjectURL(objectUrl);

      let { width, height } = img;

      // Calculate constrained dimensions preserving aspect ratio
      if (width > maxDimension || height > maxDimension) {
        if (width > height) {
          height = Math.round((height * maxDimension) / width);
          width = maxDimension;
        } else {
          width = Math.round((width * maxDimension) / height);
          height = maxDimension;
        }
      }

      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = height;

      const ctx = canvas.getContext("2d");
      if (!ctx) {
        resolve(file);
        return;
      }

      // Draw and export compressed JPEG blob
      ctx.drawImage(img, 0, 0, width, height);

      canvas.toBlob(
        (blob) => {
          if (!blob) {
            resolve(file);
            return;
          }

          // If compression didn't save bytes, keep original
          if (blob.size >= file.size) {
            resolve(file);
            return;
          }

          const cleanName = file.name.replace(/\.[^/.]+$/, "") + ".jpg";
          const compressedFile = new File([blob], cleanName, {
            type: "image/jpeg",
            lastModified: Date.now(),
          });

          resolve(compressedFile);
        },
        "image/jpeg",
        quality
      );
    };

    img.onerror = () => {
      URL.revokeObjectURL(objectUrl);
      resolve(file); // Fallback gracefully to original file
    };

    img.src = objectUrl;
  });
}

export const MAX_UPLOAD_BYTES = 5 * 1024 * 1024;
export const MAX_RAW_SELECTION_BYTES = 25 * 1024 * 1024;

export interface PreparedSelectionResult {
  file?: File;
  error?: string;
}

/**
 * Validates image MIME type, compresses large smartphone captures first,
 * and enforces the 5 MB backend upload limit on the processed payload.
 */
export async function prepareImageForSelection(
  file: File,
  compressor: (input: File) => Promise<File> = compressImageForUpload
): Promise<PreparedSelectionResult> {
  if (!file.type.startsWith("image/")) {
    return { error: "Please select an image file." };
  }

  if (file.size > MAX_RAW_SELECTION_BYTES) {
    return { error: "Raw image is too large to process (max 25 MB)." };
  }

  const processed = await compressor(file);
  if (processed.size > MAX_UPLOAD_BYTES) {
    return { error: "Image must be 5 MB or smaller." };
  }

  return { file: processed };
}
