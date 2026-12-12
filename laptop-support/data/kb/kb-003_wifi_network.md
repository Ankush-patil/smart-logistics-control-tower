---
doc_id: KB-003
category: wifi_network
model: MacBook Pro 14
title: Wi-Fi Toggle Unresponsive or Frequent Disconnects (Error: No Hardware Installed / DHCP)
is_synthetic: true
---

# Wi-Fi Toggle Unresponsive or Frequent Disconnects
**Category:** wifi_network | **Model:** MacBook Pro 14 | **Source:** Synthetic KB

## Symptoms
Wi-Fi refuses to turn on, drops every few minutes, or shows self-assigned IP while other devices on the same router work normally.

## Safe Self-Service Steps
1. Toggle Wi-Fi off and on from Control Center; if greyed out, restart the laptop.
2. Go to **System Settings -> Network -> Wi-Fi -> Details -> TCP/IP** and click **Renew DHCP Lease**.
3. Remove and re-add the Wi-Fi network (Forget This Network), then reconnect.
4. Boot into **Safe Mode** to check if third-party VPN or firewall software is blocking the interface.

## Escalation Trigger
If Wi-Fi hardware still shows 'No Hardware Installed' in System Information, suspect wireless card failure and route to Dispatch.
