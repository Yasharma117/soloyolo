// Expo config plugin: let the Android app talk plain HTTP.
//
// A paired phone reaches its own soloyolo at a Tailscale or home Wi-Fi address (http://100.x… or
// http://192.168…), and Android release builds refuse plain HTTP unless the manifest allows it. The
// device token, not TLS, is what keeps others out; use `tailscale serve` for HTTPS (docs/PHONE.md).
const { withAndroidManifest } = require('expo/config-plugins');

module.exports = function withCleartext(config) {
  return withAndroidManifest(config, (cfg) => {
    cfg.modResults.manifest.application[0].$['android:usesCleartextTraffic'] = 'true';
    return cfg;
  });
};
