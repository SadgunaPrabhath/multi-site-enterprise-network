from pathlib import Path
import csv
sites='HQ MUM LON SEA DR SIN TYO'.split()
vl={10:'IT',20:'HR',30:'FIN',40:'SERVERS',99:'MGMT'}
mask='255.255.255.0'
links=[]
hosts=[]
routers={}
ring=[]
def link(a,x,b,y,c):links.append([a,x,b,y,c])
def save(n,c):
 Path('configs',n+'.cfg').write_text('enable\nconfigure terminal\nhostname '+n+'\nno ip domain-lookup\n'+c+'\nend\nwrite memory\n')
def port(i,s):return f'interface {i}\n{s}\nno shutdown\nexit\n'
def wan(i,a):return f'10.250.0.{4*i+a}'
for j,s in enumerate(sites,1):
 dual=s in ['HQ','DR']
 def net(v):return f'10.{j}.{v}.'
 for k in range(1,2+dual):
  r=f'{s}-R{k}'
  ring.append(r)
  link(r,'Gi0/0',f'{s}-SW{k}','Gi0/1','straight')
  c=port('GigabitEthernet0/0','description LAN')
  for v in vl:
   a=net(v)
   t=f'encapsulation dot1Q {v}\nip address {a}{k+1 if dual else 1} {mask}'
   if dual:t+=f'\nstandby {v} ip {a}1\nstandby {v} priority {120 if k==1 else 100}\nstandby {v} preempt'
   if v in (20,30):t+=f'\nip access-group {100+v} in'
   if s in ('HQ','DR'):t+='\nip nat inside'
   c+=port(f'GigabitEthernet0/0.{v}',t)
   if v in (10,20,30):
    lo,hi=((101,150) if k==1 else (151,200))
    c+=f'ip dhcp excluded-address {a}1 {a}{lo-1}\nip dhcp excluded-address {a}{hi+1} {a}254\nip dhcp pool USERS{v}\nnetwork {a}0 {mask}\ndefault-router {a}1\ndns-server {net(40)}10\nexit\n'
   if v in (20,30):
    for d in (10,50-v,99):c+=f'access-list {100+v} deny ip any 10.0.{d}.0 0.255.0.255\n'
    c+=f'access-list {100+v} permit ip any any\n'
  routers[r]=c
 for k in [1,2]:
  sw=f'{s}-SW{k}'
  c='spanning-tree mode rapid-pvst\n'
  for v,name in vl.items():c+=f'vlan {v}\nname {name}\nexit\n'
  trunk='switchport mode trunk\nswitchport trunk allowed vlan 10,20,30,40,99'
  c+=f'spanning-tree vlan 10,20,30,40,99 priority {24576 if k==1 else 28672}\n'
  uplink=dual and k==1
  if uplink:c+='vlan 90\nname TRANSIT\nexit\n'+port('FastEthernet0/22','switchport mode access\nswitchport access vlan 90')
  if dual or k==1:c+=port('GigabitEthernet0/1',trunk+(',90' if uplink else ''))
  else:c+='interface GigabitEthernet0/1\nshutdown\nexit\n'
  for q in [23,24]:
   c+=port(f'FastEthernet0/{q}',trunk+'\nchannel-group 1 mode active')
   if k==1:link(sw,f'Fa0/{q}',s+'-SW2',f'Fa0/{q}','cross')
  c+=port('Port-channel1',trunk)
  c+=port('Vlan99',f'ip address {net(99)}{10+k} {mask}')+f'ip default-gateway {net(99)}1\n'
  for q,v in enumerate([10,20,30,10,20,30,40],1):
   if v==40 and k==2:break
   h=f'{s}-{vl[v]}-{k+2*(q>3)}' if v!=40 else s+'-SRV1'
   link(sw,f'Fa0/{q}',h,'Fa0','straight')
   hosts.append([h,v,net(v)+'10' if v==40 else 'DHCP',net(v)+'1',net(40)+'10'])
   c+=port(f'FastEthernet0/{q}',f'switchport mode access\nswitchport access vlan {v}\nspanning-tree portfast\nspanning-tree bpduguard enable')
  for q in range(8 if k==1 else 7,22 if uplink else 23):c+=f'interface FastEthernet0/{q}\nshutdown\nexit\n'
  c+='interface GigabitEthernet0/2\nshutdown\nexit'
  first,*blocks=c.split('interface ')
  def order(b):
   return ('PFGV'.index(b[0]),int(b.split('\n')[0].split('/')[-1]) if '/' in b.split('\n')[0] else 0)
  save(sw,first+'\n'.join('interface '+b.strip() for b in sorted(blocks,key=order)))
isp=port('Loopback0','ip address 203.0.113.10 255.255.255.255')
for i,r in enumerate(ring):
 b=ring[(i+1)%len(ring)]
 link(r,'Gi0/1',b,'Gi0/2','cross')
 for n,x in [(r,1),(b,2)]:
  routers[n]+=port('GigabitEthernet0/'+str(x),f'ip address {wan(i,x)} 255.255.255.252'+('\nip nat inside' if n.startswith(('HQ','DR')) else ''))
for i,r in enumerate(ring):
 c=routers[r]
 edge=r in ['HQ-R1','DR-R1']
 if edge:
  z=int(r=='DR-R1')
  link(r[:2]+'-SW1','Fa0/22','ISP',f'Gi0/{z}','straight')
  isp+=port(f'GigabitEthernet0/{z}',f'ip address 198.51.100.{4*z+1} 255.255.255.252')
  c+=port('GigabitEthernet0/0.90',f'encapsulation dot1Q 90\nip address 198.51.100.{4*z+2} 255.255.255.252\nip nat outside')
  c+=f'access-list 1 permit 10.0.0.0 0.255.255.255\nip nat inside source list 1 interface GigabitEthernet0/0.90 overload\nip route 0.0.0.0 0.0.0.0 198.51.100.{4*z+1}\n'
 c+=f'router ospf 1\nrouter-id 10.255.0.{i+1}\npassive-interface default\nno passive-interface GigabitEthernet0/1\nno passive-interface GigabitEthernet0/2\nnetwork 10.0.0.0 0.255.255.255 area 0\n'
 if edge:c+=f'default-information originate\n'
 save(r,c+'exit')
save('ISP',isp)
for f,rows in [('links',[['device','port','peer','peer_port','cable']]+links),('hosts',[['host','vlan','address','gateway','dns']]+hosts)]:
 with open(f+'.csv','w',newline='') as out:csv.writer(out).writerows(rows)
