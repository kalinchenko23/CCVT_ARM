#!/usr/bin/env bash

# 1) Grab the "IPv4 Address" line from ipconfig.exe, specifically for the Wi-Fi adapter
#    The exact grep/sed steps may vary depending on your system’s language and adapter name.
#    Adjust the search patterns if your Wi-Fi adapter is called something else.
HOST_IP=$(ipconfig.exe 2>/dev/null \
  | dos2unix \
  | awk '/Wireless LAN adapter Wi-Fi/,/Default Gateway/' \
  | awk -F: '/IPv4 Address/ { gsub(/ /, "", $2); print $2 }')

# Alternatively, you might grep specifically for "Wi-Fi" + "IPv4 Address"
# or do a more robust parse. The key is to isolate the correct line.
if [ -z "$HOST_IP" ]; then
  echo "Could not find Wi-Fi adapter IP from ipconfig!"
  exit 1
fi

# 2) Export HOST_IP so Docker Compose can see it
export HOST_IP
echo "Using HOST_IP=$HOST_IP"

# 3) Run docker compose with your main + override files
docker compose -f docker-compose.yml -f components/serverless/docker-compose.serverless.yml -f docker-compose.override.yml -f docker-compose.multiplayer.yml up -d