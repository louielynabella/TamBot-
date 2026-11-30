#!/usr/bin/env bash
# Opens the TamBot kiosk full screen in Chromium. Started by the desktop on boot (see setup-pi.sh).
# Waits for the backend first, and reopens Chromium if it ever closes or crashes.

URL="${TAMBOT_URL:-http://localhost:8000/personnel}"
PROFILE="$HOME/.config/tambot-kiosk" # own browser profile: no other tabs, logins or history

# Already running (the desktop may start this from more than one autostart file)?
pgrep -f -- "--user-data-dir=$PROFILE" >/dev/null && exit 0

# The backend loads its models at boot; wait up to 2 minutes for it to answer.
for _ in $(seq 1 120); do
  curl -sf http://localhost:8000/api/health >/dev/null && break
  sleep 1
done

BROWSER="$(command -v chromium || command -v chromium-browser)"
while true; do
  # --kiosk: full screen, no address bar · no "restore pages?" / translate / update pop-ups
  # autoplay: Read aloud may start after a voice command, without a tap
  # pinch / overscroll off: a stray swipe must not zoom or go "back" a page
  "$BROWSER" \
    --kiosk "$URL" \
    --user-data-dir="$PROFILE" \
    --noerrdialogs --disable-infobars --no-first-run \
    --disable-session-crashed-bubble --disable-features=Translate \
    --check-for-update-interval=31536000 \
    --autoplay-policy=no-user-gesture-required \
    --disable-pinch --overscroll-history-navigation=0 \
    --password-store=basic
  sleep 2
done
