# Synthetic knowledge-base seed (fictional)

All text in this file was written for the ServeVerdict project. It is not
copied from any external source. The company, people, and numbers below are
invented. See README.md in this directory for the source policy.

## CORE

- Meridian Controls is a fictional industrial sensor company created for ServeVerdict benchmarks.
- Meridian Controls was founded in 2011 in Dortmund, Germany.
- Meridian Controls is headquartered in Dortmund.
- The main product line is the Vectra family of sensor hubs.
- Vectra hubs ship with firmware version 4.2.
- An amber status LED on a Vectra hub means a firmware update is in progress.
- A green status LED on a Vectra hub means normal operation.
- Meridian Controls employs about 340 people.
- Support tickets are triaged into billing, technical, and general queues.
- The RMA window for Vectra hubs is 24 months.

## FILLER

The Dortmund plant operates twelve calibration lines for Vectra hubs. Each line runs a two-hour warm-up cycle before measurements begin. Calibration results are written to a local historian every five minutes. A line pauses automatically if drift exceeds 0.4 percent.

Firmware updates roll out through the OTA pipeline in weekly waves. Wave one covers internal test hubs for 48 hours. Wave two reaches five percent of the field fleet. Wave three completes the rollout unless the rollback rate exceeds two percent. Rollback images are signed with the same key as releases.

Sensor telemetry arrives at the ingestion cluster over MQTT. The cluster deduplicates messages by hub id and sequence number. Messages older than six hours are routed to a cold archive. Ingestion lag is reviewed at the daily operations standup.

The operations dashboard shows one tile per production site. Each tile reports ingestion lag, hub heartbeat rate, and open incident count. Tiles turn amber when the heartbeat rate drops below 97 percent. The dashboard refreshes every 30 seconds.

Incidents are reviewed every Friday by the on-call rotation. Each review records detection time, impact, and corrective action. Repeat incidents within 90 days receive a root-cause label. The review log is exported to the shared wiki monthly.

The central warehouse in Bochum stocks spare hubs, lenses, and seals. Picking routes are recalculated each night from order forecasts. Stock levels below 15 percent trigger an automatic reorder. Cycle counts run every Tuesday on a rotating aisle schedule.

Quality assurance samples one hub per production batch for destructive testing. Sampling plans follow the internal QP-7 guideline. Failures are traced by batch and supplier lot. Quarterly reports summarize defect trends by component.

New technicians complete a six-week training program. Weeks one and two cover safety and handling. Weeks three and four cover calibration practice on retired lines. The final two weeks pair trainees with senior staff on live lines.
