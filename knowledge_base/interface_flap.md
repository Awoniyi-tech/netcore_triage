# Interface Flap — Troubleshooting Guide

## Error Signature
`%LINEPROTO-5-UPDOWN: Line protocol on Interface <if>, changed state to down`

## What this means
The line protocol (Layer 2) transitioned states, independent of whether the
physical line itself (Layer 1) is up. Repeated flapping (multiple up/down
transitions within minutes) almost always points to a physical-layer problem
even though the log message is a Layer 2 event — this is one of the most
commonly misdiagnosed alerts in network operations because engineers
sometimes chase Layer 2/3 config when the real fault is a bad cable or SFP.

## Diagnostic steps, in order
1. **Check flap frequency and pattern first.**
   A single isolated flap is often benign (brief ISP maintenance, a
   momentary power blip on a switch in the path). Repeated flaps every few
   minutes over an hour is a hardware-layer red flag, not a one-off.

2. **Check interface error counters.**
   `show interfaces <if>` — look at input errors, CRC errors, and collisions.
   Rising CRC errors alongside flapping strongly indicates a bad cable,
   failing SFP/transceiver, or a duplex mismatch with the connected device.

3. **Check for duplex/speed mismatch.**
   A full-duplex/half-duplex mismatch between a router interface and the
   connected switch port causes exactly this symptom — repeated flapping
   under load, with rising collision/CRC counters. Confirm both ends are set
   identically (ideally both auto-negotiate, or both hard-set — never one of
   each).

4. **Correlate with OSPF/BGP neighbor events at the same timestamps.**
   If this interface flap lines up with an OSPF-NEIGHBOR-DOWN alert at the
   same time (as is the case here), the interface flap is very likely the
   root cause of the OSPF drop, not a separate coincidental issue. Fix the
   physical/duplex problem first — the OSPF adjacency should recover on its
   own once the link stabilizes, without needing separate OSPF-side
   troubleshooting.

## Recommended immediate action (low-risk)
If error counters are clean and this is an isolated single flap, monitor
only — no action needed. If error counters are rising or flaps are repeated,
treat this as the root cause of any co-occurring routing protocol alerts and
prioritize physical-layer inspection (cable, SFP, port) over routing
diagnostics.

## Escalate to on-site/hands-on-glass if
- CRC errors are actively climbing
- Flapping continues after a cable/SFP swap at the local end
