from pathlib import Path

main = Path("app/src/main/java/com/zigface/app/MainActivity.kt")
source = main.read_text(encoding="utf-8")

old = """        val scroll = ScrollView(this).apply {
            isFillViewport = true
            clipToPadding = false
            addView(form)
            layoutParams = ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, formScrollHeight)
        }
        val dialog = AlertDialog.Builder(this)
            .setTitle(if (isNewPerson) "Add Person to Database" else "Person Details • Add to Queue")
            .setMessage("Face profile: ${if (candidate.matched) "#${candidate.identityId}" else "new person"}")
            .setView(scroll)
            .setPositiveButton("Register", null)
            .setNegativeButton("Cancel", null)
            .create()
        dialog.setOnShowListener {
            dialog.window?.apply {
                setLayout(dialogWidth, dialogHeight)
                setGravity(Gravity.CENTER)
                setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE or
                    android.view.WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN)
            }
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener {
                val personName = name.text.toString().trim()
                if (personName.isEmpty()) {
                    name.error = "Enter the person's name"
                    return@setOnClickListener
                }
                try {
                    val embedding = if (isNewPerson) createEmbedding(candidate.frame)
                        ?: throw IllegalStateException("Face could not be aligned. Capture the full face again.") else null
                    val faceId = if (isNewPerson) sqlHelper.upsertFaceEmbedding(
                        personName, 1, faceQuality(candidate.frame), 1f,
                        embedding!!, candidate.frame.markers
                    ) else candidate.identityId
                    if (!isNewPerson && personName != candidate.name) sqlHelper.updateEnrolledFaceName(faceId, personName)
                    val photoBytes = createFacePhotoJpeg(candidate.frame) ?: existing?.photoJpeg
                    sqlHelper.savePersonProfile(
                        PersonProfile(
                            faceId, personName, gender.text.toString().trim(), age.text.toString().trim(),
                            demographic.text.toString().trim(), address.text.toString().trim(),
                            mobile.text.toString().trim(), diagnosis.text.toString().trim(), photoBytes
                        )
                    )
                    Toast.makeText(this, "${personName} registered • Person ID #${faceId}", Toast.LENGTH_LONG).show()
                    dialog.dismiss()
                    onSaved()
                } catch (error: Exception) {
                    Toast.makeText(this, "Could not register person: ${error.message}", Toast.LENGTH_LONG).show()
                }
            }
        }
        dialog.show()
"""
new = """        // Keep the form fields scrollable while the Register and Cancel actions stay fixed.
        val scroll = ScrollView(this).apply {
            isFillViewport = true
            clipToPadding = false
            addView(form)
            layoutParams = LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f
            )
        }
        val formRoot = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), dp(4), dp(12), dp(10))
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                (dialogHeight - dp(76)).coerceAtLeast(dp(260))
            )
        }
        val formHint = TextView(this).apply {
            text = "Face: ${if (candidate.matched) "matched person #${candidate.identityId}" else "new person"}  •  Complete patient details, then tap Register Patient."
            setTextColor(Color.LTGRAY)
            textSize = 13f
            setPadding(dp(6), dp(4), dp(6), dp(10))
        }
        formRoot.addView(formHint)
        formRoot.addView(scroll)

        val actionRow = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            setPadding(0, dp(10), 0, 0)
        }
        val cancelAction = Button(this).apply {
            text = "Cancel"
            isAllCaps = false
            minHeight = dp(48)
            setTextColor(Color.WHITE)
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(Color.parseColor("#475569"))
                cornerRadius = dp(12).toFloat()
            }
            layoutParams = LinearLayout.LayoutParams(0, dp(48), 1f).apply {
                marginEnd = dp(8)
            }
        }
        val registerAction = Button(this).apply {
            text = "Register Patient"
            isAllCaps = false
            minHeight = dp(48)
            setTextColor(Color.WHITE)
            textSize = 15f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
            background = android.graphics.drawable.GradientDrawable().apply {
                setColor(Color.parseColor("#0F8A81"))
                cornerRadius = dp(12).toFloat()
            }
            layoutParams = LinearLayout.LayoutParams(0, dp(48), 1.6f)
        }
        actionRow.addView(cancelAction)
        actionRow.addView(registerAction)
        formRoot.addView(actionRow)

        val dialog = AlertDialog.Builder(this)
            .setTitle(if (isNewPerson) "Add Person to Database" else "Patient Registration")
            .setView(formRoot)
            .create()

        cancelAction.setOnClickListener { dialog.dismiss() }
        registerAction.setOnClickListener {
            val personName = name.text.toString().trim()
            if (personName.isEmpty()) {
                name.error = "Enter the patient's name"
                name.requestFocus()
                return@setOnClickListener
            }
            try {
                val embedding = if (isNewPerson) createEmbedding(candidate.frame)
                    ?: throw IllegalStateException("Face could not be aligned. Capture the full face again.") else null
                val faceId = if (isNewPerson) sqlHelper.upsertFaceEmbedding(
                    personName, 1, faceQuality(candidate.frame), 1f,
                    embedding!!, candidate.frame.markers
                ) else candidate.identityId
                if (!isNewPerson && personName != candidate.name) sqlHelper.updateEnrolledFaceName(faceId, personName)
                val photoBytes = createFacePhotoJpeg(candidate.frame) ?: existing?.photoJpeg
                sqlHelper.savePersonProfile(
                    PersonProfile(
                        faceId, personName, gender.text.toString().trim(), age.text.toString().trim(),
                        demographic.text.toString().trim(), address.text.toString().trim(),
                        mobile.text.toString().trim(), diagnosis.text.toString().trim(), photoBytes
                    )
                )
                Toast.makeText(this, "${personName} registered • Person ID #${faceId}", Toast.LENGTH_LONG).show()
                dialog.dismiss()
                onSaved()
            } catch (error: Exception) {
                Toast.makeText(this, "Could not register person: ${error.message}", Toast.LENGTH_LONG).show()
            }
        }

        dialog.setOnShowListener {
            dialog.window?.apply {
                setLayout(dialogWidth, dialogHeight)
                setGravity(Gravity.CENTER)
                setSoftInputMode(android.view.WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE or
                    android.view.WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN)
            }
        }
        dialog.show()
"""
if source.count(old) != 1:
    raise SystemExit(f"Registration form block: expected one match, found {source.count(old)}")
source = source.replace(old, new, 1)
main.write_text(source, encoding="utf-8")

build = Path("app/build.gradle.kts")
bs = build.read_text(encoding="utf-8")
old_version = '        versionCode = 8\n        versionName = "2.0.1"'
new_version = '        versionCode = 9\n        versionName = "2.0.2"'
if bs.count(old_version) != 1:
    raise SystemExit("Expected exactly one ZigFace 2.0.1 version block")
build.write_text(bs.replace(old_version, new_version, 1), encoding="utf-8")
print("ZigFace 2.0.2 explicit Register Patient footer applied.")
