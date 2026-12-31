#pragma once
// Copy this file to gateway-secret.h and fill in the values. gateway-secret.h
// is ignored by git so credentials never end up in the repository.

#define WIFI_SSID "YourBoatWiFi"
#define WIFI_PASSWORD "change-me"

// Ingest endpoint on the VPS, with the domain served by Caddy over HTTPS.
#define SERVER_URL "https://boat.example.com/api/v1/ingest"

// Printed once by: python -m app.cli provision-gateway <boat>
#define GATEWAY_TOKEN "paste-token-here"
