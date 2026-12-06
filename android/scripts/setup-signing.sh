#!/usr/bin/env bash
set -euo pipefail

# Setup Android TWA release signing and sync SHA-256 fingerprint to site/.well-known/assetlinks.json.
# Usage:
#   ./android/scripts/setup-signing.sh                         # create keystore (if missing) and sync assetlinks.json
#   ./android/scripts/setup-signing.sh --add-fingerprint AA:BB # add another SHA-256 (e.g. Play App Signing)

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
ANDROID_DIR="$ROOT/android"
KEYSTORE="$ANDROID_DIR/itihasa-release.keystore"
PROPS="$ANDROID_DIR/keystore.properties"
ASSETLINKS="$ROOT/site/.well-known/assetlinks.json"
ALIAS="${TWA_KEY_ALIAS:-itihasa}"

add_fingerprint() {
  local fp="$1"
  python3 - "$ASSETLINKS" "$fp" <<'PY'
import json, re, sys
from pathlib import Path

path = Path(sys.argv[1])
fp = sys.argv[2].strip().upper()
if not re.fullmatch(r"([0-9A-F]{2}:){31}[0-9A-F]{2}", fp):
    sys.exit(f"Invalid SHA-256 fingerprint format: {fp}")

data = json.loads(path.read_text(encoding="utf-8"))
fps = data[0]["target"]["sha256_cert_fingerprints"]
if fp not in fps:
    fps.append(fp)
path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
print(f"Updated {path} -> {len(fps)} fingerprint(s): {fps}")
PY
}

if [[ "${1:-}" == "--add-fingerprint" ]]; then
  if [[ -z "${2:-}" ]]; then
    echo "Usage: $0 --add-fingerprint AA:BB:...:FF" >&2
    exit 1
  fi
  add_fingerprint "$2"
  exit 0
fi

if [[ ! -f "$KEYSTORE" ]]; then
  echo "Creating new Android release keystore at: $KEYSTORE"
  if [[ -n "${TWA_KEYSTORE_PASSWORD:-}" ]]; then
    STORE_PASS="$TWA_KEYSTORE_PASSWORD"
  else
    read -rsp "Enter keystore password (min 6 chars): " STORE_PASS
    echo
  fi
  KEY_PASS="${TWA_KEY_PASSWORD:-$STORE_PASS}"

  keytool -genkeypair -v \
    -keystore "$KEYSTORE" \
    -alias "$ALIAS" \
    -keyalg RSA \
    -keysize 4096 \
    -validity 10000 \
    -storepass "$STORE_PASS" \
    -keypass "$KEY_PASS" \
    -dname "CN=Itihasa, OU=Android, O=Itihasa, L=Bengaluru, S=Karnataka, C=IN"

  cat > "$PROPS" <<EOF
storeFile=$KEYSTORE
storePassword=$STORE_PASS
keyAlias=$ALIAS
keyPassword=$KEY_PASS
EOF
  chmod 600 "$KEYSTORE" "$PROPS"
  echo "Wrote gitignored signing config: $PROPS"
else
  echo "Using existing keystore: $KEYSTORE"
  if [[ -f "$PROPS" ]]; then
    STORE_PASS="$(grep '^storePassword=' "$PROPS" | cut -d= -f2-)"
    ALIAS="$(grep '^keyAlias=' "$PROPS" | cut -d= -f2-)"
  elif [[ -n "${TWA_KEYSTORE_PASSWORD:-}" ]]; then
    STORE_PASS="$TWA_KEYSTORE_PASSWORD"
  else
    read -rsp "Enter keystore password: " STORE_PASS
    echo
  fi
fi

FP="$(keytool -list -v -keystore "$KEYSTORE" -alias "$ALIAS" -storepass "$STORE_PASS" \
  | awk '/SHA256:/ {print $2; exit}')"

if [[ -z "$FP" ]]; then
  echo "Could not read SHA-256 fingerprint from keystore." >&2
  exit 1
fi

echo
echo "SHA-256 fingerprint: $FP"
add_fingerprint "$FP"

echo
echo "Next steps:"
echo "  1. Keep $KEYSTORE backed up safely (it is gitignored — never commit it)."
echo "  2. Build signed test APK & Play AAB locally:"
echo "       cd android && ./gradlew assembleRelease bundleRelease"
echo "  3. Deploy updated site/.well-known/assetlinks.json to Vercel (bump site/static/version.js or click Redeploy in Vercel)."
echo "  4. Optional — add these 4 GitHub Actions Secrets to build signed APKs/AABs in CI:"
echo "       ANDROID_KEYSTORE_B64      = $(base64 -w 0 "$KEYSTORE" 2>/dev/null || base64 "$KEYSTORE" | tr -d '\n')"
echo "       ANDROID_KEYSTORE_PASSWORD = <your keystore password>"
echo "       ANDROID_KEY_ALIAS         = $ALIAS"
echo "       ANDROID_KEY_PASSWORD      = <your key password>"
