"""/train 학습 과정 페이지: Kaggle 커널 상태·로그를 서버가 45초마다 받아와서 보여줌."""
import json, re, subprocess, threading, time
from pathlib import Path

ROOT = Path(r"E:\Hanjaproject")
KAGGLE = ROOT / ".venv" / "Scripts" / "kaggle.exe"
META = ROOT / "kaggle_kernel" / "kernel-metadata.json"
MODELS = ROOT / "models"
FILES = {  # /train/file?name= 로 보여줄 수 있는 파일만
    "stage_samples.png": ROOT / "train" / "stage_samples.png",
    "aug_examples.png": ROOT / "train" / "aug_examples.png",
    "samples.png": MODELS / "samples.png",
}
STATE = {"kernel": "", "url": "", "status": "아직 시작 안 함", "log": "", "checked": 0, "history": [], "downloaded": False}
LOCK = threading.Lock()
EP_RE = re.compile(r"바퀴\s*(\d+)/(\d+) \| 손실 ([\d.]+) \| 학습정확도\s*([\d.]+)% \| 검증 top-1\s*([\d.]+)% top-5\s*([\d.]+)% \| 학습률 ([\d.]+)")


def _run(args, timeout=60):
    r = subprocess.run([str(KAGGLE), *args], capture_output=True, timeout=timeout, encoding="utf-8", errors="replace",
                       env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    return (r.stdout or "") + (r.stderr or "")


def _fix_text(b: bytes) -> str:
    t = b.decode("utf-8", errors="replace")
    try:  # CLI가 UTF-8 로그를 latin-1로 잘못 풀어 출력하는 경우 되돌림
        t2 = t.encode("latin-1").decode("utf-8", errors="replace")
        if t2.count("\ufffd") <= t.count("\ufffd") + 5:
            t = t2
    except UnicodeEncodeError:
        pass
    t = re.sub(r'\{"stream_name":"\w+","time":[\d.]+,"data":"', "", t)
    return t.replace("\\n", "\n")


def _live_log(ref: str) -> str:
    """kaggle kernels logs -f 를 25초만 받아서 지금까지의 로그를 얻음"""
    cmd = [str(KAGGLE), "kernels", "logs", "-f", ref]
    env = {**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=25, env=env)
        out = r.stdout or b""
    except subprocess.TimeoutExpired as e:
        out = e.stdout or e.output or b""
    return _fix_text(out)


def _parse_history(log):
    hist = []
    for m in EP_RE.finditer(log):
        hist.append({"epoch": int(m[1]), "epochs": int(m[2]), "loss": float(m[3]), "train_acc": float(m[4]),
                     "val_top1": float(m[5]), "val_top5": float(m[6]), "lr": float(m[7])})
    return hist


def poll_once():
    if not META.exists():
        return
    ref = json.loads(META.read_text(encoding="utf-8"))["id"]
    st = _run(["kernels", "status", ref])
    raw = st.strip().splitlines()[-1] if st.strip() else "?"
    status = raw
    for key, ko in (("QUEUED", "대기열에서 GPU 기다리는 중"), ("RUNNING", "GPU로 학습 중"), ("COMPLETE", "학습 완료"),
                    ("ERROR", "오류로 멈춤"), ("CANCEL", "취소됨")):
        if key in raw.upper():
            status = ko
            break
    log = _live_log(ref) if "RUNNING" in raw.upper() or "COMPLETE" in raw.upper() or "ERROR" in raw.upper() else ""
    hist = _parse_history(log)
    done = "COMPLETE" in status.upper()
    if done and not (MODELS / "model.pt").exists():
        MODELS.mkdir(exist_ok=True)
        _run(["kernels", "output", ref, "-p", str(MODELS), "-o"], timeout=900)
    if (MODELS / "metrics.json").exists():
        try:
            mh = json.loads((MODELS / "metrics.json").read_text(encoding="utf-8")).get("history")
            if mh and len(mh) >= len(hist):
                hist = [{**h, "epochs": len(mh)} for h in mh]
        except Exception:
            pass
    with LOCK:
        STATE.update(kernel=ref, url=f"https://www.kaggle.com/code/{ref}", status=status, log=log[-30000:],
                     checked=int(time.time()), history=hist, downloaded=(MODELS / "model.pt").exists())


def loop():
    while True:
        try:
            poll_once()
        except Exception as e:
            with LOCK:
                STATE["status"] = f"상태 확인 오류: {e}"
        time.sleep(600 if STATE.get("downloaded") and STATE.get("status") == "학습 완료" else 45)


def start():
    threading.Thread(target=loop, daemon=True).start()


def status_json():
    with LOCK:
        d = dict(STATE)
    lab = ROOT / "kaggle_upload" / "stats.json"
    d["dataset"] = json.loads(lab.read_text(encoding="utf-8")) if lab.exists() else None
    m = MODELS / "metrics.json"
    d["metrics"] = json.loads(m.read_text(encoding="utf-8")) if m.exists() else None
    s = MODELS / "samples.json"
    d["samples"] = json.loads(s.read_text(encoding="utf-8")) if s.exists() else None
    d["files"] = [k for k, p in FILES.items() if p.exists()]
    return d


PAGE = r"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title data-i18n="tr_title">학습 과정</title><script src="/i18n.js"></script>
<style>
body{background:#121212;color:#e8e8e8;font-family:'Malgun Gothic',sans-serif;margin:0;padding:20px 28px;max-width:1200px}
a{color:#4fc3f7}h1{font-size:22px}h2{font-size:17px;margin-top:28px;border-bottom:1px solid #2e2e2e;padding-bottom:6px}
.card{background:#1e1e1e;border:1px solid #2e2e2e;border-radius:8px;padding:14px 16px;margin:10px 0}
.muted{color:#a0a0a0;font-size:13px}pre{background:#0b0b0b;border:1px solid #2e2e2e;padding:10px;height:380px;overflow:auto;font-size:12.5px;white-space:pre-wrap}
table{border-collapse:collapse;font-size:13px}td,th{border:1px solid #2e2e2e;padding:4px 10px;text-align:right}th{background:#1a1a1a}
.badge{display:inline-block;padding:3px 10px;border-radius:12px;background:#263238;color:#4fc3f7;font-weight:bold}
img.pix{image-rendering:pixelated;border:1px solid #2e2e2e;max-width:100%}
.legend span{margin-right:14px;font-size:13px}.ok{color:#81c784}.ng{color:#e57373}
.samp{display:inline-block;width:120px;margin:4px;font-size:13px}
</style></head><body>
<div style="display:flex;justify-content:space-between;align-items:center"><h1 data-i18n="tr_h1">한자 인식 모델 학습 과정</h1><label class="muted"><span data-i18n="lang_label">언어</span> <select id="langSelect"></select></label></div>
<div class="muted"><a href="/" data-i18n="tr_back">← 뷰어로 돌아가기</a> · <span data-i18n="tr_poll"></span></div>

<h2 data-i18n="tr_s1"></h2>
<div class="card"><span class="badge" id="status">...</span> <span class="muted" id="checked"></span>
<div style="margin-top:8px"><span data-i18n="tr_kaggle"></span> <a id="klink" target="_blank"></a></div></div>

<h2 data-i18n="tr_s2"></h2>
<div class="card"><div class="muted" data-i18n="tr_s2_desc"></div>
<div id="ds"></div>
<div class="muted" style="margin-top:10px" data-i18n="tr_stage_samples"></div>
<img class="pix" id="stageimg" style="width:640px"></div>

<h2 data-i18n="tr_s3"></h2>
<div class="card"><div class="muted" data-i18n="tr_s3_desc">같은 이미지를 매번 조금씩 돌리고, 키우고, 굵게/가늘게, 번지게, 손글씨처럼 얇은 선으로 바꿔서 보여줘요. 모델이 사진 한 장을 외우지 않고 "모양의 핵심"을 배우게 하는 장치예요. 맨 왼쪽이 원본이에요.</div>
<img class="pix" id="augimg" style="width:640px"></div>

<h2 data-i18n="tr_s4"></h2>
<div class="card"><div class="muted" data-i18n="tr_s4_desc">손실(빨강, 오른쪽 축)은 "얼마나 틀렸나"라서 내려가야 좋고, 정확도(왼쪽 축)는 올라가야 좋아요. 학습정확도보다 검증정확도가 많이 낮으면 외우기만 한 것(과적합)이에요.</div>
<div class="legend"><span style="color:#4fc3f7">■ <i data-i18n="tr_lg_top1"></i></span><span style="color:#81c784">■ <i data-i18n="tr_lg_top5"></i></span><span style="color:#ffb74d">■ <i data-i18n="tr_lg_train"></i></span><span style="color:#e57373">■ <i data-i18n="tr_lg_loss"></i></span></div>
<svg id="chart" width="900" height="300"></svg>
<div id="perstage"></div></div>

<h2 data-i18n="tr_s5"></h2>
<pre id="log" data-i18n="tr_loading"></pre>

<h2 data-i18n="tr_s6"></h2>
<div class="card" id="result"><span class="muted" data-i18n="tr_s6_wait"></span></div>

<script>
const KO=new Proxy({}, {get:(_, c)=>stageName(c)});
let lastD=null;
function chart(h){
  const svg=document.getElementById("chart"),W=900,H=300,L=45,R=50,T=10,B=30;
  if(!h.length){svg.innerHTML='<text x="20" y="40" fill="#a0a0a0">'+t("tr_chart_wait")+'</text>';return;}
  const n=h[0].epochs||h.length, maxLoss=Math.max(...h.map(e=>e.loss))*1.05;
  const x=i=>L+(W-L-R)*(i-1)/Math.max(1,n-1), y=v=>T+(H-T-B)*(1-v/100), yl=v=>T+(H-T-B)*(1-v/maxLoss);
  let s="";
  for(let v=0;v<=100;v+=20){s+=`<line x1="${L}" x2="${W-R}" y1="${y(v)}" y2="${y(v)}" stroke="#2e2e2e"/><text x="${L-6}" y="${y(v)+4}" fill="#a0a0a0" font-size="11" text-anchor="end">${v}%</text>`;}
  for(let i=1;i<=n;i+=Math.ceil(n/10)) s+=`<text x="${x(i)}" y="${H-10}" fill="#a0a0a0" font-size="11" text-anchor="middle">${i}</text>`;
  s+=`<text x="${W-R+8}" y="${yl(maxLoss/1.05)+4}" fill="#e57373" font-size="11">${(maxLoss/1.05).toFixed(1)}</text>`;
  const line=(f,c)=>`<polyline fill="none" stroke="${c}" stroke-width="2" points="${h.map(e=>x(e.epoch)+","+f(e)).join(" ")}"/>`+h.map(e=>`<circle cx="${x(e.epoch)}" cy="${f(e)}" r="2.5" fill="${c}"/>`).join("");
  s+=line(e=>y(e.val_top1),"#4fc3f7")+line(e=>y(e.val_top5),"#81c784")+line(e=>y(e.train_acc),"#ffb74d")+line(e=>yl(e.loss),"#e57373");
  svg.innerHTML=s;
  const last=h[h.length-1];
  document.getElementById("perstage").innerHTML=`<div class="muted" style="margin-top:6px">${t("tr_epoch_line",{e:last.epoch,n:n,a:last.val_top1,b:last.val_top5,lr:last.lr})}</div>`;
}
async function tick(){
  lastD=await (await fetch("/api/train_status")).json();
  render(lastD);
}
function render(d){
  document.getElementById("status").textContent=trKaggleStatus(d.status);
  document.getElementById("checked").textContent=d.checked?t("tr_checked",{t:new Date(d.checked*1000).toLocaleTimeString(document.documentElement.lang)}):"";
  const k=document.getElementById("klink"); k.href=d.url; k.textContent=d.url||t("tr_none");
  if(d.dataset){
    let h=`<div style="margin:8px 0">${t("tr_ds_line",{c:fmtNum(d.dataset.classes),t:fmtNum(d.dataset.total)})}</div><table><tr><th>${t("tr_era")}</th><th>${t("tr_train")}</th><th>${t("tr_val")}</th></tr>`;
    for(const [st,v] of Object.entries(d.dataset.per_stage)) h+=`<tr><td style="text-align:left">${KO[st]||st}</td><td>${fmtNum(v.train)}</td><td>${fmtNum(v.val)}</td></tr>`;
    document.getElementById("ds").innerHTML=h+"</table>";
  }
  if(d.files.includes("stage_samples.png")) document.getElementById("stageimg").src="/train/file?name=stage_samples.png";
  if(d.files.includes("aug_examples.png")) document.getElementById("augimg").src="/train/file?name=aug_examples.png";
  chart(d.history||[]);
  const lg=document.getElementById("log"), atBottom=lg.scrollTop+lg.clientHeight>=lg.scrollHeight-20;
  lg.textContent=d.log?trLog(d.log):t("tr_nolog"); if(atBottom) lg.scrollTop=lg.scrollHeight;
  if(d.metrics){
    let h=`<div>${t("tr_final",{a:d.metrics.top1,b:d.metrics.top5})}</div><table style="margin:8px 0"><tr><th>${t("tr_era")}</th><th>${t("tr_count")}</th><th>top-1</th><th>top-5</th></tr>`;
    for(const [st,v] of Object.entries(d.metrics.per_stage)) h+=`<tr><td style="text-align:left">${KO[st]||st}</td><td>${fmtNum(v.n)}</td><td>${v.top1}%</td><td>${v.top5}%</td></tr>`;
    h+="</table>";
    if(d.samples&&d.files.includes("samples.png")){
      h+=`<div class="muted">${t("tr_samples")}</div><img class="pix" src="/train/file?name=samples.png" style="width:512px"><div>`;
      for(const s of d.samples) h+=`<span class="samp ${s.pred[0]==s.true?'ok':'ng'}">[${KO[s.stage]}] ${s.true} → ${s.pred.join(" ")}</span>`;
      h+="</div>";
    }
    document.getElementById("result").innerHTML=h;
  }
}
buildLangSelect(()=>{ if(lastD) render(lastD); });
applyI18n();
tick(); setInterval(tick,15000);
</script></body></html>"""
