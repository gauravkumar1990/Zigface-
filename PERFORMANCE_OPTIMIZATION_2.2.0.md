# ZigFace 2.2.0 performance update

## Production changes
- Use ONNX Runtime XNNPACK first for the existing FP32 EdgeFace-XS gamma-0.6 model.
- Keep a standard ONNX Runtime CPU fallback if XNNPACK cannot initialize.
- Apply ONNX Runtime full graph optimization, sequential execution, memory-pattern optimization and CPU arena allocation.
- Configure XNNPACK's own thread pool and disable the competing ORT intra-op pool/spinning.
- Reuse one direct native-order input tensor buffer instead of allocating a new ~147 KiB buffer for every face.
- Cache the input tensor name rather than looking it up on every inference.
- Replace gallery sorting with an O(N) top-two scan while preserving the current scoring formula and thresholds.
- Expose the actual selected runtime backend in the live status line.
- Keep the FP32 EdgeFace model, 512-D embedding format, 64 contour markers, ML Kit detection mode, face alignment, enrollment behavior and SQLite model-version handling unchanged.

## Validation boundaries
- The build verifies Kotlin/Gradle compilation, native Zig ARM64 compilation, APK signature and SHA-256 checksum.
- The app's face latency display measures alignment + embedding + gallery comparison. XNNPACK is reported by the app only when session creation succeeds; otherwise the CPU fallback is reported.
- No Android handset is attached to GitHub Actions, so device latency, thermal behavior, false-accept rate and false-reject rate still require testing on the target phone.
- INT8 quantization is intentionally not enabled in this release. It requires representative, consented face samples and accuracy validation before replacing the FP32 reference.
- NNAPI is not forced in the release build. It can be slower when model operators are partitioned between NNAPI and CPU; benchmark it separately on the target chipset before enabling it.

## Compatibility
- Version: 2.2.0 (versionCode 11).
- Existing EdgeFace embeddings remain compatible; this update does not change model weights, preprocessing or the embedding dimension.
