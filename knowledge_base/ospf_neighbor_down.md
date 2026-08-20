# OSPF Neighbor Down — Troubleshooting Guide

## Error Signature
`%OSPF-5-ADJCHG: Nbr <ip> from FULL to DOWN, Neighbor Down: Dead timer expired`

## What this means
The router stopped receiving OSPF Hello packets from its neighbor before the
Dead Interval expired (default 40s on broadcast networks, 4x the Hello
interval of 10s). The adjacency was torn down. This is a Layer 2/3 reachability
or timer-mismatch problem, not usually an OSPF configuration bug by itself.

## Diagnostic steps, in order
1. **Check physical/interface status first.**
   `show interfaces <if>` — look for "line protocol is down" or high input
   errors/CRC. A flapping interface (see INTERFACE-FLAP alerts near the same
   timestamp) is the most common root cause — the neighbor relationship dies
   because the link itself dropped, not because OSPF misbehaved.

2. **Verify Hello/Dead timer match.**
   `show ip ospf interface <if>` on both ends. Hello and Dead intervals must
   match exactly between neighbors on the same network type. A mismatch
   (e.g. one side reconfigured to Hello=5s without updating the other) causes
   silent adjacency drops that look identical to a link failure.

3. **Check for MTU mismatch.**
   OSPF neighbors stuck in EXSTART/EXCHANGE (not this exact error, but often
   confused with it) usually indicate MTU mismatch. Rule this out with
   `show ip ospf neighbor` — if state cycles through EXSTART repeatedly
   instead of going straight to DOWN, suspect MTU before timers.

4. **Check for area/authentication mismatch.**
   Neighbors in different OSPF areas on the same link, or one side using MD5
   authentication while the other doesn't, will fail to form or hold an
   adjacency. `show ip ospf interface <if>` shows area and auth type.

5. **If the link itself is confirmed stable and timers/area/auth all match,**
   check CPU load on both routers — a router pegged at high CPU (see the
   HIGH-CPU alert type) can fail to process Hello packets in time even on a
   healthy link, causing exactly this Dead-timer-expired symptom.

## Recommended immediate action (low-risk)
`clear ip ospf process` on the affected router forces a clean re-negotiation
of all adjacencies without a reboot. This is safe on a live network and
resolves the majority of transient Dead-timer-expired cases where the
underlying link has already recovered. If the adjacency immediately drops
again after clearing, escalate to physical link / timer-mismatch
investigation rather than repeating the clear command.

## Escalate to on-site/hands-on-glass if
- The interface itself shows persistent errors after a `clear` and shut/no
  shut cycle
- A fiber/cable fault is suspected (repeated CRC errors, flapping every few
  minutes)
