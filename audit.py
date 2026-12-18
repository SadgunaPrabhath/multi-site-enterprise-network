"""Compare scoped IOS controls and enumerate two-link ring partitions offline.

Run python audit.py from the checkout with Python 3.11+. No dependencies.
Uses the stored CLI and running snapshots, never contacts a device. The generated
partitions.csv measures directed WAN router pairs, excluding ISP and LAN paths.
A partition is a graph prediction only, not evidence of simulator convergence.
"""
import csv
import shutil
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from collections import defaultdict
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SECTIONS = ('interface ', 'router ospf ', 'ip dhcp pool ')
SCOPED = ('ip address ', 'ip nat ', 'ip access-group ', 'standby ', 'encapsulation ',
          'switchport ', 'channel-group ', 'spanning-tree portfast', 'spanning-tree bpduguard',
          'shutdown', 'network ', 'default-router ', 'dns-server ', 'router-id ',
          'passive-interface ', 'no passive-interface ', 'default-information ')
GLOBAL = ('ip default-gateway ', 'ip dhcp excluded-address ', 'ip route ',
          'spanning-tree mode rapid-', 'spanning-tree vlan ', 'hostname ')


def controls(text: str, running: bool) -> dict[str, list[str]]:
    """Parse the CLI dialect of this lab only. ACL order is significant."""
    groups = defaultdict(list)
    section = 'global'
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith(SECTIONS):
            section = line
            groups[section]
            continue
        if line in ('exit', '!') or (running and not raw.startswith(' ')):
            section = 'global'
        if line.startswith('access-list '):
            groups[' '.join(line.split()[:2])].append(line)
        elif line.startswith(GLOBAL) or line.startswith('ip nat inside source '):
            groups['global'].append(line)
        elif section != 'global' and line.startswith(SCOPED):
            if line.startswith('standby ') and line.endswith(' priority 100'):
                continue  # IOS omits the default
            if line.startswith('switchport trunk allowed vlan '):
                head, ids = line.rsplit(' ', 1)
                line = head + ' ' + ','.join(sorted(ids.split(','), key=int))
            groups[section].append(line)
    return {k: v if k.startswith('access-list ') else sorted(v) for k, v in groups.items() if v or k not in ('interface Vlan1', 'interface GigabitEthernet0/2')}


def audit(root: Path = ROOT) -> None:
    configs = sorted((root / 'configs').glob('*.cfg'))
    saved = sorted((root / 'evidence/running').glob('*.txt'))
    if len(configs) != 24 or [p.stem for p in configs] != [p.stem for p in saved]:
        raise ValueError('Incomplete device inventory')
    count = 0
    for cfg, run in zip(configs, saved):
        expected = controls(cfg.read_text(), False)
        actual = controls(run.read_text(), True)
        for key in sorted(expected.keys() | actual.keys()):
            if expected.get(key) != actual.get(key):
                raise ValueError(f'{cfg.stem} / {key}: expected {expected.get(key)}, found {actual.get(key)}')
        count += len(expected)
    print(f'{count} control groups reconciled across {len(configs)} devices')


def partitions(root: Path = ROOT) -> list[list[str | int]]:
    with (root / 'links.csv').open() as stream:
        edges = [(a,b) for a,x,b,y,_ in csv.reader(stream) if x == 'Gi0/1' and y == 'Gi0/2']
    nodes = set(sum(([a,b] for a,b in edges), []))
    if len(edges) != 9 or len(nodes) != 9 or any(sum(n in e for e in edges) != 2 for n in nodes):
        raise ValueError('Expected a nine-router ring')
    rows = []
    for left, right in combinations(edges, 2):
        remaining = set(edges) - {left, right}
        unseen = nodes.copy()
        groups = []
        while unseen:
            group = {min(unseen)}
            for _ in nodes:
                for pair in remaining:
                    if group.intersection(pair):
                        group.update(pair)
            unseen -= group
            groups.append(group)
        if len(groups) != 2:
            raise ValueError('Unexpected partition count')
        a, b = groups
        rows.append([' / '.join(left), ' / '.join(right), ' '.join(sorted(a)), ' '.join(sorted(b)),
                     2 * len(a) * len(b)])
    return rows


def regression() -> None:
    """Mutate disposable snapshots and require the correct scope to reject each one."""
    cases = [
        ('HQ-R1', 'standby 10 preempt', '', 'interface GigabitEthernet0/0.10'),
        ('DR-R1', 'ip nat outside', 'ip nat inside', 'interface GigabitEthernet0/0.90'),
        ('DR-R1', '198.51.100.5 ', '198.51.100.6 ', 'global'),
        ('MUM-R1', 'area 0', 'area 1', 'router ospf 1'),
        ('LON-R1', 'dns-server 10.3.40.10', 'dns-server 10.3.40.11', 'ip dhcp pool USERS10'),
        ('HQ-SW1', '10,20,30,40,90,99', '10,20,30,40,99', 'interface GigabitEthernet0/1'),
        ('SEA-SW1', 'channel-group 1 mode active', 'channel-group 1 mode on', 'interface FastEthernet0/23'),
        ('TYO-SW1', 'switchport access vlan 10', 'switchport access vlan 20', 'interface FastEthernet0/1'),
        ('SIN-R1', 'access-list 120 deny', 'access-list 120 permit', 'access-list 120'),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for folder in ('configs', 'evidence/running'):
            shutil.copytree(ROOT / folder, root / folder)
        for device, old, new, scope in cases:
            path = root / 'evidence/running' / (device + '.txt')
            source = path.read_text()
            if old not in source:
                raise ValueError(f'Missing fault target on {device}: {old}')
            path.write_text(source.replace(old, new, 1))
            try:
                with redirect_stdout(StringIO()):
                    audit(root)
            except ValueError as exc:
                if not str(exc).startswith(f'{device} / {scope}:'):
                    raise
                print('Detected', device, scope, old, '=>', new or '(removed)')
            else:
                raise RuntimeError(f'Missed {device} fault')
            finally:
                path.write_text(source)


if __name__ == '__main__':
    regression()
    audit()
    rows = partitions()
    with (ROOT / 'partitions.csv').open('w', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['link_a', 'link_b', 'component_a', 'component_b', 'lost_ordered_pairs'])
        writer.writerows(rows)
    print(f'{len(rows)} double cuts, {min(r[-1] for r in rows)} to {max(r[-1] for r in rows)} of 72 ordered router pairs disconnected')
