"""Task 7: detect dense core vesicles (DCVs) in EM images with a small network.

The ground truth comes from the DCV deposit on Harvard Dataverse
(doi:10.7910/DVN/AJTJKJ): EM cutouts of whole cells in which every DCV was
painted by hand in WEBKNOSSOS. We train a small 2D U-Net on some cutouts and
score it on one it has not seen, counting DCVs found, missed and invented.

Needs the `detect` environment (`pixi install -e detect`), which adds PyTorch
and zarr. Runs on a CPU in a few minutes; faster on a GPU.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
from scipy import ndimage

from .data import DATAVERSE_FILE_URL, data_dir, download

# Hand-painted whole-cell cutouts (EM at volumes/em, paint at volumes/dcv_annot,
# both indexed z, y, x; 8 x 8 x 40 nm voxels for FAFB, 16 x 16 x 45 nm for BANC).
GROUND_TRUTH_FILE_IDS = {"fafb_783": 14482830, "banc_888": 14482831}

# A painted DCV smaller than this (in pixels of one section) is treated as noise.
MIN_DCV_PIXELS = 10


def load_ground_truth(dataset: str = "fafb_783") -> dict[str, dict[str, np.ndarray]]:
    """Download and open the painted cutouts: {name: {"em": ..., "dcv": ...}}.

    `em` is uint8 (z, y, x); `dcv` is a boolean array of the same shape, True
    where a person painted a DCV.
    """
    import zarr

    if dataset not in GROUND_TRUTH_FILE_IDS:
        raise ValueError(f"Choose one of: {', '.join(GROUND_TRUTH_FILE_IDS)}.")
    folder = data_dir() / dataset / "dcv_ground_truth"
    archive = download(
        DATAVERSE_FILE_URL.format(file_id=GROUND_TRUTH_FILE_IDS[dataset]),
        data_dir() / dataset / f"{dataset}_dcv_ground_truth_cell.zip",
    )
    if not folder.exists():
        with zipfile.ZipFile(archive) as opened:
            opened.extractall(folder)
    cutouts = {}
    for path in sorted(Path(folder).rglob("*.zarr")):
        group = zarr.open_group(str(path), mode="r")
        cutouts[path.stem] = {
            "em": group["volumes/em"][:],
            "dcv": group["volumes/dcv_annot"][:] > 0,
        }
    return cutouts


def show(em: np.ndarray, *masks: np.ndarray, names=("painted",), title: str = ""):
    """One EM section, with each mask drawn as a coloured outline over it."""
    image = np.stack([em] * 3, axis=-1).astype(float)
    colours = [(255, 200, 0), (0, 200, 255), (255, 60, 60)]
    for mask, colour in zip(masks, colours):
        edge = mask & ~ndimage.binary_erosion(mask)
        image[edge] = colour
    key = ", ".join(f"{name} ({c})" for name, c in zip(names, ["yellow", "blue", "red"]))
    figure = px.imshow(image.astype(np.uint8), title=f"{title}<br><sup>{key}</sup>")
    figure.update_layout(
        width=650, height=700, margin=dict(l=0, r=0, t=70, b=0),
        xaxis_visible=False, yaxis_visible=False,
    )
    return figure


def sections(cutouts: dict, names: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """Stack every section of the named cutouts, cropped to a common size."""
    size = min(min(cutouts[n]["em"].shape[1:]) for n in names)
    em = np.concatenate([cutouts[n]["em"][:, :size, :size] for n in names])
    dcv = np.concatenate([cutouts[n]["dcv"][:, :size, :size] for n in names])
    return em, dcv


def unet(width: int = 16):
    """A small 2D U-Net: two downsampling steps, about 120,000 weights."""
    import torch
    from torch import nn

    def block(c_in, c_out):
        return nn.Sequential(
            nn.Conv2d(c_in, c_out, 3, padding=1), nn.BatchNorm2d(c_out), nn.ReLU(inplace=True),
            nn.Conv2d(c_out, c_out, 3, padding=1), nn.BatchNorm2d(c_out), nn.ReLU(inplace=True),
        )

    class UNet(nn.Module):
        def __init__(self):
            super().__init__()
            w = width
            self.down1, self.down2, self.bottom = block(1, w), block(w, 2 * w), block(2 * w, 4 * w)
            self.up2 = nn.ConvTranspose2d(4 * w, 2 * w, 2, stride=2)
            self.merge2 = block(4 * w, 2 * w)
            self.up1 = nn.ConvTranspose2d(2 * w, w, 2, stride=2)
            self.merge1 = block(2 * w, w)
            self.out = nn.Conv2d(w, 1, 1)
            self.pool = nn.MaxPool2d(2)

        def forward(self, x):
            d1 = self.down1(x)
            d2 = self.down2(self.pool(d1))
            b = self.bottom(self.pool(d2))
            u2 = self.merge2(torch.cat([self.up2(b), d2], dim=1))
            u1 = self.merge1(torch.cat([self.up1(u2), d1], dim=1))
            return self.out(u1)  # logits: >0 means "DCV"

    return UNet()


def device():
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


def train(model, em: np.ndarray, dcv: np.ndarray, steps: int = 400, patch: int = 128,
          batch: int = 16, seed: int = 0, learning_rate: float = 1e-3) -> pd.Series:
    """Train on random patches of the sections; return the loss at each step.

    DCVs cover about 1% of the image, so DCV pixels are weighted up (5 times)
    in the loss; otherwise the network learns to say "no DCV" everywhere. A
    larger weight finds more DCVs but invents many more.

    Training an already trained model again on new examples, with a lower
    `learning_rate`, fine-tunes it.
    """
    import torch

    rng = np.random.default_rng(seed)
    torch.manual_seed(seed)
    model = model.to(device()).train()
    optimiser = torch.optim.Adam(model.parameters(), lr=learning_rate)
    if not dcv.any():
        raise ValueError("Nothing is painted: paint some DCVs first.")
    patch = min(patch, (min(em.shape[1:]) - 1) // 4 * 4)
    weight = torch.tensor([(1 - dcv.mean()) / dcv.mean()], device=device()).clamp(max=5)
    loss_function = torch.nn.BCEWithLogitsLoss(pos_weight=weight)
    losses = []
    n, height, width = em.shape
    for _ in range(steps):
        z = rng.integers(0, n, batch)
        y = rng.integers(0, height - patch, batch)
        x = rng.integers(0, width - patch, batch)
        images = np.stack([em[k, j:j + patch, i:i + patch] for k, j, i in zip(z, y, x)])
        labels = np.stack([dcv[k, j:j + patch, i:i + patch] for k, j, i in zip(z, y, x)])
        # Random flips and rotations: the network should not care which way is up.
        turns = rng.integers(0, 4)
        images, labels = np.rot90(images, turns, (1, 2)), np.rot90(labels, turns, (1, 2))
        images_t = torch.from_numpy(images.copy()).float().div(255).unsqueeze(1).to(device())
        labels_t = torch.from_numpy(labels.copy()).float().unsqueeze(1).to(device())
        loss = loss_function(model(images_t), labels_t)
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()
        losses.append(loss.item())
    return pd.Series(losses, name="loss")


def predict(model, em: np.ndarray) -> np.ndarray:
    """Probability of "DCV" for every pixel of every section."""
    import torch

    model = model.to(device()).eval()
    size = (min(em.shape[1:]) // 4) * 4  # the U-Net halves the image twice
    out = np.zeros(em.shape, dtype=np.float32)
    with torch.no_grad():
        for k in range(em.shape[0]):
            image = torch.from_numpy(em[k:k + 1, :size, :size].copy()).float().div(255)
            logits = model(image.unsqueeze(0).to(device()))
            out[k, :size, :size] = torch.sigmoid(logits)[0, 0].cpu().numpy()
    return out


def objects(mask: np.ndarray) -> list[np.ndarray]:
    """Centres of the separate blobs in each section, ignoring tiny ones."""
    centres = []
    for k in range(mask.shape[0]):
        labels, n = ndimage.label(mask[k])
        if n == 0:
            centres.append(np.zeros((0, 2)))
            continue
        sizes = ndimage.sum(mask[k], labels, range(1, n + 1))
        keep = [i + 1 for i, s in enumerate(sizes) if s >= MIN_DCV_PIXELS]
        centres.append(np.array(ndimage.center_of_mass(mask[k], labels, keep)).reshape(-1, 2))
    return centres


def score(predicted: np.ndarray, painted: np.ndarray, distance: float = 4.0) -> pd.Series:
    """Object-level precision, recall and F1.

    A predicted DCV counts as found when its centre lies within `distance`
    pixels of a painted one; each painted DCV can be found once.
    """
    from scipy.optimize import linear_sum_assignment
    from scipy.spatial.distance import cdist

    found = missed = invented = 0
    for p, t in zip(objects(predicted), objects(painted)):
        if len(p) and len(t):
            cost = cdist(p, t)
            rows, cols = linear_sum_assignment(cost)
            matched = int((cost[rows, cols] <= distance).sum())
        else:
            matched = 0
        found += matched
        missed += len(t) - matched
        invented += len(p) - matched
    precision = found / max(found + invented, 1)
    recall = found / max(found + missed, 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-9)
    return pd.Series({"found": found, "missed": missed, "invented": invented,
                      "precision": round(precision, 3), "recall": round(recall, 3), "F1": round(f1, 3)},
                     dtype=object)
