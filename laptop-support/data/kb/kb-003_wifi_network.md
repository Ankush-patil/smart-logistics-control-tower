---
doc_id: KB-003
category: wifi_network
model: NexaBook Pro 14
title: Wi-Fi Frequent Disconnects After NexaOS Update (WLAN_DRIVER_TIMEOUT)
is_synthetic: true
---

# Wi-Fi Frequent Disconnects After NexaOS Update
**Category:** wifi_network | **Model:** NexaBook Pro 14 | **Error Code:** WLAN_DRIVER_TIMEOUT | **Source:** Synthetic KB

## Symptoms
Wi-Fi drops repeatedly after updating to NexaOS 24.2 while other devices on the same router stay connected. Telemetry shows `WLAN_DRIVER_TIMEOUT` across multiple peer devices.

## Safe Self-Service Steps
1. Toggle Wi-Fi off and on; if unresponsive, restart the laptop.
2. Open **Network Settings -> Wi-Fi -> TCP/IP** and click **Renew DHCP Lease**.
3. Roll back the wireless driver to the previous stable build or apply the latest NexaOS 24.2 hotfix patch.
4. Forget the Wi-Fi network profile and reconnect with fresh credentials.

## Escalation Trigger
If the wireless adapter disappears from Device Manager after driver rollback, suspect a faulty **wifi module** and route to Dispatch.
