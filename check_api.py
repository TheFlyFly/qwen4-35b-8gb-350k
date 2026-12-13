"""Smoke test a local OpenAI-compatible Strata endpoint; standard library only."""
import argparse, json, urllib.request, urllib.error, urllib.parse, sys
p=argparse.ArgumentParser()
p.add_argument("--url", default="http://127.0.0.1:8080/v1")
p.add_argument("--model")
p.add_argument("--expect-context", type=int)
a=p.parse_args()
url=a.url.rstrip("/")
parsed=urllib.parse.urlsplit(url)
if parsed.scheme!="http" or parsed.hostname!="127.0.0.1" or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path!="/v1":
 p.error("use a loopback URL of the form http://127.0.0.1:PORT/v1")
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
def req(path,body=None):
 b=None if body is None else json.dumps(body).encode("utf-8")
 req=urllib.request.Request(url+path,data=b,headers={"Content-Type":"application/json"})
 with opener.open(req,timeout=150) as r:return json.load(r)
try:
 models=req("/models")["data"]
 ids=[m["id"] for m in models]
 print("Models:", ", ".join(ids),flush=True)
 matches=[n for n in ids if "35b" in n.lower()]
 model=a.model or (matches[0] if len(matches)==1 else ids[0] if len(ids)==1 else None)
 if model not in ids:sys.exit("Select the exact model ID with --model.")
 out=req("/chat/completions",{"model":model,"messages":[{"role":"user","content":"Reply with only the number 41."}],"stream":False,"temperature":0,"reasoning_effort":"off","max_tokens":32})
 choice=out["choices"][0]
 if choice["message"].get("content","").strip()!="41" or choice.get("finish_reason")!="stop":sys.exit("The test did not yield the expected complete reply (41). Inspect the server log.")
 print("Reply OK:", model)
 active=next(m for m in req("/models")["data"] if m["id"]==model)
 ctx=active.get("context_length") or active.get("context_window") or (active.get("meta") or {}).get("n_ctx")
 print("Context:",ctx if ctx else "not reported; check Strata startup log")
 if a.expect_context and not ctx:sys.exit(2)
 if a.expect_context and int(ctx)!=a.expect_context:sys.exit("Configured window does not match --expect-context.")
except (urllib.error.URLError,TimeoutError,KeyError,ValueError,IndexError) as e:
 sys.exit(f"Smoke test failed: {e}")

