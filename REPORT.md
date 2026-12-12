# Multi-Site Enterprise Network Design and Automated Validation

## Engineering report

Sadguna Prabhath | 12 December 2026 | Cisco Packet Tracer 9.0.1

## Outcome

The seven-site simulation connects 84 workstations and seven servers through 14 switches, nine enterprise routers and one ISP router. The 115 devices use 125 links. Seven rack power units are excluded. The release reopened in Packet Tracer after testing. Routed Gigabit Ethernet replaced serial links after earlier builds crashed during loading.

## Addressing

| Site | ID | Server and local DNS | Gateway |
|---|---|---|---|
| Hyderabad | 1 | 10.1.40.10 | HSRP |
| Mumbai | 2 | 10.2.40.10 | Single router |
| London | 3 | 10.3.40.10 | Single router |
| Seattle | 4 | 10.4.40.10 | Single router |
| Bengaluru DR | 5 | 10.5.40.10 | HSRP |
| Singapore | 6 | 10.6.40.10 | Single router |
| Tokyo | 7 | 10.7.40.10 | Single router |

LANs use 10.site.VLAN.0/24. VLANs 10, 20, 30, 40 and 99 carry IT, HR, Finance, servers and management. Clients use .1 as gateway. HQ and DR use physical .2 and .3 with virtual .1 and preemption. DHCP pools span .101 through .150 on R1 and .151 through .200 on R2 where present.

Each switch pair uses rapid PVST and an LACP bundle on Fa0/23 and Fa0/24. Endpoint ports use PortFast and BPDU Guard. Router subinterfaces route between VLANs. Inbound ACLs prevent HR and Finance from reaching each other, IT or management across sites. These stateless ACLs can also block return traffic. Same-VLAN peers are outside their scope.

Nine /30 links start at 10.250.0.0 in OSPF area 0. Only WAN interfaces form adjacencies. HQ and DR advertise defaults with the simulator default metric and translate traffic on VLAN 90 toward 198.51.100.1 and 198.51.100.5. The simulated ISP loopback is 203.0.113.10.

## Execution record

| Check | Observation |
|---|---|
| Saved state | 125 links matched. All 84 clients recorded expected DHCP server subnet, DNS and gateway. All 49 DNS records matched. |
| Intersite | All seven paths succeeded on repeat. Earlier attempts included misses. |
| Segmentation | Three restricted probes failed and four permitted controls succeeded. |
| Mumbai desktop | 10.2.10.101 via 10.2.10.1. DR resolved to 10.5.40.10. DR and ISP each returned 4/4. |
| Mumbai router | HQ returned 4/5 then 5/5. Initial ISP test returned 2/5. Alternate egress returned 4/5 then 5/5. |
| HQ-R1 removal | 4/7 initially and 7/7 on repeat. All seven policy outcomes remained correct. |
| Python | 630 ACL decisions, 720 ordered WAN paths and nine router removals checked. Five deliberately injected defects detected. |

The first switch import dropped trunk settings and left 84 clients without DHCP. Reordering interfaces and loading the VLAN database corrected the import. Subsequent snapshots showed 42 then 84 DHCP server records as the network settled.

## Failure drill

In a disposable copy run these commands on MUM-R1. Wait for OSPF to update after shutdown before reading the second route.

~~~text
enable
show ip ospf neighbor
show ip route 10.1.40.10
configure terminal
interface GigabitEthernet0/2
shutdown
end
show ip route 10.1.40.10
ping 10.1.40.10
ping 203.0.113.10
configure terminal
interface GigabitEthernet0/2
no shutdown
end
show ip ospf neighbor
~~~

The next hop changed from 10.250.0.5 on Gi0/2 to 10.250.0.10 on Gi0/1. Cost rose from 2 to 8. HQ returned 5/5 during the outage. The neighbor returned to FULL after restoration. The last route sample still showed cost 8 at the transition. Exact failback timing remains unverified.

For the second drill, remove HQ-R1 in a fresh copy and repeat evidence/probes.csv. The first three paths missed initially. All recovered with HQ-R1 absent. Discard the modified copy.

## Limitations

Five branches have one router each. Each site supplies one DNS server. An upstream VLAN 90 failure may leave a default installed. The ISP is shared. This lab does not demonstrate application replication, production AAA, stateful inspection or an uptime SLA. Tests sampled host pairs and did not cover individual LACP member loss or DR router loss. ISP reachability was measured without capturing a live translation table. The GitHub workflow was checked through its local Python commands only.
