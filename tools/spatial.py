"""Train a residual leaf correction on the output of spatial.wac gen and export WTCK weights."""
import argparse
import struct
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F


class Residual(nn.Module):
    def __init__(self):
        super().__init__()
        self.a = nn.Conv2d(16, 16, 3, padding=1)
        self.b = nn.Conv2d(16, 16, 3, padding=1)

    def forward(self, x):
        return F.relu(x + self.b(F.relu(self.a(x))))


class Spatial(nn.Module):
    def __init__(self):
        super().__init__()
        self.body = nn.Sequential(nn.Conv2d(3, 16, 3, padding=1), nn.ReLU(),
                                  *(Residual() for _ in range(4)))
        self.hidden = nn.Linear(15 * 10 * 16, 32)
        self.out = nn.Linear(32, 1)
        nn.init.zeros_(self.out.weight)
        nn.init.zeros_(self.out.bias)

    def forward(self, boards):
        x = self.body(boards.permute(0, 3, 1, 2))
        x = x.permute(0, 2, 3, 1).flatten(1)
        return self.out(F.relu(self.hidden(x))).view(-1, 3, 7)


def export(net, path):
    # WAC tensor checkpoints store convolution kernels as HWIO and matrices as IO.
    with path.open("wb") as f:
        params = list(net.named_parameters())
        f.write(struct.pack("<4sII", b"WTCK", 1, len(params)))
        for name, param in params:
            x = param.detach().numpy()
            if x.ndim == 4:
                x = x.transpose(2, 3, 1, 0)
            elif x.ndim == 2:
                x = x.T
            f.write(struct.pack("<I", len(name)) + name.encode())
            f.write(struct.pack("<I", x.ndim))
            f.write(struct.pack("<" + "I" * x.ndim, *x.shape))
            f.write(x.astype("<f4", copy=False).tobytes())


def load(folder, start, end):
    parts = [np.fromfile(folder / str(i), "<i4").reshape(-1, 3, 7, 23)
             for i in range(start, end + 1)]
    a = np.concatenate(parts)
    current, teacher = torch.from_numpy(a[..., :2].copy().view("<f4")).unbind(-1)
    lines = torch.from_numpy(a[..., 2].copy())
    rows = torch.from_numpy(a[..., -15:].copy())
    board = ((rows[..., None] >> torch.arange(9, -1, -1, dtype=torch.int32)) & 1).float()
    inputs = torch.stack([board, (lines / 130)[..., None, None].expand_as(board),
                          (lines.clamp(max=10) / 10)[..., None, None].expand_as(board)], -1)
    return inputs, lines > 0, current, teacher


def centered(x):
    return x - x.mean(1, keepdim=True)


def predict(net, x, mask):
    return net(x.reshape(-1, 15, 10, 3)) * mask


@torch.no_grad()
def screen(net, data):
    x, mask, current, teacher = data
    delta = torch.cat([predict(net, x[i:i+32], mask[i:i+32]) for i in range(0, len(x), 32)])
    q = (current.double() + 100 * delta.double()).mean(2)
    y = teacher.double().mean(2)
    loss = y.amax(1) - y.gather(1, q.argmax(1, keepdim=True)).squeeze(1)
    err = centered(q - y)
    print(f"n={len(q)} rms={(q-y).square().mean().sqrt():.4f} centered={err.square().mean().sqrt():.4f}"
          f" mae={err.abs().mean():.4f} misses={(loss>0).sum()} regret={loss.mean():.4f}", flush=True)
    return err.abs().mean().item()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--init", type=Path)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--screen", nargs=2, type=int, metavar=("FIRST", "LAST"),
                        help="compare --init against v10 on this game range without fitting")
    args = parser.parse_args()
    if args.screen and (not args.init or args.screen[1] < args.screen[0]):
        parser.error("--screen requires --init and an inclusive seed range")
    torch.manual_seed(42)
    torch.set_num_threads(args.threads)
    net = Spatial().to(memory_format=torch.channels_last)
    if args.init:
        net.load_state_dict(torch.load(args.init, weights_only=True))
    if args.screen:
        data = load(args.folder, *args.screen)
        print("baseline", end=" ")
        screen(Spatial(), data)
        print("fitted", end=" ")
        screen(net, data)
        return
    opt = torch.optim.AdamW(net.parameters(), lr=args.lr)
    x, mask, base, teacher = load(args.folder, 14001, 14016)
    target = (teacher - base) / 100
    dev = load(args.folder, 14017, 14024)
    print("validation baseline", end=" ")
    best = screen(net, dev)
    checkpoint = None
    for epoch in range(1, args.epochs + 1):
        start = time.monotonic()
        for idx in torch.randperm(len(x)).split(32):
            opt.zero_grad()
            e = predict(net, x[idx], mask[idx]) - target[idx]
            # Average across next pieces, then remove the common error across the three placements.
            gap = centered(e.mean(2))
            loss = F.smooth_l1_loss(gap, torch.zeros_like(gap), beta=0.3)
            loss += 0.1 * F.smooth_l1_loss(e, torch.zeros_like(e), beta=0.5)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
        print(f"epoch {epoch} in {time.monotonic()-start:.1f}s", end=" ")
        score = screen(net, dev)
        if score < best:
            best = score
            export(net, args.folder / "spatial.weights")
            checkpoint = args.folder / "best.pt"
            torch.save(net.state_dict(), checkpoint)
            print("saved", flush=True)
    test = load(args.folder, 14025, 14032)
    print("test baseline", end=" ")
    screen(Spatial(), test)
    if checkpoint is not None:
        net.load_state_dict(torch.load(checkpoint, weights_only=True))
        print("test fitted", end=" ")
        screen(net, test)
    else:
        print("No improvement on validation. No checkpoint written.")


if __name__ == "__main__":
    main()
