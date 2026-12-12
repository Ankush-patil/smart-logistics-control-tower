---
doc_id: KB-001
category: thermal
model: MacBook Air M2
title: Overheating and High CPU After macOS Update (Spotlight Indexing)
is_synthetic: true
---

# Overheating and High CPU After macOS Update
**Category:** thermal | **Model:** MacBook Air M2 | **Source:** Synthetic KB

## Symptoms
Laptop feels warm or hot even when idle, especially within 24–72 hours after a macOS update.

## Safe Self-Service Steps
1. Open **Activity Monitor** (Spotlight -> Activity Monitor -> CPU tab) and check if `mds`, `mds_stores`, or `mdworker` is using high CPU. This indicates Spotlight is re-indexing after the update.
2. Keep the laptop plugged into power on a hard, flat surface (avoid beds or cushions) for 1 to 2 hours so indexing completes.
3. Perform a clean shutdown: click Apple menu -> **Shut Down**, wait 30 seconds, and power back on to reset thermal management.

## Escalation Trigger
If temperature remains high after indexing finishes or fans/chassis emit burning odors, route to Dispatch.
