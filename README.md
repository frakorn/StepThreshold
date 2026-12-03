# StepThreshold — My Steps

A minimal Android step counter built with **Capacitor 8** and a native Java plugin that reads the phone's hardware `TYPE_STEP_COUNTER` sensor directly.

No account, no cloud, no ads: all data stays on the device.

## Why this app exists

Every step counter out there (Google Fit, Samsung Health, the OEM health apps…) counts **everything, all the time**. You can't pause it, you can't reset it, you can't correct it.

That's a problem when you only care about *some* steps:

- **Tracking a specific session**: a run, a walk, a hike, a workout, and nothing else.
- **Tracking a particular kind of activity**: e.g. only running steps, not the steps you take around the house.
- **Removing fake steps**: car rides on bumpy roads, cycling, bus/train vibrations, shaking the phone… all of which inflate the count.

My Steps gives you control over the counter:

- **Reset to 0** to start tracking a specific session from scratch.
- **Pause / Resume** to stop counting while you're in the car (or doing anything you don't want counted), then pick up where you left off.
- **Restore to a custom value**: if fake steps slipped in (e.g. you forgot to pause during a car ride), set the counter back to the correct number.

## Features

- **Hardware step sensor**: uses the phone's built-in step counter (low power, keeps counting even when the app is closed).
- **Start / Pause / Resume**: suspend counting at any time without losing accumulated steps.
- **Reset bottom sheet**: "Reset to 0" or set any custom starting value (restore).
- **Automatic midnight reset** (local time), with multiple triggers (timer, periodic check, return to foreground), since timers can be suspended in the background.
- **Reboot handling**: the sensor restarts from zero after a phone reboot; the app recomputes its baseline instead of producing negative values.
- **Self-healing sensor listener**: the listener is re-registered every time the app comes back to the foreground, and a watchdog re-syncs the value or re-registers the sensor if the system silently drops it (seen on aggressive battery savers such as ColorOS/realme).
- **Count-up animation**: new steps roll quickly through every number (1, 2, 3 … 10) instead of jumping.
- **Hidden diagnostics**: long-press the step number to show permission state, sensor presence, active listener, last sensor value, current baseline, time since the last event and app version.
- **Local persistence** via `localStorage`.

## How it works

`TYPE_STEP_COUNTER` reports the **total number of steps since the phone was last booted**. The app doesn't count individual events: it computes deltas:

```
steps = accumulated + (current_sensor_total - baseline)
```

- `baseline` is the sensor total at the moment the current counting segment started.
- `accumulated` holds the steps of segments already closed (pauses).
- Reset / restore sets `accumulated` to the chosen value and moves `baseline` to the current sensor total.

This way, steps taken while the app is closed are still counted when it is reopened, as long as the phone isn't rebooted.

## Project structure

```
.
├── www/
│   ├── index.html          # UI + JS logic (single page)
│   └── capacitor.js        # Capacitor runtime for the JS ↔ native bridge
├── android/
│   └── app/src/main/
│       ├── AndroidManifest.xml                         # ACTIVITY_RECOGNITION permission
│       └── java/com/personale/mysteps/
│           ├── MainActivity.java                       # registers the plugin
│           └── StepCounterPlugin.java                  # native sensor plugin
├── resources/
│   └── make-icon.py        # launcher icon generator (Pillow)
├── capacitor.config.json
└── package.json
```

### `StepCounter` plugin API

| Method / event | Description |
|---|---|
| `start()` | Requests the `ACTIVITY_RECOGNITION` permission and registers the sensor listener |
| `getTotal()` | Returns the latest sensor total (`{ value }`), waiting up to 5 s for a first reading |
| `restart()` | Re-registers the sensor listener and flushes batched events |
| `status()` | Diagnostics: permission, sensor present, listener registered, last value |
| `stop()` | Unregisters the listener |
| `steps` event | Emitted on every sensor update (`{ value }`) |

## Requirements

- Node.js 18+
- JDK 21 (e.g. Eclipse Temurin)
- Android SDK with platform 36 and build-tools (minSdk 24, targetSdk 36)
- An Android phone with a hardware step counter

## Build

```bash
npm install
npx cap sync android
cd android
./gradlew assembleDebug        # Windows: gradlew.bat assembleDebug
```

The APK is generated at `android/app/build/outputs/apk/debug/app-debug.apk`.

> If Gradle can't find the SDK, create `android/local.properties` with:
> ```
> sdk.dir=C:\\Users\\<user>\\AppData\\Local\\Android\\Sdk
> ```

### Install on the phone

```bash
adb install -r android/app/build/outputs/apk/debug/app-debug.apk
```

Or copy the APK to the phone and install it with "Install unknown apps" enabled. On first launch, grant the **Physical activity** permission.

## Icon

The launcher icon (white sneaker on a violet → teal gradient) can be regenerated with:

```bash
pip install pillow
python resources/make-icon.py apply A android/app/src/main/res
```

## Known limitations

- Counting while the app is closed relies on the hardware sensor: after a **phone reboot**, steps taken before the reboot that the app hasn't read yet are lost.
- The midnight reset happens at the first chance the app is active or returns to the foreground.
- Aggressive battery savers may kill the app overnight. Steps are still recovered from the sensor total on reopening, but for the most reliable behavior exclude the app from battery optimization (*Settings → Apps → My Steps → Battery → Allow background activity*).

## Stack

- [Capacitor](https://capacitorjs.com/) 8
- Java (native Android plugin)
- Vanilla HTML / CSS / JavaScript
