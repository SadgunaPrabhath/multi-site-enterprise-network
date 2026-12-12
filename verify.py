import csv,re,itertools,ipaddress
from pathlib import Path
def read(f):
 with open(f+'.csv') as inp:return list(csv.reader(inp))[1:]
cfg={p.stem:p.read_text() for p in Path('configs').glob('*.cfg')}
hosts=read('hosts')
links=read('links')
ports=set()
edges=[]
def intf(n,x):
 return cfg[n].split('interface '+x+'\n')[1].split('\nexit')[0]
for a,x,b,y,t in links:
 for k in [(a,x),(b,y)]:
  assert k not in ports,k
  ports.add(k)
 if x=='Gi0/1' and y=='Gi0/2' and '-R' in a:
  pair=[]
  for n,q in [(a,x),(b,y)]:
   q='GigabitEthernet'+q[2:]
   s=intf(n,q)
   assert 'no shutdown' in s and 'no passive-interface '+q in cfg[n]
   pair.append(ipaddress.ip_interface(re.search(r'ip address (\S+) (\S+)',s).expand(r'\1/\2')))
  assert pair[0].network==pair[1].network and pair[0].network.prefixlen==30
  edges.append((a,b))
ips=re.findall(r'^ip address (\S+)','\n'.join(cfg.values()),re.M)+[h[2] for h in hosts if h[2]!='DHCP']
assert len(ips)==len(set(ips))
assert len(cfg)==24 and len(hosts)==91 and len(edges)==9
print(len(ports),'unique cable endpoints;',len(ips),'unique assigned static IPv4 addresses')
for h,v,ip,g,d in hosts:
 [(a,x)]=[(a,x) for a,x,b,y,t in links if b==h]
 assert 'access vlan '+v in intf(a,'FastEthernet'+x[2:])
 pools=set()
 for n in cfg:
  if not n.startswith(h.split('-')[0]+'-R'):continue
  sub=intf(n,'GigabitEthernet0/0.'+v)
  assert ('ip address '+g+' ' in sub or 'standby '+v+' ip '+g+'\n' in sub)
  if ip=='DHCP':
   prefix=g[:-1]
   assert 'default-router '+g in cfg[n]
   avail=set(range(1,255))
   for l,u in re.findall('ip dhcp excluded-address (\\S+) (\\S+)',cfg[n]):
    if l.startswith(prefix):avail-=set(range(int(l.split('.')[-1]),int(u.split('.')[-1])+1))
   assert not pools&avail and len(avail)==50
   pools|=avail
print('91 host VLAN/gateway checks and 84 DHCP allocation checks passed')
count=0
for n,c in cfg.items():
 if '-R' not in n:continue
 for v in [20,30]:
  assert f'ip access-group {100+v} in' in intf(n,'GigabitEthernet0/0.'+str(v))
  rules=re.findall(f'access-list {100+v} (.*)',c)
  for j,d in itertools.product(range(1,8),[10,20,30,40,99]):
   a=[10,j,d,11]
   for rule in rules:
    if rule=='permit ip any any':allow=True;break
    base,wild=[list(map(int,x.split('.'))) for x in rule.split()[-2:]]
    if all((x^y)&~z==0 for x,y,z in zip(a,base,wild)):allow=False;break
   else:allow=False
   assert allow==(d in (40,v))
   count+=1
print(count,'inbound ACL destination decisions passed')
nodes=set(sum(([a,b] for a,b in edges),[]))
def reach(a,failed=None,down=None):
 seen={a}
 for _ in nodes:
  for e in edges:
   if e!=failed and down not in e and seen.intersection(e):seen.update(e)
 return seen
with open('paths.csv','w',newline='') as out:
 w=csv.writer(out);w.writerow(['removed_edge','from','to','model'])
 for e,a,b in itertools.product([None]+edges,sorted(nodes),sorted(nodes)):
  if a==b:continue
  assert b in reach(a,e)
  w.writerow([e,a,b,'connected'])
for down in nodes:
 left=nodes-{down}
 assert reach(min(left),down=down)==left
 assert len({r.split('-')[0] for r in left})==(7 if down.startswith(('HQ','DR')) else 6)
print('720 ordered WAN graph paths passed. Nine router removals leave surviving ring nodes connected. Five branch router losses each isolate one LAN.')
print('Offline checks only. See evidence/ for the separate Packet Tracer run.')
# Reconcile the saved Packet Tracer state with the intended inventory.
from hashlib import sha256
assert sha256(Path('multi-site-enterprise-network.pkt').read_bytes()).hexdigest()=='18753b4c24e3d16a97f6d0ffab6862d640d57ffe3c6fea2cce8e479d510df7b8'
def expand(x):
 return x.replace('Gi','GigabitEthernet').replace('Fa','FastEthernet')
actual=read('evidence/cabling')
assert len(actual)==len(links)==125
assert sorted(actual)==sorted([a,expand(x),b,expand(y)] for a,x,b,y,t in links)
clients=read('evidence/clients')
assert len(clients)==len({x[1] for x in clients})==84
plan={h:(g,d) for h,v,ip,g,d in hosts if ip=='DHCP'}
assert set(plan)=={x[0] for x in clients}
for h,mac,server,dns,gw in clients:
 assert plan[h]==(gw,dns),h
 assert server in [gw[:-1]+i for i in ('23' if h.startswith(('HQ-','DR-')) else '1')],h
servers={h:ip for h,v,ip,g,d in hosts if v=='40'}
assert sorted(read('evidence/dns'))==sorted([x,y.split('-')[0].lower()+'.aegis.test',ip] for x in servers for y,ip in servers.items())
for n in cfg:
 run=Path('evidence/running',n+'.txt').read_text()
 assert 'hostname '+n+'\n' in run
 if '-SW' in n:
  assert run.count('channel-group 1 mode active')==2
  assert 'spanning-tree mode rapid-pvst' in run
  assert run.count('spanning-tree bpduguard enable')>=6
 elif n!='ISP':
  assert run.count('no passive-interface GigabitEthernet')==2
  assert run.count('ip dhcp pool')==3
  assert run.count('ip access-group')==2
  for line in cfg[n].splitlines():
   if line.startswith(('access-list','ip address','standby','ip nat inside source','default-information','ip access-group','router-id','dns-server')) and not line.endswith('priority 100'):
    assert line in run,(n,line)
print('Saved state matches 125 cables, 84 DHCP server and DNS assignments, 49 DNS records and selected controls on 24 devices.')
