# Test the checker with faults in an isolated copy.
from pathlib import Path
import tempfile, subprocess, shutil, sys
def run(root):
 return subprocess.run([sys.executable,'verify.py'],cwd=root,capture_output=True,text=True)
with tempfile.TemporaryDirectory() as work:
 root=Path(work)
 for file in ['verify.py','hosts.csv','links.csv','multi-site-enterprise-network.pkt']:
  shutil.copy(file,root)
 for folder in ['configs','evidence']:
  shutil.copytree(folder,root/folder)
 assert run(root).returncode==0
 for file,old,new in [
  ('links.csv','HQ-SW1,Fa0/2,','HQ-SW1,Fa0/1,'),
  ('configs/MUM-R1.cfg','deny ip any 10.0.30.0','deny ip any 10.0.40.0'),
  ('configs/HQ-R1.cfg','10.250.0.1 255','10.250.0.9 255'),
  ('evidence/clients.csv','10.1.40.10','10.7.40.10'),
  ('evidence/running/HQ-SW1.txt','channel-group 1 mode active','channel-group 1 mode on')]:
  p=root/file
  data=p.read_text()
  assert old in data
  p.write_text(data.replace(old,new,1))
  result=run(root)
  assert result.returncode!=0 and 'AssertionError' in result.stderr,file
  p.write_text(data)
  print('Detected',file,old,'->',new)
