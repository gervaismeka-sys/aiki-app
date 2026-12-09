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
        versionCode = 14
        versionName = "14"
        ndk { abiFilters += listOf("arm64-v8a", "armeabi-v7a", "x86_64") }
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
