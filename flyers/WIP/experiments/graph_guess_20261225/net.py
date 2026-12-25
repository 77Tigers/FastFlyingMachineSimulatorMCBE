"""The guess: a small network that passes messages along the arrows and says what every segment will weigh after a build of 5,000 steps. An ensemble: how much its members differ is how unsure it is."""
import numpy as np, torch, time
import torch.nn as nn
from feats import EDGE, NODE, NKEY, STAT, EXTRA
torch.set_num_threads(2); dev = 'cuda' if torch.cuda.is_available() else 'cpu'
class Lin(nn.Module):
    """A linear layer for all members at once: every tensor is members x rows x width."""
    def __init__(self, k, a, b):
        super().__init__(); self.w = nn.Parameter(torch.empty(k, a, b).uniform_(-1, 1) * a ** -.5 / 3 ** .5); self.b = nn.Parameter(torch.zeros(k, 1, b))
    def forward(self, x): return torch.baddbmm(self.b, x, self.w)
def mlp(k, a, h, b, drop=0.): return nn.Sequential(Lin(k, a, h), nn.SiLU(), nn.Dropout(drop), Lin(k, h, b))
class Net(nn.Module):
    def __init__(self, k, h=64, rounds=4, drop=.1):
        super().__init__(); self.k = k; self.kind = nn.Parameter(torch.randn(k, 2 * NKEY, 12) * .1); self.node = mlp(k, NODE, h, h); self.edge = mlp(k, EDGE + 12, h, h)
        self.both = nn.ModuleList(mlp(k, 3 * h, h, 2 * h, drop) for _ in range(rounds)); self.up = nn.ModuleList(mlp(k, 4 * h, h, h, drop) for _ in range(rounds)); self.norm = nn.ModuleList(nn.LayerNorm(h) for _ in range(rounds)); self.out = mlp(k, 2 * h, h, 1, drop)
    def forward(self, X, src, dst, kinds, E, g, ng):
        k = self.k; h = self.node(X.expand(k, *X.shape)); e = self.edge(torch.cat([E.expand(k, *E.shape), self.kind[:, kinds]], 2)); size = torch.bincount(g, minlength=ng)[None, :, None]; w = h.shape[2]
        pool = lambda h: (h.new_zeros(k, ng, w).index_add_(1, g, h) / size)[:, g]
        for b, u, nm in zip(self.both, self.up, self.norm):
            z = b(torch.cat([h[:, src], h[:, dst], e], 2)); i = torch.zeros_like(h).index_add_(1, dst, z[..., :w]); o = torch.zeros_like(h).index_add_(1, src, z[..., w:]); h = nm(h + u(torch.cat([h, i, o, pool(h)], 2)))
        return self.out(torch.cat([h, pool(h)], 2))[..., 0]
class Pack:
    """All graphs of a list on the card, padded, so that a batch is only picked out."""
    def __init__(self, fs):
        self.n = np.array([len(f[0]) for f in fs]); self.m = m = np.array([len(f[1]) for f in fs]); G, N, M = len(fs), self.n.max(), m.max(); t = lambda x: torch.as_tensor(x, device=dev); on, em = np.arange(N)[None] < self.n[:, None], np.arange(M)[None] < m[:, None]
        B = np.zeros((G, N, 3), np.float32); B[on] = np.eye(3, dtype=np.float32)[np.concatenate([f[0] for f in fs])]; E = np.zeros((G, M, STAT + 4), np.float32); E[em] = np.concatenate([f[4] for f in fs]); S = np.zeros((G, M, 3), np.int64)
        for j in (0, 1, 2): S[..., j][em] = np.concatenate([f[1 + j] for f in fs])
        L = np.zeros((G, N, EXTRA), np.float32)
        for i, f in enumerate(fs):
            if f[6] is not None: L[i, :len(f[6])] = f[6]
        self.on, self.em, self.S = t(on), t(em), t(S); B, E = t(B), t(E); src, dst = self.S[..., 0], self.S[..., 1]
        # tension: places along x so that the steps fit as well as possible, what is left is reach
        O = nn.functional.one_hot(dst, N).float() - nn.functional.one_hot(src, N).float(); O = O * self.em[..., None]; w = E[..., STAT]; off = E[..., 14]
        p = torch.linalg.solve(O.transpose(1, 2) @ (O * w[..., None]) + 1e-3 * torch.eye(N, device=dev), O.transpose(1, 2) @ (w * off)[..., None])[..., 0]; r = ((O @ p[..., None])[..., 0] - off) * self.em; self.E = torch.cat([E, r[..., None], r.abs()[..., None]], 2)
        # per segment: pistons that ride with it per move, contacts, jobs, partners, reach by tension
        add = lambda at, x: B.new_zeros(G, N, x.shape[2]).scatter_add_(1, at[..., None].expand_as(x), x * self.em[..., None]); one = torch.ones_like(w)[..., None]; w = w[..., None]; pull = E[..., STAT + 1:STAT + 2]
        ride = add(src, E[..., 4:8]) + add(dst, E[..., 8:12]); most = lambda at, x: B.new_zeros(G, N).scatter_reduce_(1, at, x * self.em, 'amax'); hi = torch.maximum(most(dst, r / 2), most(src, -r / 2)); lo = torch.maximum(most(dst, -r / 2), most(src, r / 2)); reach = (hi + lo)[..., None]; size = t(self.n).float()[:, None, None]
        whole = torch.cat([size / 8, reach.sum(1, keepdim=True) / size, reach.amax(1, keepdim=True), t(np.array([np.log2(f[5] / 5000) for f in fs], np.float32))[:, None, None]], 2).expand(G, N, 4)
        self.X = torch.cat([B, ride, ride.amax(2, keepdim=True), add(src, w), add(src, one), add(dst, one), add(dst, w * pull), add(src, w * pull), reach, whole, t(L)], 2)
    def pick(self, i):
        i = torch.as_tensor(i, device=dev); on, em = self.on[i], self.em[i]; size = on.sum(1); at = torch.cumsum(size, 0) - size; S = self.S[i]; g = torch.arange(len(i), device=dev)
        return self.X[i][on], (S[..., 0] + at[:, None])[em], (S[..., 1] + at[:, None])[em], S[..., 2][em], self.E[i][em], g[:, None].expand(on.shape)[on], len(i)
    def spread(self, ls):
        y = np.zeros(self.on.shape, np.float32)
        for i, l in enumerate(ls): y[i, :len(l)] = l
        return torch.as_tensor(y, device=dev)
class Guess:
    def __init__(self, members=4, epochs=30, h=64, rounds=4, drop=.1, wd=1e-2, lr=3e-3, light=0., bs=256): self.__dict__.update(locals())
    def scale(self, b): return (b[0] - self.mx) / self.sx, b[1], b[2], b[3], (b[4] - self.me) / self.se, b[5], b[6]
    def fit(self, rows, seed=0):
        """light: how much more a light graph counts."""
        P = Pack([r['f'] for r in rows]); b = P.pick(np.arange(len(rows))); Y = P.spread([r['loads'] for r in rows]); self.mx, self.sx, self.me, self.se = b[0].mean(0), b[0].std(0) + .1, b[4].mean(0), b[4].std(0) + 1e-2
        y = np.concatenate([r['loads'] for r in rows]); self.my, self.sy = float(y.mean()), float(y.std())
        mean = np.array([np.mean(r['loads']) for r in rows]); weight = (1 + self.light * np.exp(-(mean - 16) / 1.5)) * np.sqrt([len(r.get('runs', [1])) for r in rows]) * np.array([r.get('weight', 1) for r in rows]); weight = np.minimum(weight, 10) / weight.mean(); W = torch.as_tensor(weight, dtype=torch.float32, device=dev)
        torch.manual_seed(seed); rng = np.random.default_rng(seed); net = self.net = Net(self.members, self.h, self.rounds, self.drop).to(dev); steps = self.epochs * (len(rows) // self.bs + 1); opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=self.wd, fused=dev == 'cuda'); sch = torch.optim.lr_scheduler.OneCycleLR(opt, self.lr, total_steps=steps)
        order = []; bag = torch.as_tensor(rng.poisson(1, (self.members, len(rows))) * .5 + .5, dtype=torch.float32, device=dev); net.train()
        for _ in range(steps):
            if len(order) < self.bs: order = list(rng.permutation(len(rows))) + order
            pick = [order.pop() for _ in range(min(self.bs, len(order)))]; b = self.scale(P.pick(pick)); at = torch.as_tensor(pick, device=dev); wg = W[at] * bag[:, at]; w = wg[:, b[5]]; t = (Y[at][P.on[at]] - self.my) / self.sy; p = net(*b); d = p - t
            g = d.new_zeros(self.members, b[6]).index_add_(1, b[5], d) / torch.bincount(b[5], minlength=b[6])
            loss = self.members * ((w * nn.functional.smooth_l1_loss(p, t.expand_as(p), reduction='none', beta=.5)).mean() + 2 * (wg * g ** 2).mean()); opt.zero_grad(); loss.backward(); opt.step(); sch.step()
        net.eval(); return self
    @torch.no_grad()
    def loads(self, fs, bs=2048):
        """Per graph an array members x segments."""
        out = []
        P = Pack(fs)
        for i in range(0, len(fs), bs):
            b = self.scale(P.pick(np.arange(i, min(i + bs, len(fs))))); p = self.net(*b).cpu().numpy() * self.sy + self.my; at = np.cumsum([len(f[0]) for f in fs[i:i + bs]])[:-1]; out += np.split(p, at, 1)
        return out
