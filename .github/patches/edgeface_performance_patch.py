from pathlib import Path

main = Path("app/src/main/java/com/zigface/app/MainActivity.kt")
s = main.read_text(encoding="utf-8")

# Remove duplicate imports introduced by the previous integration patch.
lines = s.splitlines()
seen = set()
clean = []
for line in lines:
    if line.startswith("import "):
        if line in seen:
            continue
        seen.add(line)
    clean.append(line)
s = "\n".join(clean) + "\n"

# XNNPACK-first optimized FP32 inference with a standard CPU fallback.
start = s.index("    private val environment = OrtEnvironment.getEnvironment()\n", s.index("class EdgeFaceXsEmbedder"))
end = s.index("    fun averageEmbeddings(", start)
replacement = '''    private val environment = OrtEnvironment.getEnvironment()
    private lateinit var sessionOptions: OrtSession.SessionOptions
    private lateinit var session: OrtSession
    private lateinit var inputName: String
    private var backendName: String = "CPU"
    private val reusableInput = ByteBuffer.allocateDirect(INPUT_FLOATS * 4)
        .order(ByteOrder.nativeOrder()).asFloatBuffer()

    val executionBackend: String
        get() = backendName

    init {
        val bytes = context.assets.open("edgeface_xs_gamma_06.onnx").use { it.readBytes() }
        val xnnThreads = Runtime.getRuntime().availableProcessors().coerceIn(2, 4)
        val xnnOptions = OrtSession.SessionOptions().apply {
            setExecutionMode(OrtSession.SessionOptions.ExecutionMode.SEQUENTIAL)
            setOptimizationLevel(OrtSession.SessionOptions.OptLevel.ALL_OPT)
            // XNNPACK owns the compute-heavy operator pool; avoid a competing ORT pool.
            setIntraOpNumThreads(1)
            setInterOpNumThreads(1)
            addConfigEntry("session.intra_op.allow_spinning", "0")
            setMemoryPatternOptimization(true)
            setCPUArenaAllocator(true)
        }

        try {
            xnnOptions.addXnnpack(mapOf("intra_op_num_threads" to xnnThreads.toString()))
            session = environment.createSession(bytes, xnnOptions)
            sessionOptions = xnnOptions
            backendName = "XNNPACK/$xnnThreads"
        } catch (xnnError: Exception) {
            // Preserve compatibility if XNNPACK is unavailable or an op is unsupported.
            runCatching { xnnOptions.close() }
            val cpuOptions = OrtSession.SessionOptions().apply {
                setExecutionMode(OrtSession.SessionOptions.ExecutionMode.SEQUENTIAL)
                setOptimizationLevel(OrtSession.SessionOptions.OptLevel.ALL_OPT)
                setIntraOpNumThreads(2)
                setInterOpNumThreads(1)
                setMemoryPatternOptimization(true)
                setCPUArenaAllocator(true)
            }
            session = environment.createSession(bytes, cpuOptions)
            sessionOptions = cpuOptions
            backendName = "CPU fallback"
        }

        inputName = session.inputNames.first()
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
        // Reuse a direct native-order tensor buffer instead of allocating ~147 KiB per face.
        reusableInput.clear()
        reusableInput.put(alignedChw)
        reusableInput.rewind()
        val tensor = OnnxTensor.createTensor(
            environment, reusableInput, longArrayOf(1, 3, 112, 112)
        )
        tensor.use { t ->
            session.run(mapOf(inputName to t)).use { result ->
                val out = result[0].value as Array<FloatArray>
                require(out.isNotEmpty() && out[0].size == EDGEFACE_EMBEDDING_SIZE)
                return normalize(out[0])
            }
        }
    }
'''
s=s[:start]+replacement+s[end:]
s=s.replace('    override fun close() { session.close() }', '''    override fun close() {
        runCatching { session.close() }
        runCatching { sessionOptions.close() }
    }''', 1)

# Tracking is not useful when ML Kit contour mode is enabled; retain landmarks
# and all existing 64-marker behavior.
s=s.replace('            .enableTracking()\n',
'''            // Contours are enabled for 64-point overlays; ML Kit tracking is
            // intentionally omitted because it is not useful in contour mode.
''', 1)

# Single-pass top-two selection avoids building and sorting an intermediate list.
identify_start=s.index("    private fun identify(query: FloatArray, queryMarkers: FloatArray?): RecognitionDecision {")
identify_end=s.index("\n    private fun refreshGallery()", identify_start)
identify='''    private fun identify(query: FloatArray, queryMarkers: FloatArray?): RecognitionDecision {
        var best: Triple<StoredFaceEmbedding, Float, Float>? = null
        var bestScore = Float.NEGATIVE_INFINITY
        var secondScore = Float.NEGATIVE_INFINITY

        for (stored in faceGallery) {
            val cosine = faceEmbedder.cosineSimilarity(query, stored.embedding)
            val marker = markerSimilarity(queryMarkers, stored.markers)
            // Preserve the existing score formula and acceptance thresholds.
            val combined = if (marker >= 0f) (cosine * 0.90f + marker * 0.10f).coerceIn(-1f, 1f) else cosine
            if (combined > bestScore) {
                secondScore = bestScore
                bestScore = combined
                best = Triple(stored, cosine, marker)
            } else if (combined > secondScore) {
                secondScore = combined
            }
        }

        val winner = best ?: return RecognitionDecision(null, null, -1f, 0f, -1f, false)
        val margin = if (secondScore == Float.NEGATIVE_INFINITY) 1f else bestScore - secondScore
        val accepted = winner.second >= FACE_MATCH_COSINE_THRESHOLD &&
            bestScore >= (FACE_MATCH_COSINE_THRESHOLD - 0.025f) && margin >= FACE_MATCH_MARGIN
        return if (accepted) RecognitionDecision(
            winner.first.id, winner.first.name, winner.second, bestScore, winner.third, true
        ) else RecognitionDecision(null, null, winner.second, bestScore, winner.third, false)
    }
'''
s=s[:identify_start]+identify+s[identify_end:]

old_status='''                "%d face(s) ready  •  %d known  •  %d unknown",
                uiStates.size, matchedCount, unknownCount
'''
new_status='''                "%s  •  %d face(s) ready  •  %d known  •  %d unknown",
                faceEmbedder.executionBackend, uiStates.size, matchedCount, unknownCount
'''
if s.count(old_status)!=1:
    raise SystemExit("Live status line did not match exactly once")
s=s.replace(old_status,new_status,1)
main.write_text(s,encoding="utf-8")

build=Path("app/build.gradle.kts")
b=build.read_text(encoding="utf-8")
old_version='versionCode = 10\n        versionName = "2.1.0"'
new_version='versionCode = 11\n        versionName = "2.2.0"'
if b.count(old_version)!=1:
    raise SystemExit("Expected 2.1.0 version fields were not found")
build.write_text(b.replace(old_version,new_version,1),encoding="utf-8")
print("EdgeFace performance patch applied.")
