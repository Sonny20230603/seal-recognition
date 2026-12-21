"""작은 CNN 학습: 64×64 소전 이미지 → 11,604개 한자 분류 (코사인 분류기).
증강(인장·탁본 흉내): 이동·회전·기울임·확대, 획 굵게/가늘게, 번짐, 노이즈, 일부 지워짐.
시험용 《小學堂》 이미지는 학습에 쓰지 않고 정답률 측정에만 쓴다.
사용법: python train.py train_data.npz model.pt [에폭 수]
"""
import sys, time, math, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
torch.set_num_threads(4); torch.manual_seed(0); np.random.seed(0)
data, out = sys.argv[1], sys.argv[2]
EPOCHS = int(sys.argv[3]) if len(sys.argv) > 3 else 30
d = np.load(data)
X = torch.from_numpy(d["X"]).float().div(255).unsqueeze(1)     # 글자=1
Y = torch.from_numpy(d["Y"]).long()
TX = torch.from_numpy(d["TX"]).float().div(255).unsqueeze(1); TY = torch.from_numpy(d["TY"]).long()
NC = len(d["codes"])

def augment(x):
    B = x.shape[0]
    a = (torch.rand(B) - .5) * math.radians(16)
    sh = (torch.rand(B) - .5) * .3
    sx = 1 + (torch.rand(B) - .5) * .3; sy = 1 + (torch.rand(B) - .5) * .3
    tx = (torch.rand(B) - .5) * .16; ty = (torch.rand(B) - .5) * .16
    th = torch.zeros(B, 2, 3)
    th[:, 0, 0] = torch.cos(a) / sx; th[:, 0, 1] = (-torch.sin(a) + sh) / sx; th[:, 0, 2] = tx
    th[:, 1, 0] = torch.sin(a) / sy; th[:, 1, 1] = torch.cos(a) / sy; th[:, 1, 2] = ty
    x = F.grid_sample(x, F.affine_grid(th, x.shape, align_corners=False), align_corners=False)
    # 국소 탄성 왜곡
    flow = F.interpolate(torch.randn(B, 2, 4, 4) * .04, size=x.shape[-2:], mode="bicubic", align_corners=False).permute(0, 2, 3, 1)
    base = F.affine_grid(torch.eye(2, 3).expand(B, 2, 3), x.shape, align_corners=False)
    x = F.grid_sample(x, base + flow, align_corners=False)
    # 획 굵기
    r = torch.rand(B)
    dil = F.max_pool2d(x, 3, 1, 1); ero = -F.max_pool2d(-x, 3, 1, 1)
    x = torch.where((r < .3).view(B, 1, 1, 1), dil, torch.where((r > .8).view(B, 1, 1, 1), ero, x))
    # 부분 지워짐(마모)
    m = (F.interpolate(torch.rand(B, 1, 8, 8), size=x.shape[-2:], mode="bilinear", align_corners=False) > .12).float()
    x = x * torch.where((torch.rand(B) < .3).view(B, 1, 1, 1), m, torch.ones_like(m))
    # 번짐 + 노이즈 + 재이진화 일부
    k = torch.tensor([1., 2., 1.]); k = (k[:, None] * k[None]) / 16
    x = torch.where((torch.rand(B) < .5).view(B, 1, 1, 1), F.conv2d(x, k.view(1, 1, 3, 3), padding=1), x)
    x = x + torch.randn_like(x) * .1 * torch.rand(B, 1, 1, 1)
    return x.clamp(0, 1)

def block(i, o):
    return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True),
                         nn.Conv2d(o, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True))

class Net(nn.Module):
    def __init__(s, nc, emb=256):
        super().__init__()
        s.f = nn.Sequential(block(1, 24), nn.MaxPool2d(2), block(24, 48), nn.MaxPool2d(2),
                            block(48, 96), nn.MaxPool2d(2), block(96, 192), nn.AdaptiveAvgPool2d(2), nn.Flatten(),
                            nn.Dropout(.2), nn.Linear(768, emb), nn.BatchNorm1d(emb))
        s.W = nn.Parameter(torch.randn(nc, emb) * .01)
    def embed(s, x): return F.normalize(s.f(x), dim=1)
    def forward(s, x): return s.embed(x) @ F.normalize(s.W, dim=1).t()

net = Net(NC)
opt = torch.optim.AdamW(net.parameters(), 2e-3, weight_decay=5e-4)
BS = 256; steps = EPOCHS * math.ceil(len(X) / BS)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=steps, pct_start=.1)
SCALE, MARGIN = 30., .2

def evaluate():
    net.eval(); hits = np.zeros(3)
    with torch.no_grad():
        for i in range(0, len(TX), 512):
            top = net(TX[i:i + 512]).topk(10, 1).indices
            t = TY[i:i + 512, None]
            hits += [(top[:, :k] == t).any(1).sum().item() for k in (1, 5, 10)]
    net.train(); return hits / len(TX)

import os
start = 0
ck = out + ".ckpt"
if os.path.exists(ck):   # 중간에 끊겨도 이어서 학습
    c = torch.load(ck, weights_only=False)
    net.load_state_dict(c["net"]); opt.load_state_dict(c["opt"]); sched.load_state_dict(c["sched"]); start = c["ep"]
    torch.set_rng_state(c["rng"]); print(f"이어서 학습: {start}에폭부터", flush=True)
MAX_SEC = float(os.environ.get("MAX_SEC", "1e9"))   # 이 시간 넘으면 에폭 끝에서 멈춤(다음 실행 때 이어감)
t0 = time.time()
for ep in range(start, EPOCHS):
    perm = torch.randperm(len(X)); tot = 0
    for i in range(0, len(X), BS):
        idx = perm[i:i + BS]
        logits = net(augment(X[idx]))
        logits = logits - MARGIN * F.one_hot(Y[idx], NC)   # CosFace 마진
        loss = F.cross_entropy(logits * SCALE, Y[idx])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tot += loss.item() * len(idx)
    msg = f"ep {ep + 1}/{EPOCHS} loss {tot / len(X):.3f} {time.time() - t0:.0f}s"
    if (ep + 1) % 5 == 0 or ep == EPOCHS - 1:
        h = evaluate(); msg += f"  小學堂 Top-1 {h[0]:.1%} Top-5 {h[1]:.1%} Top-10 {h[2]:.1%}"
    print(msg, flush=True)
    torch.save(net.state_dict(), out)
    torch.save(dict(net=net.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(), ep=ep + 1, rng=torch.get_rng_state()), ck)
    if time.time() - t0 > MAX_SEC:
        break
