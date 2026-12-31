# WakTrainerDeviceTest (personal Apple development team)

This scheme runs the real **AuthenticationRootView** and account-scoped workout flows without requesting the restricted Access Wi-Fi Information entitlement. The existing WakTrainer and WakTrainerDemo targets are unchanged.

## Build and install

1. Merge this PR and update local main, or check out this PR branch for testing before merge.
2. Keep Mac and iPhone on the same trusted Wi-Fi. Start TrisAuthenticationServer on port 8080 and WakTrainerServer on port 8081 with `--hostname 0.0.0.0`.
3. The DeviceTest build generates its Info.plist in Xcode derived files using the build Mac’s current private Wi-Fi IPv4 address for both servers. Do not edit or commit a machine-specific IP. If DHCP changes that address, rebuild and run the app again. Simulator builds use loopback and do not inspect the host network. If the physical-device build Mac is not on the trusted development Wi-Fi, it fails with an actionable error instead of silently falling back to a stale address. For an explicitly verified private IPv4 address (for example, a wired development Mac), set the optional `WAKTRAINER_DEVICE_TEST_HOST` Xcode build setting locally. Use only dedicated development accounts over this HTTP connection.
4. Open `WakTrainer.xcodeproj`, choose the `WakTrainerDeviceTest` scheme and a physical iPhone, select your own personal development team, and run.
5. Sign in online with **Auto Login enabled**, use Profile to activate Local Only, stop both servers, terminate and relaunch the app, then record a workout and check the calendar/reports.
6. Restart servers and select Server mode to test pending upload retries.

## Boundaries

- Uses the device-test bundle ID `com.tris.WakTrainerDeviceTest`. Its app container and authentication persistence are separate from the regular WakTrainer and Demo installations.
- Uses the existing Demo entitlements (HealthKit only); no Wi-Fi Information entitlement.
- Uses the DemoWiFiProvider only for the Wi-Fi-dependent place-recognition feature; **not** the Demo authentication bypass.
- Does not embed a workout widget extension in this target. Live Activity / widget verification requires a separate signing-capability review.
- The device-test Info.plist temporarily allows HTTP for local development, **never** use this configuration as a distribution or production build.
- CI tests simulator compilation. Physical signing, LAN connectivity, backend-off session restoration and workout sync require manual device verification.
