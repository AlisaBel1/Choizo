#!/usr/bin/env bash
# Turn the nightly update on or off on this Mac (launchd, macOS's built-in scheduler).
#   ./schedule.sh on      every night at 03:00
#   ./schedule.sh off
#   ./schedule.sh now     run it once right now (to test)
# If the Mac is asleep at 03:00, macOS runs the job when it wakes up.
set -e
cd "$(dirname "$0")"
LABEL="lt.vdu.grocery.nightly"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
case "$1" in
  on)
    chmod +x nightly.sh
    mkdir -p "$HOME/Library/LaunchAgents"
    cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$(pwd)/nightly.sh</string></array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>3</integer><key>Minute</key><integer>0</integer></dict>
</dict></plist>
PL
    launchctl unload "$PLIST" 2>/dev/null || true
    launchctl load "$PLIST"
    echo "Nightly update is on (03:00). Log: $(pwd)/logs/nightly.log" ;;
  off)
    launchctl unload "$PLIST" 2>/dev/null || true; rm -f "$PLIST"
    echo "Nightly update is off." ;;
  now)
    ./nightly.sh; tail -n 15 logs/nightly.log ;;
  *) echo "Usage: ./schedule.sh on | off | now" ;;
esac
