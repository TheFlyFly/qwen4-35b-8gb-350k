import argparse,csv,itertools,json,re,statistics,time,urllib.request as u,urllib.parse as up
p=argparse.ArgumentParser()
p.add_argument('--url',default='http://127.0.0.1:8080/v1')
p.add_argument('--model',default='Qwen4-35B-A3B-GGUF')
p.add_argument('--output',default='reasoning-effort.csv')
p.add_argument('--guard-hud',action='store_true')
a=p.parse_args()
url=a.url.rstrip("/")
x=up.urlsplit(url)
if x.scheme!='http' or x.hostname!='127.0.0.1' or x.path!='/v1' or x.username or x.password or x.query or x.fragment:p.error('use a local IPv4 loopback /v1 URL')
op=u.build_opener(u.ProxyHandler({}))
cases=[
('inclusion-crt','Return a JSON array. Give three values: count integers from 1 to 500 inclusive divisible by 6 or 10 but not 15; least positive n that is 2 mod 5, 3 mod 7, 4 mod 9; and probability of two aces drawn from a standard deck without replacement as fraction string.',[101,157,'1/221']),
('routes','Return JSON containing [count, earliest]. Count all length-five strings formed from A B C: exactly two As, no equal adjacent characters, ending in B. For earliest, give the lexicographically first valid string.',None),
('nested-list','Return only a JSON array matching Python 3 stdout values (not Python repr). Code: a=[[1],[2],[3]]; b=a[:]; a[0].append(4); b[1]=a[0]; a[2]=[5]; b[2].append(6); print([a,b, a[0] is b[1], a[2] is b[2]])',[[[1,4],[2],[5]],[[1,4],[1,4],[3,6]],True,False])
]
vv=[''.join(x) for x in itertools.product('ABC',repeat=5) if x[-1]=='B' and x.count('A')==2 and all(i!=j for i,j in zip(x,x[1:]))]
cases[1]=(*cases[1][:2],[len(vv),min(vv)])
levels=['low','medium','high']
keys='case effort prompt_tokens cached_tokens completion_tokens reasoning_tokens prefill_tps decode_tps first_reasoning_s first_visible_s wall_s finish correct'.split()
def request(q,level):
 b=dict(model=a.model,messages=[dict(role='user',content=q)],reasoning_effort=level,reasoning_budget_tokens=0,max_tokens=-1,stream=True,stream_options={'include_usage':True},temperature=0,seed=41)
 now=time.monotonic(); first=None; thought=None; visible=''; tick={}; use={}; finish=None; done=False
 with op.open(u.Request(url+'/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json'}),timeout=600) as f:
  for l in f:
   if not l.startswith(b'data: '):continue
   v=l[6:].strip()
   if v==b'[DONE]':done=True;break
   d=json.loads(v)
   if d.get('error'):raise RuntimeError('server reported an error')
   for c in d.get('choices',[]):
    dl=c.get('delta',{})
    if dl.get('reasoning_content') and thought is None:thought=time.monotonic()-now
    if dl.get('content'):
     if first is None:first=time.monotonic()-now
     visible+=dl['content']
    if c.get('finish_reason'):finish=c['finish_reason']
   use=d.get('usage') or use;tick=d.get('timings') or tick
 if not done or not use or not tick:raise RuntimeError('incomplete stream or missing Strata timing')
 return dict(prompt_tokens=use['prompt_tokens'],cached_tokens=use.get('prompt_tokens_details',{}).get('cached_tokens',0),completion_tokens=use['completion_tokens'],reasoning_tokens=use.get('completion_tokens_details',{}).get('reasoning_tokens'),prefill_tps=tick['prompt_per_second'],decode_tps=tick['predicted_per_second'],first_reasoning_s=round(thought,3) if thought is not None else None,first_visible_s=round(first,3) if first is not None else None,wall_s=round(time.monotonic()-now,3),finish=finish),visible
with open(a.output,'x',newline='',encoding='utf-8') as f:
 w=csv.DictWriter(f,keys);w.writeheader()
 for i,(key,q,expected) in enumerate(cases):
  for lev in levels[i:]+levels[:i]:
   if a.guard_hud:
    with op.open('http://127.0.0.1:8080/hud/api/stats',timeout=3) as r:
     if json.load(r).get('is_streaming'):raise RuntimeError('workbench in use')
   row,out=request(q,lev)
   try:
    data=json.loads(out.strip().removeprefix('\x60\x60\x60json').removeprefix('\x60\x60\x60').removesuffix('\x60\x60\x60').strip())
    if key=='inclusion-crt' and isinstance(data,list):data=[int(z) if isinstance(z,str) and z.isdigit() else z for z in data]
    ok=data==expected
   except (ValueError,TypeError):ok=False
   row.update(case=key,effort=lev,correct=ok)
   w.writerow(row);f.flush();print(json.dumps(row),flush=True)

