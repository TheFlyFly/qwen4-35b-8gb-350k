import argparse,json,pathlib
p=argparse.ArgumentParser(description="Build a machine-local Strata 350K configuration.")
for v in ("exe","trunk","pack","ple","draft","vocab","output"):
 p.add_argument("--"+v,required=True,type=pathlib.Path)
p.add_argument("--profile",type=pathlib.Path)
p.add_argument("--gpu",type=int,default=0)
a=p.parse_args()
for n in ("exe","trunk","ple","draft","vocab"):
 if not getattr(a,n).is_file():p.error("--"+n+" must be an existing file")
if not (a.pack/"tokenizer").exists():p.error("--pack must contain tokenizer")
if a.profile and not a.profile.is_file():p.error("--profile must exist")
def ab(x):return str(x.resolve())
args=["--pack",ab(a.pack),"--native",ab(a.trunk),"--native-dense-gguf",ab(a.trunk),"--ple-gguf",ab(a.ple),"--ple-io","mmap","--expert-cache","auto","--resident-experts","--prefill","3072","--max-context","358400","--kv","k8v4","--vram-reserve-mib","512","--kv-resident","20480","--rope-scaling","yarn","--rope-scale","1.3671875","--adapt-min-gain","3","--conversation-cache-mib","0","--adapt-every","4","--prompt-cache-tail","--adapt-async","1","--mtp-draft-vocab",ab(a.vocab),"--draft","dflash2","--draft-model",ab(a.draft),"--draft-fallback","none","--draft-tap","block-input","--spec","6","--draft-conf","0.35"]
if a.profile:args+=["--expert-profile",ab(a.profile)]
cfg=dict(exe=ab(a.exe),cwd=ab(a.trunk.parent),arch="qwen4exp_q4_lite",args=args,tokenizer=ab(a.pack/"tokenizer"),model_name="Qwen4-35B-A3B-GGUF",reasoning_effort="low",backend="cuda",gpu=[a.gpu],env={"CUDA_DEVICE_ORDER":"PCI_BUS_ID"},drafting="manual")
with a.output.open("x",encoding="utf-8") as f:json.dump(cfg,f,indent=2)
print(a.output)

