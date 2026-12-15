// Expo config plugin: sign Android release builds with our own key.
//
// `npx expo prebuild` regenerates mobile/android every time, so the signing
// setup lives here instead of in a checked-in build.gradle. At Gradle time the
// release build reads these environment variables:
//
//   SOLOYOLO_KEYSTORE_FILE      absolute path to the release keystore (.p12 or .jks)
//   SOLOYOLO_KEYSTORE_PASSWORD  keystore password
//   SOLOYOLO_KEY_ALIAS          key alias (ours is "soloyolo")
//   SOLOYOLO_KEY_PASSWORD       key password (same as the store password for .p12)
//
// If SOLOYOLO_KEYSTORE_FILE is unset, the release build falls back to the debug
// key, as a fresh Expo project does. CI names that APK "-debugkey".
//
// At prebuild time it also takes the Android versionCode and version name from
// SOLOYOLO_VERSION_CODE / SOLOYOLO_VERSION_NAME when they are set (CI sets them).
const { withAppBuildGradle } = require('expo/config-plugins');

const MARK = '// soloyolo: release signing';

const RELEASE_SIGNING = `
        ${MARK}
        release {
            if (System.getenv('SOLOYOLO_KEYSTORE_FILE')) {
                storeFile file(System.getenv('SOLOYOLO_KEYSTORE_FILE'))
                storePassword System.getenv('SOLOYOLO_KEYSTORE_PASSWORD')
                keyAlias System.getenv('SOLOYOLO_KEY_ALIAS')
                keyPassword System.getenv('SOLOYOLO_KEY_PASSWORD')
                if (System.getenv('SOLOYOLO_KEYSTORE_FILE').toLowerCase().endsWith('.p12')) {
                    storeType 'pkcs12'
                }
            }
        }`;

function addSigning(gradle) {
  if (gradle.includes(MARK)) return gradle;

  // 1. Add a release signing config next to the generated debug one.
  const signingOpen = /signingConfigs\s*\{/;
  if (!signingOpen.test(gradle)) {
    throw new Error('with-release-signing: no signingConfigs block in app/build.gradle');
  }
  gradle = gradle.replace(signingOpen, (m) => m + RELEASE_SIGNING);

  // 2. Point the release build type at it (only when a keystore was given).
  const releaseType = /(buildTypes\s*\{[\s\S]*?\brelease\s*\{[\s\S]*?)signingConfig\s+signingConfigs\.debug/;
  if (!releaseType.test(gradle)) {
    throw new Error('with-release-signing: release buildType has no signingConfig line to replace');
  }
  return gradle.replace(
    releaseType,
    "$1signingConfig(System.getenv('SOLOYOLO_KEYSTORE_FILE') ? signingConfigs.release : signingConfigs.debug)",
  );
}

module.exports = function withReleaseSigning(config) {
  const code = process.env.SOLOYOLO_VERSION_CODE;
  const name = process.env.SOLOYOLO_VERSION_NAME;
  if (code) config.android = { ...config.android, versionCode: parseInt(code, 10) };
  if (name) config.version = name;

  return withAppBuildGradle(config, (cfg) => {
    if (cfg.modResults.language !== 'groovy') {
      throw new Error('with-release-signing: expected a Groovy app/build.gradle');
    }
    cfg.modResults.contents = addSigning(cfg.modResults.contents);
    return cfg;
  });
};
