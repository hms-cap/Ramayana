# Itihāsa — Android Trusted Web Activity (TWA)

Thin Android wrapper (~1.5 MB) around the live Itihāsa PWA (`https://ramayana-blond.vercel.app/`).
The web app remains the single source of truth — every Vercel release updates the Android app automatically with zero duplicate UI code.

- **Package ID:** `io.github.hmscap.itihasa`
- **Target SDK:** Android 15 (API 35, `compileSdk 36`), **Min SDK:** Android 7.0 (API 24)
- **Version:** Synced automatically from [`site/static/version.js`](../site/static/version.js)
- **Privacy Policy URL:** `https://ramayana-blond.vercel.app/privacy/`
- **Digital Asset Links:** `https://ramayana-blond.vercel.app/.well-known/assetlinks.json`
- **Native extras:** Adaptive launcher icon, branded splash screen, App Links (`https://ramayana-blond.vercel.app/...` opens in-app), and 4 home-screen long-press shortcuts (Gītā, Stotras, Search, Saved).

---

## Option 1 — Share with a Test Audience via Direct APK (\$0, fastest)

Best for 5–50 testers without setting up a Google Play Developer account yet.

1. **Generate your release signing key and sync `assetlinks.json`:**
   ```bash
   ./android/scripts/setup-signing.sh
   ```
   This creates `android/itihasa-release.keystore` (gitignored — back it up safely!) and writes its SHA-256 certificate fingerprint into `site/.well-known/assetlinks.json`.

2. **Deploy the updated `assetlinks.json` to Vercel:**
   Commit `site/.well-known/assetlinks.json`, push to `main`, and trigger a Vercel deploy (either via a release bump in `site/static/version.js` or **Redeploy** in the Vercel dashboard).
   Verify it is live at:
   `https://ramayana-blond.vercel.app/.well-known/assetlinks.json`

3. **Build the signed APK:**
   ```bash
   cd android
   ./gradlew assembleRelease
   ```
   Output: `android/app/build/outputs/apk/release/app-release.apk`

4. **Send the APK to your testers:**
   Testers tap the APK on Android (allow *Install unknown apps* once) and open **Itihāsa** — Chrome verifies `assetlinks.json` and launches fullscreen with no URL bar.

*(Tip: You can also download a debug test APK straight from GitHub → **Actions** → **Android TWA build** → **Run workflow** — it runs immediately without secrets, showing Chrome's Custom Tab bar until signed with a key listed in `assetlinks.json`.)*

---

## Option 2 — Google Play Internal Testing Track (up to 100 testers, private)

Best when you want testers to install from Google Play via an invite link without making the app public.

1. Run `./android/scripts/setup-signing.sh` (if not already done) and build the App Bundle:
   ```bash
   cd android
   ./gradlew bundleRelease
   ```
   Output: `android/app/build/outputs/bundle/release/app-release.aab`

2. In **Google Play Console**:
   - Create app **Itihāsa** (`io.github.hmscap.itihasa`).
   - Set Privacy Policy URL to `https://ramayana-blond.vercel.app/privacy/`.
   - Data safety: select **No, this app does not collect or share user data**.
   - Go to **Testing → Internal testing** → upload `app-release.aab` → add up to **100 tester Gmail addresses**.

3. **Add Google Play's App Signing SHA-256 (critical to hide the URL bar!):**
   - In Play Console go to **Test and release → Setup → App signing** and copy the **SHA-256 certificate fingerprint** under *App signing key certificate*.
   - Append it alongside your upload key fingerprint:
     ```bash
     ./android/scripts/setup-signing.sh --add-fingerprint "AA:BB:...:FF"
     ```
   - Push and redeploy Vercel so Chrome verifies Play-signed installs fullscreen.

4. Share the Play Console **Internal testing opt-in link** with your invited testers.

---

## CI Builds (GitHub Actions)

To build signed `.apk` and `.aab` files automatically in `.github/workflows/android-twa.yml`, add these 4 repository secrets in GitHub (**Settings → Secrets and variables → Actions**):

| Secret | Value |
|---|---|
| `ANDROID_KEYSTORE_B64` | Output printed by `setup-signing.sh` (`base64 -w 0 android/itihasa-release.keystore`) |
| `ANDROID_KEYSTORE_PASSWORD` | Your keystore password |
| `ANDROID_KEY_ALIAS` | `itihasa` |
| `ANDROID_KEY_PASSWORD` | Your key password |

## Regenerating Icons

If `site/static/icons/icon-512.png` is updated, regenerate all Android mipmap and splash assets with:
```bash
python3 android/scripts/gen_icons.py
```
