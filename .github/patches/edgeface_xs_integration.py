from pathlib import Path

main = Path("app/src/main/java/com/zigface/app/MainActivity.kt")
s = main.read_text(encoding="utf-8")
# Normalize imports before patching. The original ZigFace source already imports
# java.nio.ByteBuffer and ByteOrder for camera-frame conversion.
lines = s.splitlines()
seen_imports = set()
deduped = []
for line in lines:
    if line.startswith("import "):
        if line in seen_imports:
            continue
        seen_imports.add(line)
    deduped.append(line)
s = "\n".join(deduped) + "\n"
# The old TFLite interpreter is no longer used by the EdgeFace path.
s = s.replace("import org.tensorflow.lite.Interpreter\n", "")

required_imports = [
    "import ai.onnxruntime.OnnxTensor",
    "import ai.onnxruntime.OrtEnvironment",
    "import ai.onnxruntime.OrtSession",
    "import java.nio.ByteBuffer",
    "import java.nio.ByteOrder",
]
missing_imports = [line for line in required_imports if line not in seen_imports]
if missing_imports:
    anchor = "import kotlin.math.sqrt"
    if anchor not in s:
        raise SystemExit("Kotlin import insertion anchor was not found")
    s = s.replace(anchor, anchor + "\n" + "\n".join(missing_imports), 1)
old = """private const val MOBILE_FACENET_MODEL_VERSION = "MobileFaceNet-TFLite-192-v1"
private const val MOBILE_FACENET_EMBEDDING_SIZE = 192
private const val FACE_MATCH_COSINE_THRESHOLD = 0.72f
private const val FACE_MATCH_MARGIN = 0.08f
"""
new = """private const val EDGEFACE_MODEL_VERSION = "EdgeFace-XS-Gamma06-ONNX-512-v1"
private const val EDGEFACE_EMBEDDING_SIZE = 512
private const val FACE_MATCH_COSINE_THRESHOLD = 0.40f
private const val FACE_MATCH_MARGIN = 0.05f
"""
if s.count(old) != 1: raise SystemExit("Recognition constants did not match")
s = s.replace(old, new, 1)
start = s.index("class MobileFaceNetEmbedder(context: Context) : AutoCloseable {")
end = s.index("\ndata class StoredFaceEmbedding(", start)
klass = """class EdgeFaceXsEmbedder(context: Context) : AutoCloseable {
    companion object {
        const val INPUT_SIZE = 112
        const val INPUT_FLOATS = 3 * INPUT_SIZE * INPUT_SIZE
    }
    private val environment = OrtEnvironment.getEnvironment()
    private val session: OrtSession
    init {
        val bytes = context.assets.open("edgeface_xs_gamma_06.onnx").use { it.readBytes() }
        val options = OrtSession.SessionOptions().apply {
            setIntraOpNumThreads(2)
            setInterOpNumThreads(1)
        }
        session = environment.createSession(bytes, options)
        val inputShape = (session.inputInfo.values.first().info as ai.onnxruntime.TensorInfo).shape
        require(inputShape.size == 4 && inputShape[1] == 3L &&
            inputShape[2] == 112L && inputShape[3] == 112L) {
            "Unexpected EdgeFace-XS input shape: ${inputShape.contentToString()}"
        }
        val outputShape = (session.outputInfo.values.first().info as ai.onnxruntime.TensorInfo).shape
        require(outputShape.last() == EDGEFACE_EMBEDDING_SIZE.toLong()) {
            "Unexpected EdgeFace-XS output shape: ${outputShape.contentToString()}"
        }
    }
    @Synchronized
    fun embedSingle(alignedChw: FloatArray): FloatArray {
        require(alignedChw.size == INPUT_FLOATS)
        val buffer = ByteBuffer.allocateDirect(alignedChw.size * 4)
            .order(ByteOrder.nativeOrder()).asFloatBuffer()
        buffer.put(alignedChw)
        buffer.rewind()
        val tensor = OnnxTensor.createTensor(environment, buffer, longArrayOf(1, 3, 112, 112))
        tensor.use { t ->
            session.run(mapOf(session.inputNames.first() to t)).use { result ->
                val out = result[0].value as Array<FloatArray>
                require(out.isNotEmpty() && out[0].size == EDGEFACE_EMBEDDING_SIZE)
                return normalize(out[0])
            }
        }
    }
    fun averageEmbeddings(a: FloatArray, b: FloatArray): FloatArray {
        require(a.size == EDGEFACE_EMBEDDING_SIZE && b.size == EDGEFACE_EMBEDDING_SIZE)
        return normalize(FloatArray(EDGEFACE_EMBEDDING_SIZE) { (a[it] + b[it]) * 0.5f })
    }
    fun cosineSimilarity(a: FloatArray, b: FloatArray): Float {
        if (a.size != EDGEFACE_EMBEDDING_SIZE || b.size != EDGEFACE_EMBEDDING_SIZE) return -1f
        var dot = 0f
        for (i in a.indices) dot += a[i] * b[i]
        return dot.coerceIn(-1f, 1f)
    }
    private fun normalize(v: FloatArray): FloatArray {
        var n = 0f
        for (x in v) n += x * x
        val norm = kotlin.math.sqrt(n).coerceAtLeast(1e-12f)
        return FloatArray(v.size) { v[it] / norm }
    }
    override fun close() { session.close() }
}
"""
s = s[:start] + klass + s[end:]
s = s.replace("MobileFaceNetEmbedder", "EdgeFaceXsEmbedder")
s = s.replace("MOBILE_FACENET_MODEL_VERSION", "EDGEFACE_MODEL_VERSION")
s = s.replace("MOBILE_FACENET_EMBEDDING_SIZE", "EDGEFACE_EMBEDDING_SIZE")
s = s.replace("MobileFaceNet remains the primary identity signal", "EdgeFace-XS remains the primary identity signal")
s = s.replace("The output is NHWC float data normalized to [-1, 1] for MobileFaceNet.", "The output is RGB NCHW float data normalized to [-1, 1] for EdgeFace-XS.")
main.write_text(s, encoding="utf-8")

zig = Path("android_face_engine.zig")
z = zig.read_text(encoding="utf-8")
oldz = """    const plane = ALIGNED_FACE_SIZE * ALIGNED_FACE_SIZE;
    for (0..plane) |pixel| {
        // MobileFaceNet expects NHWC channel order, while Zig's warp tensor is CHW.
        out_f32[pixel * 3] = aligned.data[pixel];
        out_f32[pixel * 3 + 1] = aligned.data[plane + pixel];
        out_f32[pixel * 3 + 2] = aligned.data[plane * 2 + pixel];
    }
"""
newz = """    // EdgeFace-XS expects RGB NCHW normalized to [-1, 1]; Zig's warp tensor is CHW.
    @memcpy(out_f32[0..output_count], aligned.data[0..output_count]);
"""
if z.count(oldz) != 1: raise SystemExit("Native tensor layout block did not match")
zig.write_text(z.replace(oldz, newz, 1), encoding="utf-8")

build = Path("app/build.gradle.kts")
b = build.read_text(encoding="utf-8")
b = b.replace('versionCode = 9\n        versionName = "2.0.2"', 'versionCode = 10\n        versionName = "2.1.0"')
b = b.replace('implementation("org.tensorflow:tensorflow-lite:2.17.0")',
              'implementation("com.microsoft.onnxruntime:onnxruntime-android:1.22.0")')
build.write_text(b, encoding="utf-8")
print("EdgeFace-XS 512-D recognition integrated.")
