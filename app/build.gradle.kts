import java.io.File
import java.net.URI

plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

android {
    namespace = "de.mathelogik.aiki"
    compileSdk = 34
    defaultConfig {
        applicationId = "de.mathelogik.aiki14"
        minSdk = 24
        targetSdk = 34
        versionCode = 25
        versionName = "19.1"
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

chaquopy {
    defaultConfig { version = "3.12" }
}

dependencies {
    implementation("androidx.webkit:webkit:1.11.0")
}

// Runde Schriften (OFL) beim Bauen aus dem Google-Fonts-Archiv holen.
val holeSchriften by tasks.registering {
    doLast {
        val dir = file("src/main/assets/fonts")
        dir.mkdirs()
        val base = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
        val fonts = mapOf(
            "Fredoka.ttf" to "fredoka/Fredoka%5Bwdth,wght%5D.ttf",
            "Caveat.ttf" to "caveat/Caveat%5Bwght%5D.ttf",
            "Andika-Regular.ttf" to "andika/Andika-Regular.ttf",
            "Andika-Bold.ttf" to "andika/Andika-Bold.ttf",
            "PatrickHand-Regular.ttf" to "patrickhand/PatrickHand-Regular.ttf"
        )
        for ((name, path) in fonts) {
            val target = File(dir, name)
            if (target.exists() && target.length() > 1000) continue
            try {
                val bytes: ByteArray = URI(base + path).toURL().readBytes()
                target.writeBytes(bytes)
                println("Schrift geladen: " + name + " (" + bytes.size + " Bytes)")
            } catch (e: Exception) {
                println("Schrift fehlt: " + name + " (" + e.message + ")")
                target.delete()
            }
        }
    }
}
tasks.named("preBuild") { dependsOn(holeSchriften) }
