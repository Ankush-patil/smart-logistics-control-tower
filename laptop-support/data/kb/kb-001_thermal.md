---
doc_id: KB-001
category: thermal
model: ApexBook Air M2
title: Overheating and High CPU After ApexOS Update (THERMAL_INDEXING_SPIKE)
is_synthetic: true
---

# Overheating and High CPU After ApexOS Update
**Category:** thermal | **Model:** ApexBook Air M2 | **Error Code:** THERMAL_INDEXING_SPIKE | **Source:** Synthetic KB

## Symptoms
Laptop feels warm or hot even when idle (CPU ~85°C, fan healthy/ok), especially within 24–72 hours after updating to ApexOS 15.1. Often affects multiple peer devices in the fleet.

## Safe Self-Service Steps
1. Open **System Monitor** (CPU tab) and check if `apex_indexer` or `search_daemon` is using high CPU (`THERMAL_INDEXING_SPIKE`). This indicates post-update background re-indexing.
2. Keep the laptop plugged into power on a hard, flat surface (avoid beds or cushions) for 1 to 2 hours so indexing completes.
3. Perform a clean shutdown: **Power menu -> Shut Down**, wait 30 seconds, and power back on to reset thermal management.

## Escalation Trigger
If fan RPM drops to 0 (`ERR_CPU_FAN_00` / `fan_status: failed`) or chassis emits burning odors, route immediately to Dispatch.
