---
doc_id: KB-002
category: thermal
model: NexaBook Pro 14
title: Cooling Fan Failure and Thermal Throttling Diagnostics (ERR_CPU_FAN_00)
is_synthetic: true
---

# Cooling Fan Failure and Thermal Throttling Diagnostics
**Category:** thermal | **Model:** NexaBook Pro 14 | **Error Code:** ERR_CPU_FAN_00 | **Source:** Synthetic KB

## Symptoms
CPU temperature exceeds 90°C, fan RPM reads 0 (`fan_status: failed`), and issue is isolated to a single device (`peer_tags_affected_count: 0`).

## Safe Self-Service Steps
1. Verify air vents along the hinge and bottom chassis are unobstructed and on a flat desk.
2. Shut down the laptop, let it cool for 10 minutes, and run remote hardware diagnostics.

## Escalation Trigger
Confirmed `ERR_CPU_FAN_00` requires a **cooling fan** hardware replacement. Route directly to Dispatch.

## Safety Warning
Never advise the customer to open the bottom case or use compressed air inside internal components.
