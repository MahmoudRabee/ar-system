from pathlib import Path
import hashlib,json
root=Path(__file__).resolve().parent
def check(condition,label):
    if not condition:raise ValueError(label)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
files=set()
for line in (root/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
    h,n=line.split('  ',1)
    p=root/n
    check(p.resolve().is_relative_to(root) and sha(p)==h,n)
    files.add(p)
check(files=={p for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'},'inventory')
print('Verified',len(files),'files')
ev=root/'evidence'
def load(n):return json.loads((ev/n).read_bytes())
for key,runs in load('runs.json').items():
    found={}
    for run in runs:
        data=load(run['file']+'.json')
        check(data['errors']==[],key)
        for g in run['cases']:
            check(g not in found and data[g]['ok'] is True and all(data[g]['checks'].values()),g)
            found[g]=True
    check(set(found)=={f'G{i:02}' for i in range(1,22)},key)
    print(key,len(found))
check(json.loads((root/'share-summary/summary.json').read_bytes())==found,'summary')
for name,num in [('trial',26),('final-delete',17)]:
    lines=(ev/(name+'.txt')).read_text(encoding='utf8').splitlines()
    check(len(lines)==num and all(x.startswith('PASS ') for x in lines),name)
    print(name,num)
check(load('gas.json')['passed']==load('gas.json')['total']==11,'gas')
check(sha(root/'Trial.html')=='e5e4ce0ee9e6c834d0a1253875a6770f36761a41d6ef82848380b136fa672dfe','trial hash')
print('Integrity and recorded checks only. Inspect open risks before any pilot.')
