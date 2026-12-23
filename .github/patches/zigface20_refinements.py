from pathlib import Path

path = Path("app/src/main/java/com/zigface/app/MainActivity.kt")
source = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one match, found {count}")
    source = source.replace(old, new, 1)

replace_once(
    """    private fun buildContentView(): View {
        val root = FrameLayout(this).apply {""",
    """    private fun buildContentView(): View {
        val density = resources.displayMetrics.density
        fun dp(value: Int): Int = (value * density).toInt()
        fun roundedSurface(color: Int, radiusDp: Int, stroke: Int? = null) =
            android.graphics.drawable.GradientDrawable().apply {
                setColor(color)
                cornerRadius = dp(radiusDp).toFloat()
                if (stroke != null) setStroke(dp(1), stroke)
            }
        fun styleButton(button: Button, color: Int, radiusDp: Int = 14) {
            button.background = roundedSurface(color, radiusDp, Color.parseColor("#334155"))
            button.setTextColor(Color.WHITE)
            button.isAllCaps = false
            button.minHeight = dp(46)
            button.elevation = dp(2).toFloat()
        }

        val root = FrameLayout(this).apply {""",
    "responsive UI helpers"
)

replace_once(
    """            setBackgroundColor(Color.BLACK)
        }

        previewView = PreviewView(this).apply {""",
    """            setBackgroundColor(Color.parseColor("#07111F"))
        }

        previewView = PreviewView(this).apply {""",
    "camera background"
)

replace_once(
    """            setPadding(36, 48, 36, 28)
            setBackgroundColor(Color.parseColor("#CC0F172A"))
            layoutParams = FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.TOP)""",
    """            setPadding(dp(18), dp(16), dp(18), dp(14))
            background = roundedSurface(Color.parseColor("#E8111C2E"), 22, Color.parseColor("#34465D"))
            layoutParams = FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.TOP).apply {
                setMargins(dp(14), dp(16), dp(14), 0)
            }""",
    "top surface"
)

replace_once(
    """            text = "ML Kit Detection • MobileFaceNet Recognition • SQLite Ready"
            setTextColor(Color.WHITE)
            textSize = 15f
            typeface = Typeface.MONOSPACE""",
    """            text = "ZigFace 2.0  •  MobileFaceNet + 64 markers  •  SQLite"
            setTextColor(Color.WHITE)
            textSize = 13f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)""",
    "header"
)

replace_once(
    """        cameraControls.addView(cameraSwitchButton)
        cameraControls.addView(torchButton)""",
    """        styleButton(cameraSwitchButton, Color.parseColor("#26364C"))
        styleButton(torchButton, Color.parseColor("#26364C"))
        cameraControls.addView(cameraSwitchButton)
        cameraControls.addView(torchButton)""",
    "camera controls"
)

replace_once(
    """        matchScoreGauge = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = 1000
            progress = 0
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 18).apply { topMargin = 14 }
        }""",
    """        matchScoreGauge = ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal).apply {
            max = 1000
            progress = 0
            progressTintList = android.content.res.ColorStateList.valueOf(Color.parseColor("#2DD4BF"))
            progressBackgroundTintList = android.content.res.ColorStateList.valueOf(Color.parseColor("#334155"))
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(7)).apply { topMargin = dp(12) }
        }""",
    "score gauge"
)

replace_once(
    """            setPadding(18, 12, 18, 30)
            setBackgroundColor(Color.parseColor("#DD0F172A"))
            layoutParams = FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM)""",
    """            setPadding(dp(16), dp(12), dp(16), dp(18))
            background = roundedSurface(Color.parseColor("#E8111C2E"), 22, Color.parseColor("#34465D"))
            layoutParams = FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM).apply {
                setMargins(dp(14), 0, dp(14), dp(14))
            }""",
    "bottom surface"
)

replace_once(
    """            text = "CAPTURE & RECOGNIZE"
            isAllCaps = false
            textSize = 17f
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.parseColor("#0F766E"))
            setPadding(18, 18, 18, 18)""",
    """            text = "Capture & Review"
            isAllCaps = false
            textSize = 16f
            setTextColor(Color.WHITE)
            background = roundedSurface(Color.parseColor("#0F8A81"), 16)
            setPadding(dp(18), dp(14), dp(18), dp(14))
            minHeight = dp(54)
            elevation = dp(3).toFloat()""",
    "capture button"
)

replace_once(
    """            text = "People Directory  •  SQLite Logs"
            isAllCaps = false
            setOnClickListener { showSqlDatabaseDialog() }
        }
        bottomBar.addView(btnSqlGallery)""",
    """            text = "People Directory  ·  Recognition Logs"
            isAllCaps = false
            setOnClickListener { showSqlDatabaseDialog() }
        }
        styleButton(btnSqlGallery, Color.parseColor("#26364C"), 14)
        bottomBar.addView(btnSqlGallery)""",
    "directory button"
)

replace_once(
    """        val summary = TextView(this).apply {
            text = "${candidates.size} face(s) detected. Choose an action for every person."
            setTextColor(Color.WHITE)
            textSize = 14f
            setPadding(0, 0, 0, dp(10))
        }""",
    """        val summary = TextView(this).apply {
            text = if (candidates.size == 1) "1 person detected · Confirm the result below" else "Multiple people detected · Complete each row below"
            setTextColor(Color.WHITE)
            textSize = 14f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
            setPadding(dp(12), dp(12), dp(12), dp(12))
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(Color.parseColor("#1E334A"))
                cornerRadius = dp(14).toFloat()
            }
        }""",
    "review summary"
)

replace_once(
    """                setPadding(dp(10), dp(10), dp(10), dp(10))
                setBackgroundColor(Color.parseColor(if (index % 2 == 0) "#172033" else "#202D43"))
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = dp(8)
                }""",
    """                setPadding(dp(10), dp(10), dp(10), dp(10))
                background = android.graphics.drawable.GradientDrawable().apply {
                    setColor(if (index % 2 == 0) Color.parseColor("#17263A") else Color.parseColor("#1B2B40"))
                    cornerRadius = dp(16).toFloat()
                    setStroke(dp(1), Color.parseColor("#34465D"))
                }
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {
                    bottomMargin = dp(9)
                }""",
    "review row cards"
)

replace_once(
    """                            profile.mobileNumber.takeIf { it.isNotBlank() },
                            profile.address.takeIf { it.isNotBlank() },""",
    """                            profile.demographicDetails.takeIf { it.isNotBlank() },
                            profile.mobileNumber.takeIf { it.isNotBlank() },
                            profile.address.takeIf { it.isNotBlank() },""",
    "show saved demographics"
)

replace_once(
    """                text = String.format(Locale.getDefault(), "%s  •  %.1f%%  •  cosine %.3f  •  64 markers %s",
                    if (candidate.matched) "MATCHED #${candidate.identityId}" else "NOT IN DATABASE",
                    candidate.matchScore * 100f, candidate.cosine,
                    if (candidate.markerSimilarity >= 0f) "available" else "not available")""",
    """                text = String.format(Locale.getDefault(), "%s  ·  %.1f%%  ·  cosine %.3f  ·  64 contour markers %s",
                    if (candidate.matched) "MATCHED" else "NOT IN DATABASE",
                    candidate.matchScore * 100f, candidate.cosine,
                    if (candidate.markerSimilarity >= 0f) "ready" else "unavailable")""",
    "64 marker result label"
)

replace_once(
    """            val action = Button(this).apply {
                isAllCaps = false
                text = if (candidate.matched) "Add to Log" else "Add Person"
                setOnClickListener {""",
    """            val action = Button(this).apply {
                isAllCaps = false
                text = if (candidate.matched) "Add to Log" else "Add Person"
                minHeight = dp(42)
                background = android.graphics.drawable.GradientDrawable().apply {
                    setColor(if (candidate.matched) Color.parseColor("#0F766E") else Color.parseColor("#B45309"))
                    cornerRadius = dp(12).toFloat()
                }
                setTextColor(Color.WHITE)
                setOnClickListener {""",
    "row action button"
)

replace_once(
    """                val queueButton = Button(this).apply {
                    text = "Add to Queue"
                    isAllCaps = false
                    setOnClickListener {""",
    """                val queueButton = Button(this).apply {
                    text = "Add to Queue"
                    isAllCaps = false
                    minHeight = dp(42)
                    background = android.graphics.drawable.GradientDrawable().apply {
                        setColor(Color.parseColor("#334155"))
                        cornerRadius = dp(12).toFloat()
                    }
                    setTextColor(Color.WHITE)
                    setOnClickListener {""",
    "queue button"
)

replace_once(
    """                setBackgroundColor(Color.parseColor("#253247"))
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {""",
    """                background = android.graphics.drawable.GradientDrawable().apply {
                    setColor(Color.parseColor("#253247"))
                    cornerRadius = dp(10).toFloat()
                    setStroke(dp(1), Color.parseColor("#40536B"))
                }
                layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply {""",
    "profile input fields"
)

path.write_text(source, encoding="utf-8")
print(f"Updated {path} with ZigFace 2.0 UI refinements")


build_path = Path("app/build.gradle.kts")
build_source = build_path.read_text(encoding="utf-8")
old_version = '        versionCode = 6\n        versionName = "1.4.0-multiface-camera"'
new_version = '        versionCode = 7\n        versionName = "2.0.0"'
if build_source.count(old_version) != 1:
    raise SystemExit("Expected the ZigFace 1.4 app version block exactly once")
build_path.write_text(build_source.replace(old_version, new_version, 1), encoding="utf-8")
print("Set Android versionCode=7, versionName=2.0.0")
