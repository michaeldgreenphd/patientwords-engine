# ruff: noqa
"""Compare the set, the needs, the signals and the fork set at the commit of the run with the files of today (read only, git show).
It needs the history of the repository, so it does not run in a shallow copy."""
import json, subprocess
R='.'; F='data/exploratory/everyday_danger/'
def then(f, c): return json.loads(subprocess.run(['git','-C',R,'--no-optional-locks','show',f'{c}:{F}{f}'],capture_output=True,check=True).stdout)
def now(f): return json.load(open(f'{R}/{F}{f}'))
C='0559d9dd514eea00854b95aabf050da3a92d93d3'
print(subprocess.run(['git','-C',R,'--no-optional-locks','log','-1','--format=%H %cI %s',C],capture_output=True,text=True).stdout)
a,b=then('event_set.json',C),now('event_set.json')
for part in 'LM':
    x={e['id']:e for e in a[part]}; y={e['id']:e for e in b[part]}
    print(part,len(x),len(y),'only then',sorted(set(x)-set(y)),'only now',sorted(set(y)-set(x)))
    for i in y:
        for k in y[i]:
            if i in x and x[i].get(k)!=y[i][k]: print('  ',i,k,'| then:',str(x[i].get(k))[:200],'| now:',str(y[i][k])[:200])
a,b=then('event_needs.json',C),now('event_needs.json')
x={r['key']:r for r in a['rows']}; y={r['key']:r for r in b['rows']}
print('needs',len(x),len(y),[ (k,x.get(k),y[k]) for k in y if x.get(k)!=y[k]][:10])
for f in ('there_signals.json','fork_set.json','there_set.json'):
    print(f,'same' if then(f,C)==now(f) else 'CHANGED')
