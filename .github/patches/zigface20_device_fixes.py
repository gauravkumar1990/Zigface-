from pathlib import Path

main = Path("app/src/main/java/com/zigface/app/MainActivity.kt")
s = main.read_text(encoding="utf-8")

def once(old, new, label):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{label}: expected 1 occurrence, got {n}")
    s = s.replace(old, new, 1)

# Preserve CameraX rotation alongside the raw analysis buffer.
once(
"""data class LatestFaceFrame(
    val rgb: ByteArray,
    val width: Int,
    val height: Int,
    // ML Kit-derived row: x, y, width, height, five (x,y) alignment landmarks, reserved score.
    val detection: FloatArray,
    // 64 additional ML Kit contour markers, stored as normalized x/y pairs.
    val markers: FloatArray? = null
)""",
"""data class LatestFaceFrame(
    val rgb: ByteArray,
    val width: Int,
    val height: Int,
    // ML Kit-derived row: x, y, width, height, five (x,y) alignment landmarks, reserved score.
    val detection: FloatArray,
    // 64 additional ML Kit contour markers, stored as normalized x/y pairs.
    val markers: FloatArray? = null,
    val rotationDegrees: Int = 0
)""", "frame rotation")

once(
"""    val bbox: RectF,
    val landmarks: FloatArray
)""",
"""    val bbox: RectF,
    val landmarks: FloatArray,
    val contourMarkers: FloatArray? = null
)""", "UI contour points")

once(
"""class FaceHudOverlayView(context: Context) : View(context) {
    @Volatile
    var currentStates: List<FaceRecognitionUiState> = emptyList()""",
"""class FaceHudOverlayView(context: Context) : View(context) {
    @Volatile var showContourMarkers: Boolean = false
        set(value) {
            field = value
            postInvalidateOnAnimation()
        }

    @Volatile
    var currentStates: List<FaceRecognitionUiState> = emptyList()""", "marker visibility")

once(
"""    private val landmarkPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#38BDF8")
        style = Paint.Style.FILL
    }

    override fun onDraw(canvas: Canvas) {""",
"""    private val landmarkPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#38BDF8")
        style = Paint.Style.FILL
    }
    private val contourPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#FDE047")
        style = Paint.Style.FILL
    }
    private val contourRadius = context.resources.displayMetrics.density * 2.2f

    override fun onDraw(canvas: Canvas) {""", "marker paint")

once(
"""            for (i in 0 until 5) {
                val lx = state.landmarks[i * 2]
                val ly = state.landmarks[i * 2 + 1]
                canvas.drawCircle(lx, ly, 7f, landmarkPaint)
            }

            val titleText""",
"""            for (i in 0 until 5) {
                val lx = state.landmarks[i * 2]
                val ly = state.landmarks[i * 2 + 1]
                canvas.drawCircle(lx, ly, 7f, landmarkPaint)
            }
            if (showContourMarkers) {
                val points = state.contourMarkers
                if (points != null && points.size == FACE_MARKER_FLOATS) {
                    for (i in 0 until FACE_MARKER_COUNT) {
                        canvas.drawCircle(points[i * 2], points[i * 2 + 1], contourRadius, contourPaint)
                    }
                }
            }

            val titleText""", "draw 64 marker dots")

# Add a visible marker on/off control below Camera/Flash.
once(
"""        cameraControls.addView(cameraSwitchButton)
        cameraControls.addView(torchButton)
        topCard.addView(cameraControls)

        matchScoreGauge = ProgressBar""",
"""        cameraControls.addView(cameraSwitchButton)
        cameraControls.addView(torchButton)
        topCard.addView(cameraControls)

        val markerToggle = Button(this).apply {
            text = "Show 64 facial markers"
            isAllCaps = false
            setOnClickListener {
                hudOverlay.showContourMarkers = !hudOverlay.showContourMarkers
                text = if (hudOverlay.showContourMarkers) "Hide 64 facial markers" else "Show 64 facial markers"
                statusBanner.text = if (hudOverlay.showContourMarkers) "64 facial contour markers visible" else "64 facial contour markers hidden"
            }
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                topMargin = dp(6)
            }
        }
        styleButton(markerToggle, Color.parseColor("#334155"), 12)
        topCard.addView(markerToggle)

        matchScoreGauge = ProgressBar""", "camera marker toggle")

# Restore one-shot and two-shot enrolment options.
once(
"""        bottomBar.addView(captureButton)

        val btnSqlGallery = Button(this).apply {""",
"""        bottomBar.addView(captureButton)

        val enrolRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                bottomMargin = dp(7)
            }
        }
        val oneShot = Button(this).apply {
            text = "1-Shot Save"
            isAllCaps = false
            setOnClickListener { promptEnrollDialog(twoShotMode = false) }
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply { marginEnd = dp(5) }
        }
        val twoShot = Button(this).apply {
            text = "2-Shot Save"
            isAllCaps = false
            setOnClickListener { handleTwoShotButton(this) }
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply { marginStart = dp(5) }
        }
        styleButton(oneShot, Color.parseColor("#334155"), 12)
        styleButton(twoShot, Color.parseColor("#334155"), 12)
        enrolRow.addView(oneShot)
        enrolRow.addView(twoShot)
        bottomBar.addView(enrolRow)

        val btnSqlGallery = Button(this).apply {""", "restore one/two shot buttons")

# Carry rotation with the candidate frame.
once(
"""            val markerDescriptor = faceTo64Markers(face)
            val currentFrame = LatestFaceFrame(rgbBytes, width, height, detection, markerDescriptor)""",
"""            val markerDescriptor = faceTo64Markers(face)
            val currentFrame = LatestFaceFrame(rgbBytes, width, height, detection, markerDescriptor, rotation)""",
"candidate frame rotation")

# Convert normalized ML Kit contour points to PreviewView coordinates using the same
# buffer transform as the face rectangle. These are actual 64 facial contour samples.
once(
"""            val previewLandmarks = frameLandmarks.clone()
            coordinateTransform.mapPoints(previewLandmarks)
            uiStates.add(
                FaceRecognitionUiState(
                    hasFace = true, matched = matched, identityId = identityId,
                    name = matchedName, cosineSimilarity = cosine,
                    matchScorePercent = matchPercent, latencyMs = latencyMs,
                    bbox = previewRect, landmarks = previewLandmarks
                )
            )""",
"""            val previewLandmarks = frameLandmarks.clone()
            coordinateTransform.mapPoints(previewLandmarks)
            val previewMarkers = markerDescriptor?.let { normalized ->
                FloatArray(normalized.size).also { points ->
                    val bounds = face.boundingBox
                    for (markerIndex in 0 until FACE_MARKER_COUNT) {
                        val uprightX = bounds.left + normalized[markerIndex * 2] * bounds.width()
                        val uprightY = bounds.top + normalized[markerIndex * 2 + 1] * bounds.height()
                        val bufferPoint = uprightPointToBuffer(uprightX, uprightY, width, height, rotation)
                        points[markerIndex * 2] = bufferPoint.x
                        points[markerIndex * 2 + 1] = bufferPoint.y
                    }
                    coordinateTransform.mapPoints(points)
                }
            }
            uiStates.add(
                FaceRecognitionUiState(
                    hasFace = true, matched = matched, identityId = identityId,
                    name = matchedName, cosineSimilarity = cosine,
                    matchScorePercent = matchPercent, latencyMs = latencyMs,
                    bbox = previewRect, landmarks = previewLandmarks,
                    contourMarkers = previewMarkers
                )
            )""", "map 64 contour points")

# Rotate the cropped face photo upright. Keep the unrotated RGB buffer untouched for Zig alignment.
once(
"""            val crop = Bitmap.createBitmap(full, cropLeft, cropTop, cropRight - cropLeft, cropBottom - cropTop)
            val bytes = java.io.ByteArrayOutputStream().use { out ->
                crop.compress(Bitmap.CompressFormat.JPEG, 88, out)
                out.toByteArray()
            }
            crop.recycle()
            full.recycle()
            bytes""",
"""            val rawCrop = Bitmap.createBitmap(full, cropLeft, cropTop, cropRight - cropLeft, cropBottom - cropTop)
            val rotation = ((frame.rotationDegrees % 360) + 360) % 360
            val crop = if (rotation == 0) rawCrop else {
                val upright = Bitmap.createBitmap(
                    rawCrop, 0, 0, rawCrop.width, rawCrop.height,
                    Matrix().apply { postRotate(rotation.toFloat()) }, true
                )
                if (upright !== rawCrop) rawCrop.recycle()
                upright
            }
            val bytes = java.io.ByteArrayOutputStream().use { out ->
                crop.compress(Bitmap.CompressFormat.JPEG, 90, out)
                out.toByteArray()
            }
            crop.recycle()
            full.recycle()
            bytes""", "rotate saved photo crop")

# Make both the results list and registration form height-aware.
once(
"""        val scroll = ScrollView(this).apply {
            addView(content)
            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(480))
        }""",
"""        val reviewScrollHeight = (resources.displayMetrics.heightPixels * 0.60f).toInt().coerceAtLeast(dp(240))
        val scroll = ScrollView(this).apply {
            isFillViewport = true
            clipToPadding = false
            addView(content)
            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, reviewScrollHeight)
        }""", "results scroll sizing")

once(
"""        val photo = ImageView(this).apply {
            val bitmap = candidatePhoto(candidate)
                ?: existing?.photoJpeg?.let { BitmapFactory.decodeByteArray(it, 0, it.size) }
            if (bitmap != null) setImageBitmap(bitmap)
            scaleType = ImageView.ScaleType.CENTER_CROP
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(160)).apply { bottomMargin = dp(10) }
        }""",
"""        val photo = ImageView(this).apply {
            val bitmap = candidatePhoto(candidate)
                ?: existing?.photoJpeg?.let { BitmapFactory.decodeByteArray(it, 0, it.size) }
            if (bitmap != null) setImageBitmap(bitmap)
            scaleType = ImageView.ScaleType.CENTER_CROP
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(104)).apply { bottomMargin = dp(8) }
        }""", "compact form photo")

once(
"""        val scroll = ScrollView(this).apply {
            addView(form)
            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(520))
        }""",
"""        val screenHeightPx = resources.displayMetrics.heightPixels
        val screenWidthPx = resources.displayMetrics.widthPixels
        val formScrollHeight = (screenHeightPx * 0.58f).toInt().coerceAtLeast(dp(220))
        val dialogHeight = (screenHeightPx * 0.86f).toInt().coerceAtLeast(dp(360))
        val dialogWidth = (screenWidthPx * 0.94f).toInt().coerceAtMost(dp(560))
        val scroll = ScrollView(this).apply {
            isFillViewport = true
            clipToPadding = false
            addView(form)
            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, formScrollHeight)
        }""", "form scroll sizing")

once(
"""        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val personName = name.text.toString().trim()""",
"""        dialog.setOnShowListener {
            dialog.window?.apply {
                setLayout(dialogWidth, dialogHeight)
                setGravity(Gravity.CENTER)
                setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE or
                    android.view.WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN)
            }
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val personName = name.text.toString().trim()""", "pin Register/Cancel actions")

main.write_text(s, encoding="utf-8")

build = Path("app/build.gradle.kts")
bs = build.read_text(encoding="utf-8")
old = '        versionCode = 7\n        versionName = "2.0.0"'
new = '        versionCode = 8\n        versionName = "2.0.1"'
if bs.count(old) != 1:
    raise SystemExit("Expected exactly one ZigFace 2.0.0 version block")
build.write_text(bs.replace(old, new, 1), encoding="utf-8")
print("ZigFace 2.0.1 device fixes applied.")
