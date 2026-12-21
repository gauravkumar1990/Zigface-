from pathlib import Path

path = Path("app/src/main/java/com/zigface/app/MainActivity.kt")
source = path.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one match, found {count}")
    source = source.replace(old, new, 1)

replace_once(
    "import android.os.Bundle\nimport android.os.SystemClock",
    "import android.os.Bundle\nimport android.os.Handler\nimport android.os.Looper\nimport android.os.SystemClock",
    "Handler imports"
)

pending_model = """data class PendingAttendanceRecord(
    val cooldownKey: String,
    val identityId: Int,
    val name: String,
    val matched: Boolean,
    val matchScorePercent: Float,
    val cosineSimilarity: Float,
    val latencyMs: Float
)

"""
replace_once(
    "class FaceHudOverlayView(context: Context) : View(context) {",
    pending_model + "class FaceHudOverlayView(context: Context) : View(context) {",
    "pending record model"
)

replace_once(
    """    // One independent 20-second cooldown per enrolled identity or ML Kit unknown-face track.
    private val lastLoggedAtByKey = HashMap<String, Long>()
    private val logCooldownMs = 20_000L
""",
    """    // Confirmed identities are held off for 20 seconds before another review.
    private val lastLoggedAtByKey = HashMap<String, Long>()
    private val logCooldownMs = 20_000L
    @Volatile private var attendanceReviewActive = false
    private val attendanceHandler = Handler(Looper.getMainLooper())
    private var attendanceCountdownRunnable: Runnable? = null
    private var attendanceDialog: AlertDialog? = null
    private var cameraProvider: ProcessCameraProvider? = null
""",
    "attendance state"
)

replace_once(
    "            val provider = cameraProviderFuture.get()\n",
    "            val provider = cameraProviderFuture.get()\n            cameraProvider = provider\n",
    "camera provider ref"
)

replace_once(
    """    private fun processCameraFrame(imageProxy: ImageProxy) {
        try {
""",
    """    private fun processCameraFrame(imageProxy: ImageProxy) {
        if (attendanceReviewActive) {
            imageProxy.close()
            return
        }
        try {
""",
    "camera analyzer pause"
)

replace_once(
    """    private fun processDetectedFaces(imageProxy: ImageProxy, faces: List<Face>) {
        if (faces.isEmpty()) {
""",
    """    private fun processDetectedFaces(imageProxy: ImageProxy, faces: List<Face>) {
        if (attendanceReviewActive) return
        if (faces.isEmpty()) {
""",
    "queued detections gate"
)

replace_once(
    "        val uiStates = ArrayList<FaceRecognitionUiState>(orderedFaces.size)\n",
    "        val uiStates = ArrayList<FaceRecognitionUiState>(orderedFaces.size)\n        val pendingAttendance = LinkedHashMap<String, PendingAttendanceRecord>()\n",
    "pending multi-face rows"
)

old_logging = """            // Known people get a per-database-ID cooldown. Unknown people use ML Kit's
            // stable face tracking ID, so one unknown face does not suppress other faces.
            val unknownTrackKey = face.trackingId?.toString() ?: run {
                val centerX = ((detection[0] + detection[2] * 0.5f).toInt() / 32)
                val centerY = ((detection[1] + detection[3] * 0.5f).toInt() / 32)
                "$centerX:$centerY"
            }
            val logKey = if (matched) "person:$identityId" else "unknown:$unknownTrackKey"
            val lastLoggedAt = lastLoggedAtByKey[logKey] ?: Long.MIN_VALUE
            if (lastLoggedAt == Long.MIN_VALUE || nowElapsed - lastLoggedAt >= logCooldownMs) {
                sqlHelper.insertRecognitionLog(
                    if (matched) identityId else 0,
                    if (matched) matchedName else "Unknown",
                    matchPercent,
                    cosine,
                    latencyMs
                )
                lastLoggedAtByKey[logKey] = nowElapsed
                if (lastLoggedAtByKey.size > 256) {
                    val staleBefore = nowElapsed - 120_000L
                    val staleKeys = lastLoggedAtByKey.filterValues { it < staleBefore }.keys.toList()
                    staleKeys.forEach { lastLoggedAtByKey.remove(it) }
                }
            }
"""
new_logging = """            // Each detected face becomes a review candidate. SQLite is not written here.
            val unknownTrackKey = face.trackingId?.toString() ?: run {
                val centerX = ((detection[0] + detection[2] * 0.5f).toInt() / 32)
                val centerY = ((detection[1] + detection[3] * 0.5f).toInt() / 32)
                "$centerX:$centerY"
            }
            val logKey = if (matched) "person:$identityId" else "unknown:$unknownTrackKey"
            val lastLoggedAt = lastLoggedAtByKey[logKey]
            if (lastLoggedAt == null || nowElapsed - lastLoggedAt >= logCooldownMs) {
                if (!pendingAttendance.containsKey(logKey)) {
                    pendingAttendance[logKey] = PendingAttendanceRecord(
                        cooldownKey = logKey,
                        identityId = if (matched) identityId else 0,
                        name = if (matched) matchedName else "Unknown",
                        matched = matched,
                        matchScorePercent = matchPercent,
                        cosineSimilarity = cosine,
                        latencyMs = latencyMs
                    )
                }
            }
"""
replace_once(old_logging, new_logging, "remove automatic SQLite inserts")

replace_once(
    r"""        runOnUiThread {
            matchScoreGauge.progress = (bestVisibleScore * 10f).toInt().coerceIn(0, 1000)
            addPersonButton.visibility = if (unknownEnrollCandidate != null) View.VISIBLE else View.GONE
            statusBanner.text = String.format(
                Locale.getDefault(),
                "Faces: %d • Known: %d • Unknown: %d • %.1f ms",
                uiStates.size,
                matchedCount,
                unknownCount,
                mostRecentLatency
            )
        }
    }

    private fun promptEnrollDialog(twoShotMode: Boolean) {
""",
    r"""        runOnUiThread {
            matchScoreGauge.progress = (bestVisibleScore * 10f).toInt().coerceIn(0, 1000)
            addPersonButton.visibility = if (unknownEnrollCandidate != null) View.VISIBLE else View.GONE
            statusBanner.text = String.format(
                Locale.getDefault(),
                "Faces: %d • Known: %d • Unknown: %d • %.1f ms",
                uiStates.size,
                matchedCount,
                unknownCount,
                mostRecentLatency
            )
        }

        if (!attendanceReviewActive && pendingAttendance.isNotEmpty()) {
            attendanceReviewActive = true
            val frozenRgb = rgbBytes.clone()
            val reviewRecords = pendingAttendance.values.toList()
            runOnUiThread {
                beginAttendanceReview(frozenRgb, width, height, rotation, reviewRecords)
            }
        }
    }

    private fun beginAttendanceReview(
        rgb: ByteArray,
        width: Int,
        height: Int,
        rotationDegrees: Int,
        records: List<PendingAttendanceRecord>
    ) {
        activeCamera?.cameraControl?.enableTorch(false)
        cameraProvider?.unbindAll()
        activeCamera = null
        torchEnabled = false
        updateCameraControlLabels()
        hudOverlay.currentStates = emptyList()
        if (::addPersonButton.isInitialized) addPersonButton.visibility = View.GONE
        statusBanner.text = "Camera paused • Review detected people"

        val snapshot = createAttendanceSnapshot(rgb, width, height, rotationDegrees)
        val density = resources.displayMetrics.density
        fun dp(value: Int): Int = (value * density).toInt()

        val content = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(16), dp(8), dp(16), dp(8))
        }
        val frozenFrameView = ImageView(this).apply {
            setImageBitmap(snapshot)
            scaleType = ImageView.ScaleType.FIT_CENTER
            adjustViewBounds = true
            maxHeight = dp(240)
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                dp(220)
            )
        }
        content.addView(frozenFrameView)

        val peopleDetails = records.mapIndexed { index, record ->
            val status = if (record.matched) "RECOGNIZED" else "UNKNOWN"
            val score = String.format(Locale.getDefault(), "%.1f%%", record.matchScorePercent)
            val cosine = String.format(Locale.getDefault(), "%.3f", record.cosineSimilarity)
            val latency = String.format(Locale.getDefault(), "%.1f ms", record.latencyMs)
            (index + 1).toString() + ". " + status + " • " + record.name +
                "\nID: #" + record.identityId + " • Similarity: " + score +
                " • Cosine: " + cosine + " • " + latency
        }.joinToString("\n\n")

        val detailsView = TextView(this).apply {
            text = peopleDetails
            setTextColor(Color.WHITE)
            textSize = 15f
            setPadding(0, dp(12), 0, dp(12))
        }
        val detailsScroll = ScrollView(this).apply {
            addView(detailsView)
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                dp(150)
            )
        }
        content.addView(detailsScroll)

        val countdownView = TextView(this).apply {
            text = "Review the frozen frame. OK will become available in 20 seconds."
            setTextColor(Color.parseColor("#F59E0B"))
            textSize = 14f
            setPadding(0, dp(8), 0, dp(8))
        }
        content.addView(countdownView)

        val dialog = AlertDialog.Builder(this)
            .setTitle("Confirm detected people")
            .setView(content)
            .setPositiveButton("OK (20)", null)
            .setNegativeButton("Cancel", null)
            .setCancelable(false)
            .create()

        attendanceDialog = dialog
        dialog.setOnShowListener {
            val okButton = dialog.getButton(AlertDialog.BUTTON_POSITIVE)
            val cancelButton = dialog.getButton(AlertDialog.BUTTON_NEGATIVE)
            var secondsRemaining = 20
            okButton.isEnabled = false

            val countdown = object : Runnable {
                override fun run() {
                    secondsRemaining--
                    if (secondsRemaining <= 0) {
                        countdownView.text = "20-second review complete. Tap OK to add these records to SQLite."
                        okButton.text = "OK — Save to SQLite"
                        okButton.isEnabled = true
                        attendanceCountdownRunnable = null
                    } else {
                        countdownView.text = "Camera is paused. Save becomes available in " +
                            secondsRemaining + " seconds."
                        okButton.text = "OK (" + secondsRemaining + ")"
                        attendanceHandler.postDelayed(this, 1_000L)
                    }
                }
            }
            attendanceCountdownRunnable = countdown
            attendanceHandler.postDelayed(countdown, 1_000L)

            cancelButton.setOnClickListener {
                resumeCameraAfterAttendance("Review cancelled • Camera ready")
            }
            okButton.setOnClickListener {
                if (secondsRemaining > 0) return@setOnClickListener
                try {
                    records.forEach { record ->
                        sqlHelper.insertRecognitionLog(
                            record.identityId,
                            record.name,
                            record.matchScorePercent,
                            record.cosineSimilarity,
                            record.latencyMs
                        )
                        lastLoggedAtByKey[record.cooldownKey] = SystemClock.elapsedRealtime()
                    }
                    val savedCount = records.size
                    Toast.makeText(
                        this,
                        savedCount.toString() + " recognition record(s) saved to SQLite",
                        Toast.LENGTH_LONG
                    ).show()
                    resumeCameraAfterAttendance("Saved " + savedCount + " record(s) • Camera ready")
                } catch (error: Exception) {
                    Toast.makeText(
                        this,
                        "SQLite save failed: " + (error.message ?: "unknown error"),
                        Toast.LENGTH_LONG
                    ).show()
                    resumeCameraAfterAttendance("SQLite save failed • Camera ready")
                }
            }
        }
        dialog.setOnDismissListener {
            if (!snapshot.isRecycled) snapshot.recycle()
        }
        dialog.show()
    }

    private fun createAttendanceSnapshot(
        rgb: ByteArray,
        width: Int,
        height: Int,
        rotationDegrees: Int
    ): Bitmap {
        require(width > 0 && height > 0 && rgb.size >= width * height * 3) {
            "Invalid frozen camera frame"
        }
        val pixels = IntArray(width * height)
        var offset = 0
        for (index in pixels.indices) {
            val red = rgb[offset++].toInt() and 0xff
            val green = rgb[offset++].toInt() and 0xff
            val blue = rgb[offset++].toInt() and 0xff
            pixels[index] = Color.rgb(red, green, blue)
        }
        val raw = Bitmap.createBitmap(pixels, width, height, Bitmap.Config.ARGB_8888)
        if (rotationDegrees % 360 == 0) return raw
        val matrix = Matrix().apply { postRotate(rotationDegrees.toFloat()) }
        val rotated = Bitmap.createBitmap(raw, 0, 0, width, height, matrix, true)
        if (rotated !== raw) raw.recycle()
        return rotated
    }

    private fun resumeCameraAfterAttendance(message: String) {
        attendanceCountdownRunnable?.let { attendanceHandler.removeCallbacks(it) }
        attendanceCountdownRunnable = null
        val dialog = attendanceDialog
        attendanceDialog = null
        dialog?.dismiss()
        attendanceReviewActive = false
        latestDetectedFrame = null
        cachedPreviewOutputTransform = null
        hudOverlay.currentStates = emptyList()
        statusBanner.text = message
        if (!isFinishing && !isDestroyed) startCameraPipeline()
    }

    private fun promptEnrollDialog(twoShotMode: Boolean) {
""",
    "frozen review dialog and camera resume"
)

replace_once(
    """            text = "$logCount records shown • Each known person and each tracked unknown face is logged at most once every 20 seconds."
""",
    """            text = "$logCount records shown • Recognition is saved only after the 20-second review and OK confirmation."
""",
    "SQLite footer"
)

replace_once(
    """    override fun onDestroy() {
        super.onDestroy()
        activeCamera?.cameraControl?.enableTorch(false)
        torchEnabled = false
        cameraExecutor.shutdown()
""",
    """    override fun onDestroy() {
        super.onDestroy()
        attendanceCountdownRunnable?.let { attendanceHandler.removeCallbacks(it) }
        attendanceCountdownRunnable = null
        attendanceDialog?.dismiss()
        attendanceDialog = null
        cameraProvider?.unbindAll()
        activeCamera?.cameraControl?.enableTorch(false)
        torchEnabled = false
        cameraExecutor.shutdown()
""",
    "cleanup"
)

path.write_text(source, encoding="utf-8")
for marker in [
    "attendanceReviewActive",
    "beginAttendanceReview",
    "createAttendanceSnapshot",
    "resumeCameraAfterAttendance",
    "OK — Save to SQLite",
]:
    if marker not in source:
        raise SystemExit("Missing patch marker: " + marker)
print("20-second multi-face attendance confirmation patch applied.")
