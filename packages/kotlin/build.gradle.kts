import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import org.jetbrains.kotlin.gradle.tasks.KotlinCompile

plugins {
    kotlin("jvm") version "2.1.20"
}

group = "org.linkaverse"
version = "0.1.0"

repositories {
    mavenCentral()
}

dependencies {
    testImplementation(kotlin("test"))
}

java {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}

tasks.withType<KotlinCompile>().configureEach {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
        allWarningsAsErrors.set(true)
    }
}

tasks.test {
    // The catalog and comparison corpus live outside Gradle's normal source sets.
    val repo = projectDir.resolve("../..")
    inputs.files(repo.resolve("tools/sdk_probes.py"), repo.resolve("tools/build_bundle.py"),
        repo.resolve("web/bundle.json"))
    inputs.files(fileTree(repo.resolve("packages/python/linkaverse")) { include("**/*.py") })
    for (path in listOf("conformance/v1", "registry/profiles", "data/compiled/schemes")) {
        inputs.files(fileTree(repo.resolve(path)) { include("*.json") })
    }
    useJUnitPlatform()
    testLogging {
        showStandardStreams = true
    }
}
