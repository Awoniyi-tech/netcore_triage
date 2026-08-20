# Router High CPU Utilization — Troubleshooting Guide

## Error Signature
`CPU utilization 97% for last 5 minutes, process: routing engine`

## What this means
Sustained high CPU on a router's control plane (routing engine, not the
forwarding/data plane) risks delayed routing protocol convergence, dropped
keepalives (OSPF/BGP neighbor flaps), and slow management-plane response
(SSH/CLI lag). Left unaddressed, this cascades into exactly the kind of
OSPF-neighbor-down symptoms seen elsewhere in this system — the two alert
types are frequently related, not independent incidents.

## Diagnostic steps, in order
1. **Identify which process is consuming CPU.**
   `show processes cpu sorted` (Cisco IOS) or the platform equivalent. Common
   culprits: a routing protocol recalculating due to route flapping elsewhere
   in the network, a misbehaving ACL/QoS policy doing per-packet processing
   instead of hardware-accelerated switching, or a management process (SNMP
   polling too frequently, a stuck logging process).

2. **Check for a route flapping storm.**
   If OSPF or BGP is the top process, check `show ip ospf statistics` or
   equivalent for abnormal SPF recalculation frequency. A single flapping
   link elsewhere in the network can force constant SPF recalculation on
   every router in the area, spiking CPU network-wide from one root cause.

3. **Check for a traffic-driven cause (process switching instead of hardware
   switching).**
   If CPU correlates with traffic volume rather than routing events, check
   whether traffic is being process-switched due to a feature that disables
   hardware acceleration (some ACL logging options, NetFlow on older
   platforms, certain NAT configurations). `show ip cef` / platform
   forwarding stats confirm whether hardware switching is active.

4. **Check for a DoS/abuse pattern.**
   Unusually high CPU with no matching legitimate traffic increase can
   indicate an attack (e.g. a flood of malformed packets requiring control-
   plane processing). Compare current traffic patterns against baseline.

## Recommended immediate action (low-risk)
If a single non-critical process is clearly the cause (confirmed via step 1)
and it is safe to restart on this platform, restart that process rather than
the whole router. If the cause is a route flap storm originating elsewhere,
the fix belongs at the source of the flap, not on this router — treat this
alert as a symptom, not the root cause, in that case.

## Escalate to on-site/hands-on-glass if
- CPU stays pegged above 90% for more than 15 minutes with no identifiable
  single cause
- The router becomes unresponsive to SSH/CLI management
