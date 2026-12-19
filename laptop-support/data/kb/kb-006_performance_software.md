---
doc_id: KB-006
category: performance_software
model: NexaBook Ultra 13
title: System Lag, Failed OS Updates, and Degraded SSD (SMART_BAD_SECTORS)
is_synthetic: true
---

# System Lag, Failed OS Updates, and Degraded SSD
**Category:** performance_software | **Model:** NexaBook Ultra 13 | **Error Code:** SMART_BAD_SECTORS | **Source:** Synthetic KB

## Symptoms
Severe system lag, app crashes, or NexaOS 23.1 update failures. Telemetry may show low SMART disk health (`SMART_BAD_SECTORS`).

## Safe Self-Service Steps
1. Check **Settings -> Storage** and ensure at least **25 GB of free disk space** is available.
2. Quit memory-heavy applications in **System Monitor**.
3. Run disk check / repair utility on the primary OS volume.

## Escalation Trigger
If SMART disk health drops below 20% with `SMART_BAD_SECTORS`, back up data immediately and route to Dispatch for **nvme ssd** replacement.
