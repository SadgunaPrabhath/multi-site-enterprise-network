# Multi-Site Enterprise Network Design and Automated Validation

## Audit configuration drift and double failures

Run `python audit.py` from the repository root using Python 3.11 or later. The [offline audit](audit.py) compares 549 groups of configuration controls across 24 devices with the archived running state. Nine additional mutations test whether the checker detects changes in configuration scope. Each mutation runs in a temporary copy.

[GitHub Actions](.github/workflows/offline-audit.yml) retains `partitions.csv`. Every pair of failed WAN links splits the nine-router ring. Across 36 pairs, 16 to 40 of 72 directed router pairs lost connectivity. This graph calculation excludes LAN and ISP paths. It cannot measure OSPF convergence time. The Packet Tracer observations below come from the original lab.


**Sadguna Prabhath** · Cisco Packet Tracer 9.0.1 · Python 3.11

When Mumbai lost its shortest path to Hyderabad, OSPF routed traffic through London. The route cost rose from 2 to 8 and all five repeat pings reached HQ. Removing the primary HQ router briefly interrupted three paths. All seven recovered.

[Lab](multi-site-enterprise-network.pkt) · [Engineering report](REPORT.md) · [Probe matrix](evidence/probes.csv) · [Configurations](configs) · [Running state](evidence/running)

[Case study](multi-site-enterprise-network-case-study.pdf) · [29-second demo](multi-site-enterprise-network-demo.mp4)

## WAN architecture

~~~mermaid
flowchart TD
  A[Hyderabad R1] --- B[Hyderabad R2] --- C[Mumbai]
  C --- D[London] --- E[Seattle]
  E --- F[Bengaluru R1] --- G[Bengaluru R2]
  G --- H[Singapore] --- I[Tokyo] --- A
  A -. VLAN 90 .- J[Lab ISP]
  F -. VLAN 90 .- J
~~~

Solid links form the OSPF ring. Each dashed path uses the first local access switch. See [wiring](links.csv) and [inventory](hosts.csv).

## Demonstration

1. Open multi-site-enterprise-network.pkt in Realtime and zoom out. Allow about two simulated minutes for DHCP and OSPF. Confirm two FULL neighbors on MUM-R1 with **show ip ospf neighbor**.
2. On MUM-IT-1 open Desktop > Command Prompt. Run **ipconfig**, **ping dr.aegis.test** and **ping 203.0.113.10**. Repeat after initial ARP resolution. Retain both results.
3. Send a Simple PDU from HQ-HR-1 to HQ-SRV1 and then HQ-FIN-1. Expect success and failure respectively.
4. Perform the [failure drill](REPORT.md#failure-drill) on a copy. Reopen the original to reset.

## Reproduce the offline checks

Run from the repository root with Python 3.11 and assertions enabled.

~~~sh
python verify.py
python faults.py
~~~

The first checks the network design, evidence and release checksum and writes paths.csv. The second injects five defects into an isolated copy. **python design.py** regenerates CLI files and inventory only. Changes require a fresh simulator run and evidence update. The [workflow](.github/workflows/network.yml) runs offline checks on pushes and pull requests.

## Evidence

- [Clients](evidence/clients.csv), [DNS](evidence/dns.csv), [cabling](evidence/cabling.csv), [IOS commands](evidence/commands.csv) and running configurations were extracted from a simulator save.
- [Ping samples](evidence/pings.csv) and [PDU results](evidence/probes.csv) were transcribed from the live consoles and packet list. Blank cells indicate no observation.
- [Offline output](evidence/offline.txt) and [graph results](paths.csv) cover separate Python checks.
