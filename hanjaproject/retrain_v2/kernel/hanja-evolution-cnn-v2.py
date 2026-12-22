# Kaggle GPU 학습: 갑골문~초서 + 폰트 64x64 이미지로 한자 분류 CNN
import glob, json, math, os, subprocess, sys, time
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "onnx"], check=False)
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
np.random.seed(0); torch.manual_seed(0); torch.cuda.manual_seed_all(0)

t0 = time.time()
TIME_LIMIT = 3.2 * 3600
os.makedirs('/kaggle/working', exist_ok=True)
dev = "cuda" if torch.cuda.is_available() else "cpu"
print("device", dev, torch.__version__, flush=True)
npz = glob.glob("/kaggle/input/**/data.npz", recursive=True)[0]
lab = json.load(open(os.path.join(os.path.dirname(npz), "labels.json"), encoding="utf-8"))
d = np.load(npz)
X, Y, S, SP = d["x"], d["y"].astype(np.int64), d["stage"].astype(np.int64), d["split"]
NC, STAGES = len(lab["chars"]), lab["stages"]
tr, va = np.where(SP == 0)[0], np.where(SP == 1)[0]
KO = {"OBC": "갑골문", "BI": "금문", "SAC": "춘추", "WSC": "전국", "SS": "소전", "CS": "예서", "RUNNING": "행서", "CURSIVE": "초서", "FONT": "현대폰트"}
print("\n[1단계] 데이터 불러오기", flush=True)
print(f"  글자 종류(클래스) {NC}개, 학습용 {len(tr):,}장, 검증용 {len(va):,}장 (검증용은 학습에 안 쓰고 실력 확인에만 씀)")
for i, st in enumerate(STAGES):
    print(f"  - {KO.get(st, st):6s}: 학습 {int(((S == i) & (SP == 0)).sum()):7,}장 / 검증 {int(((S == i) & (SP == 1)).sum()):6,}장")
print("  이미지는 64x64 흑백, 글자=흰색 배경=검정으로 맞춰 둠", flush=True)
Xg = torch.from_numpy(X).to(dev)            # uint8 N,64,64 전부 GPU에
Yg, Sg = torch.from_numpy(Y).to(dev), torch.from_numpy(S).to(dev)


def block(cin, cout, stride):
    return nn.ModuleDict(dict(
        c1=nn.Conv2d(cin, cout, 3, stride, 1, bias=False), b1=nn.BatchNorm2d(cout),
        c2=nn.Conv2d(cout, cout, 3, 1, 1, bias=False), b2=nn.BatchNorm2d(cout),
        sc=nn.Sequential() if stride == 1 and cin == cout else nn.Sequential(nn.Conv2d(cin, cout, 1, stride, bias=False), nn.BatchNorm2d(cout))))


class Net(nn.Module):
    def __init__(self, nc, n_stage):
        super().__init__()
        self.stem = nn.Sequential(nn.Conv2d(1, 48, 3, 1, 1, bias=False), nn.BatchNorm2d(48), nn.ReLU(inplace=True))
        cfg = [(48, 64, 2), (64, 64, 1), (64, 128, 2), (128, 128, 1), (128, 256, 2), (256, 256, 1), (256, 512, 2), (512, 512, 1)]
        self.blocks = nn.ModuleList(block(*c) for c in cfg)
        self.drop = nn.Dropout(0.25)
        self.fc = nn.Linear(512, nc)
        self.stage_fc = nn.Linear(512, n_stage)

    def forward(self, x):
        x = self.stem(x)
        for b in self.blocks:
            h = F.relu(b["b1"](b["c1"](x)), inplace=True)
            x = F.relu(b["b2"](b["c2"](h)) + b["sc"](x), inplace=True)
        f = F.adaptive_avg_pool2d(x, 1).flatten(1)
        return self.fc(self.drop(f)), self.stage_fc(f)


def augment(x):  # x: B,1,64,64 float 0..1, 글자 흰색
    B = x.shape[0]
    ang = (torch.rand(B, device=dev) - 0.5) * math.radians(24)
    sc = 0.78 + torch.rand(B, device=dev) * 0.34
    sx = sc * (1 + (torch.rand(B, device=dev) - 0.5) * 0.2)
    sh = (torch.rand(B, device=dev) - 0.5) * 0.25
    tx, ty = (torch.rand(B, device=dev) - 0.5) * 0.2, (torch.rand(B, device=dev) - 0.5) * 0.2
    c, s = torch.cos(ang), torch.sin(ang)
    theta = torch.stack([torch.stack([c / sx, -s / sc + sh, tx], 1), torch.stack([s / sx, c / sc, ty], 1)], 1)
    x = F.grid_sample(x, F.affine_grid(theta, x.shape, align_corners=False), align_corners=False)
    r = torch.rand(B, device=dev)
    dil = F.max_pool2d(x, 3, 1, 1)
    ero = -F.max_pool2d(-x, 3, 1, 1)
    x = torch.where((r < 0.2)[:, None, None, None], dil, x)
    x = torch.where(((r >= 0.2) & (r < 0.4))[:, None, None, None], ero, x)
    # 손글씨 캔버스 흉내: 이진화 후 얇은 선(가장자리)만 남기기
    r2 = torch.rand(B, device=dev)
    binx = (x > 0.35).float()
    thin = (binx - (-F.max_pool2d(-binx, 3, 1, 1))).clamp(0, 1)
    thin = F.max_pool2d(thin, 3, 1, 1) * 0.5 + binx * 0.0
    skel = binx * (F.avg_pool2d(binx, 5, 1, 2) < 0.75).float()
    x = torch.where((r2 < 0.1)[:, None, None, None], binx, x)
    x = torch.where(((r2 >= 0.1) & (r2 < 0.18))[:, None, None, None], skel.clamp(0, 1), x)
    k = torch.tensor([1., 2., 1.], device=dev)
    k = (k[:, None] * k[None, :]) / 16
    blur = F.conv2d(x, k[None, None], padding=1)
    x = torch.where((torch.rand(B, device=dev) < 0.25)[:, None, None, None], blur, x)
    gain = 0.6 + torch.rand(B, 1, 1, 1, device=dev) * 0.6
    x = x * gain + torch.randn_like(x) * (torch.rand(B, 1, 1, 1, device=dev) * 0.08)
    # 일부는 잘린 부분/가림
    return x.clamp(0, 1)


def to_in(idx, aug):
    x = Xg[idx].float().unsqueeze(1) / 255.0
    if aug:
        x = augment(x)
    return (x - 0.2) / 0.3


model = Net(NC, len(STAGES)).to(dev).to(memory_format=torch.channels_last)
print("\n[2단계] 모델 구조 (작은 ResNet)", flush=True)
print("  입력 64x64 -> 합성곱 층 17개(잔차 블록 8개)가 획·모양 특징을 뽑음 -> 64x64가 4x4로 줄면서 채널 48->512")
print(f"  -> 글자 {NC}개 중 하나를 맞히는 출력 + 보조로 시대(서체) 맞히기 출력")
print(f"  학습할 숫자(파라미터) 수: {sum(p.numel() for p in model.parameters()):,}개", flush=True)
print("\n[3단계] 학습 설정: 매 단계마다 이미지를 무작위로 돌리고·키우고·번지게·얇게(손글씨 흉내) 바꿔서 외우기 대신 일반화하게 함")
print("  손실(loss)=틀린 정도(낮을수록 좋음), top-1=1순위로 맞힌 비율, top-5=5순위 안에 정답이 있는 비율", flush=True)
EPOCHS, BS = 30, 512
steps = EPOCHS * (len(tr) // BS)
opt = torch.optim.SGD(model.parameters(), lr=0.2, momentum=0.9, weight_decay=5e-5, nesterov=True)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=0.2, total_steps=steps, pct_start=0.15)
scaler = torch.amp.GradScaler()
crit = nn.CrossEntropyLoss(label_smoothing=0.1)


@torch.no_grad()
def evaluate():
    model.eval()
    top1 = np.zeros(len(STAGES)); top5 = np.zeros(len(STAGES)); n = np.zeros(len(STAGES))
    for i in range(0, len(va), 2048):
        idx = torch.from_numpy(va[i:i + 2048]).to(dev)
        with torch.autocast("cuda", dtype=torch.float16, enabled=dev == "cuda"):
            lo, _ = model(to_in(idx, False).contiguous(memory_format=torch.channels_last))
        t5 = lo.float().topk(5, 1).indices
        y = Yg[idx]
        c1 = (t5[:, 0] == y).cpu().numpy(); c5 = (t5 == y[:, None]).any(1).cpu().numpy(); s = Sg[idx].cpu().numpy()
        np.add.at(top1, s, c1); np.add.at(top5, s, c5); np.add.at(n, s, 1)
    model.train()
    per = {STAGES[i]: {"n": int(n[i]), "top1": round(top1[i] / n[i] * 100, 2), "top5": round(top5[i] / n[i] * 100, 2)} for i in range(len(STAGES)) if n[i]}
    return {"top1": round(top1.sum() / n.sum() * 100, 2), "top5": round(top5.sum() / n.sum() * 100, 2), "per_stage": per}


step = 0
history = []
print(f"\n[4단계] 학습 시작: {EPOCHS}바퀴(epoch), 한 번에 {BS}장씩", flush=True)
for ep in range(EPOCHS):
    corr = 0; seen = 0
    perm = torch.from_numpy(np.random.permutation(tr)).to(dev)
    tl = 0.0
    for i in range(0, len(perm) - BS + 1, BS):
        if step >= steps:
            break
        idx = perm[i:i + BS]
        x = to_in(idx, True).contiguous(memory_format=torch.channels_last)
        with torch.autocast("cuda", dtype=torch.float16, enabled=dev == "cuda"):
            lo, ls = model(x)
            loss = crit(lo, Yg[idx]) + 0.2 * F.cross_entropy(ls, Sg[idx])
        opt.zero_grad(set_to_none=True)
        scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); sched.step()
        tl += loss.item(); step += 1
        corr += (lo.argmax(1) == Yg[idx]).sum().item(); seen += len(idx)
    m = evaluate()
    h = {"epoch": ep + 1, "loss": round(tl / max(1, len(perm) // BS), 4), "train_acc": round(corr / max(1, seen) * 100, 2),
         "val_top1": m["top1"], "val_top5": m["top5"], "lr": round(sched.get_last_lr()[0], 5), "sec": int(time.time() - t0),
         "per_stage": {k: v["top1"] for k, v in m["per_stage"].items()}}
    history.append(h)
    json.dump(history, open("/kaggle/working/history.json", "w", encoding="utf-8"), ensure_ascii=False)
    ps = " ".join(f"{KO.get(k, k)}{v}" for k, v in h["per_stage"].items())
    print(f"바퀴 {ep + 1:2d}/{EPOCHS} | 손실 {h['loss']:.3f} | 학습정확도 {h['train_acc']:5.1f}% | 검증 top-1 {m['top1']:5.1f}% top-5 {m['top5']:5.1f}% | 학습률 {h['lr']:.4f} | {h['sec']}초", flush=True)
    print(f"          시대별 top-1: {ps}", flush=True)
    if time.time() - t0 > TIME_LIMIT:
        print("time limit, stopping", flush=True)
        break

m = evaluate()
print("\n[5단계] 최종 결과", flush=True)
print(json.dumps(m, ensure_ascii=False, indent=1), flush=True)
m["history"] = history
# 검증 샘플 예측 몇 개 저장 (그림 + 정답/예측 글자)
with torch.no_grad():
    model.eval()
    pick = np.random.RandomState(0).choice(va, 48, replace=False)
    idx = torch.from_numpy(pick).to(dev)
    with torch.autocast("cuda", dtype=torch.float16, enabled=dev == "cuda"):
        lo, _ = model(to_in(idx, False).contiguous(memory_format=torch.channels_last))
    pr = lo.float().topk(3, 1).indices.cpu().numpy()
    samples = [{"true": lab["chars"][Y[k]], "stage": STAGES[S[k]], "pred": [lab["chars"][j] for j in pr[n]]} for n, k in enumerate(pick)]
    grid = np.vstack([np.hstack([X[k] for k in pick[r * 8:(r + 1) * 8]]) for r in range(6)])
    from PIL import Image
    Image.fromarray(grid).save("/kaggle/working/samples.png")
    json.dump(samples, open("/kaggle/working/samples.json", "w", encoding="utf-8"), ensure_ascii=False)
    for smp in samples[:16]:
        print(f"  [{KO.get(smp['stage'])}] 정답 {smp['true']} -> 예측 {' '.join(smp['pred'])} {'O' if smp['pred'][0] == smp['true'] else 'X'}")
os.makedirs("/kaggle/working", exist_ok=True)
json.dump(m, open("/kaggle/working/metrics.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(lab, open("/kaggle/working/labels.json", "w", encoding="utf-8"), ensure_ascii=False)
model = model.float().eval().to("cpu").to(memory_format=torch.contiguous_format)
torch.save(model.state_dict(), "/kaggle/working/model.pt")
try:
    torch.onnx.export(model, torch.zeros(1, 1, 64, 64), "/kaggle/working/model.onnx", input_names=["x"],
                      output_names=["logits", "stage"], dynamic_axes={"x": {0: "b"}}, opset_version=17, dynamo=False)
    print("onnx ok")
except Exception as e:
    print("onnx export failed:", e)
