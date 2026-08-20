# WAN Link Down — Troubleshooting Guide

## Error Signature
`WAN1 interface down, no carrier detected`

## What this means
"No carrier" specifically means the physical/data-link layer never came up —
this is not a routing or configuration issue at the point this alert fires.
The router isn't seeing a valid signal from the upstream ISP equipment at
all. Do not spend time on routing diagnostics until Layer 1/2 is confirmed.

## Diagnostic steps, in order
1. **Confirm it isn't a local cabling/hardware issue first.**
   Check the physical connection: cable seated correctly, SFP/media converter
   (if used) showing link lights, no recent local changes (rack work, power
   cycling, cable re-routing) around the alert time.

2. **Check ISP-side status before anything else, if a status page or NOC
   contact exists.**
   A "no carrier" on a WAN interface is very frequently an upstream ISP
   outage, not a customer-premises fault. Checking this first avoids wasted
   truck-rolls for issues outside NetCore's control.

3. **If a backup/secondary WAN path exists, verify failover triggered
   correctly.**
   For dual-WAN setups, confirm the router correctly failed over to WAN2 or
   cellular backup, and that failure was silent to the end user. If failover
   did NOT trigger despite WAN1 being down, that is itself a separate,
   higher-priority issue (failover misconfiguration).

4. **Once Layer 1 is confirmed restored, verify the interface comes back
   without manual intervention.**
   Some platforms require `no shutdown` to be re-applied after prolonged
   carrier loss, particularly after a firmware update or configuration
   change was applied while the link was already down.

## Recommended immediate action (low-risk)
Contact the ISP to confirm/deny an upstream outage before dispatching a
technician. If a redundant path exists and failover succeeded, this can be
downgraded from "client-impacting" even while WAN1 itself is still down,
provided the client's traffic is unaffected — update the SLA clock
accordingly rather than treating it as an active outage.

## Escalate to on-site/hands-on-glass if
- ISP confirms no known outage on their end and carrier still doesn't return
  after a reasonable window
- No redundant path exists and the client has no connectivity at all
