"""Task 7: detect dense core vesicles (DCVs) in EM images with a small network.

The ground truth comes from the DCV deposit on Harvard Dataverse
(doi:10.7910/DVN/AJTJKJ): EM cutouts in which every DCV was painted by hand in
WEBKNOSSOS. By default we use the 46 FAFB cell bodies (somata), each with a
mask of the soma; only DCVs inside the soma were painted, so training and
scoring look only there. We train a small 2D U-Net on some somata and score it
on others, counting DCVs found, missed and invented.

Needs the `detect` environment (`pixi install -e detect`), which adds PyTorch
and zarr. Runs on a CPU in a few minutes; faster on a GPU.
"""

from __future__ import annotations

import threading
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
from scipy import ndimage

from .data import DATAVERSE_FILE_URL, data_dir, download

# Hand-painted cutouts (EM at volumes/em, paint at volumes/dcv_annot, both
# indexed z, y, x; 8 x 8 x 40 nm voxels for FAFB, 16 x 16 x 45 nm for BANC).
# "soma": cell bodies, 6 sections each, with a soma mask at volumes/cell_seg
# (FAFB 383 MB, BANC 1.4 GB). "cell": whole fields of view of neuropil.
GROUND_TRUTH_FILE_IDS = {
    "fafb_783": {"soma": 14482832, "cell": 14482830},
    "banc_888": {"soma": 14482829, "cell": 14482831},
}

# A painted DCV smaller than this (in pixels of one section) is treated as noise.
MIN_DCV_PIXELS = 10


def fetch_ground_truth(dataset: str = "fafb_783", kind: str = "soma", progress_bar: bool = True) -> Path:
    """Download and unzip the painted cutouts once; return their folder."""
    if dataset not in GROUND_TRUTH_FILE_IDS or kind not in ("soma", "cell"):
        raise ValueError(f"Choose a dataset from {', '.join(GROUND_TRUTH_FILE_IDS)} and kind 'soma' or 'cell'.")
    folder = data_dir() / dataset / f"dcv_ground_truth_{kind}"
    if folder.exists():
        return folder
    archive = download(
        DATAVERSE_FILE_URL.format(file_id=GROUND_TRUTH_FILE_IDS[dataset][kind]),
        data_dir() / dataset / f"{dataset}_dcv_ground_truth_{kind}.zip",
        progress_bar=progress_bar,
    )
    # Unzip to a temporary folder and rename it when complete, so an
    # interrupted unzip never leaves half a folder behind.
    partial = folder.with_name(folder.name + ".part")
    with zipfile.ZipFile(archive) as opened:
        opened.extractall(partial)
    partial.rename(folder)
    return folder


_prefetches: dict[tuple[str, str], threading.Thread] = {}


def prefetch_ground_truth(dataset: str = "fafb_783", kind: str = "soma") -> None:
    """Start downloading the painted cutouts in the background.

    The FAFB somata are 383 MB. Call this early in the session so that the
    download is finished by the time task 7 needs it; the notebook keeps
    running meanwhile.
    """
    key = (dataset, kind)
    if (data_dir() / dataset / f"dcv_ground_truth_{kind}").exists():
        return
    if key in _prefetches and _prefetches[key].is_alive():
        return
    thread = threading.Thread(
        target=_quietly, args=(fetch_ground_truth, dataset, kind, False), daemon=True
    )
    thread.start()
    _prefetches[key] = thread


def _quietly(function, *arguments):
    # A failed background download is retried, with errors shown, by load_ground_truth.
    try:
        function(*arguments)
    except Exception:
        pass


def load_ground_truth(dataset: str = "fafb_783", kind: str = "soma") -> dict[str, dict[str, np.ndarray]]:
    """Download and open the painted cutouts: {name: {"em", "dcv", "cell"}}.

    `em` is uint8 (z, y, x). `dcv` is True where a person painted a DCV.
    `cell` is True where painting was done: inside the soma for "soma"
    cutouts (each is cropped to its soma), everywhere for "cell" cutouts.
    """
    import zarr

    running = _prefetches.get((dataset, kind))
    if running is not None and running.is_alive():
        print("Waiting for the download started at the top of the notebook...")
        running.join()
    folder = fetch_ground_truth(dataset, kind)
    cutouts = {}
    for path in sorted(Path(folder).rglob("*.zarr")):
        volumes = zarr.open_group(str(path), mode="r")["volumes"]
        em = np.asarray(volumes["em"][:])
        dcv = np.asarray(volumes["dcv_annot"][:]) > 0
        if "cell_seg" in volumes:
            cell = np.asarray(volumes["cell_seg"][:]) > 0
            _, ys, xs = np.nonzero(cell)
            box = (slice(None), slice(max(ys.min() - 16, 0), ys.max() + 17),
                   slice(max(xs.min() - 16, 0), xs.max() + 17))
            em, dcv, cell = em[box], dcv[box], cell[box]
        else:
            cell = np.ones(em.shape, dtype=bool)
        cutouts[path.stem] = {"em": em, "dcv": dcv & cell, "cell": cell}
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


def sections(cutouts: dict, names: list[str]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Stack every section of the named cutouts, padded to a common size.

    Returns em, dcv and cell; padding is outside the cell, so it is ignored.
    """
    return combine(*[tuple(cutouts[n][key] for key in ("em", "dcv", "cell")) for n in names])


def combine(*stacks: tuple[np.ndarray, ...]) -> tuple[np.ndarray, ...]:
    """Join (em, dcv, cell) stacks of different sizes, padding outside the cell."""
    height = max(stack[0].shape[1] for stack in stacks)
    width = max(stack[0].shape[2] for stack in stacks)

    def pad(array):
        return np.pad(array, ((0, 0), (0, height - array.shape[1]), (0, width - array.shape[2])))

    return tuple(np.concatenate([pad(stack[k]) for stack in stacks]) for k in range(3))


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


def train(model, em: np.ndarray, dcv: np.ndarray, cell: np.ndarray | None = None,
          steps: int = 400, patch: int = 128, batch: int = 16, seed: int = 0,
          learning_rate: float = 1e-3) -> pd.Series:
    """Train on random patches of the sections; return the loss at each step.

    DCVs cover about 1% of the image, so DCV pixels are weighted up (5 times)
    in the loss; otherwise the network learns to say "no DCV" everywhere. A
    larger weight finds more DCVs but invents many more.

    Only pixels inside `cell` count, because nothing outside it was painted.
    Training an already trained model again on new examples, with a lower
    `learning_rate`, fine-tunes it.
    """
    import torch

    rng = np.random.default_rng(seed)
    torch.manual_seed(seed)
    if cell is None:
        cell = np.ones(em.shape, dtype=bool)
    dcv = dcv & cell
    if not dcv.any():
        raise ValueError("Nothing is painted: paint some DCVs first.")
    model = model.to(device()).train()
    optimiser = torch.optim.Adam(model.parameters(), lr=learning_rate)
    n, height, width = em.shape
    patch = min(patch, (min(height, width) - 1) // 4 * 4)
    share = dcv.sum() / cell.sum()
    weight = torch.tensor([(1 - share) / share], device=device()).clamp(max=5)
    loss_function = torch.nn.BCEWithLogitsLoss(pos_weight=weight, reduction="none")
    # Patch corners whose patch centre lies inside the cell.
    zc, yc, xc = np.nonzero(cell[:, patch // 2: height - patch // 2, patch // 2: width - patch // 2])
    losses = []
    for _ in range(steps):
        pick = rng.integers(0, len(zc), batch)
        z, y, x = zc[pick], yc[pick], xc[pick]
        images = np.stack([em[k, j:j + patch, i:i + patch] for k, j, i in zip(z, y, x)])
        labels = np.stack([dcv[k, j:j + patch, i:i + patch] for k, j, i in zip(z, y, x)])
        inside = np.stack([cell[k, j:j + patch, i:i + patch] for k, j, i in zip(z, y, x)])
        # Random rotations: the network should not care which way is up.
        turns = rng.integers(0, 4)
        images, labels, inside = (np.rot90(a, turns, (1, 2)) for a in (images, labels, inside))
        images_t = torch.from_numpy(images.copy()).float().div(255).unsqueeze(1).to(device())
        labels_t = torch.from_numpy(labels.copy()).float().unsqueeze(1).to(device())
        inside_t = torch.from_numpy(inside.copy()).float().unsqueeze(1).to(device())
        loss = (loss_function(model(images_t), labels_t) * inside_t).sum() / inside_t.sum().clamp(min=1)
        optimiser.zero_grad()
        loss.backward()
        optimiser.step()
        losses.append(loss.item())
    return pd.Series(losses, name="loss")


def predict(model, em: np.ndarray) -> np.ndarray:
    """Probability of "DCV" for every pixel of every section."""
    import torch

    model = model.to(device()).eval()
    n, height, width = em.shape
    padded = np.pad(em, ((0, 0), (0, -height % 4), (0, -width % 4)), mode="reflect")
    out = np.zeros(em.shape, dtype=np.float32)
    with torch.no_grad():
        for k in range(n):
            image = torch.from_numpy(padded[k:k + 1].copy()).float().div(255)
            logits = model(image.unsqueeze(0).to(device()))
            out[k] = torch.sigmoid(logits)[0, 0, :height, :width].cpu().numpy()
    return out


def evaluate(model, cutouts: dict, names: list[str], threshold: float = 0.5) -> pd.Series:
    """Predict on the named cutouts and score inside each cell, summed over all."""
    total = None
    for name in names:
        cut = cutouts[name]
        predicted = (predict(model, cut["em"]) > threshold) & cut["cell"]
        result = score(predicted, cut["dcv"])[["found", "missed", "invented"]].astype(int)
        total = result if total is None else total + result
    found, missed, invented = total["found"], total["missed"], total["invented"]
    return _summary(found, missed, invented)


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
    return _summary(found, missed, invented)


def _summary(found: int, missed: int, invented: int) -> pd.Series:
    precision = found / max(found + invented, 1)
    recall = found / max(found + missed, 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-9)
    return pd.Series({"found": int(found), "missed": int(missed), "invented": int(invented),
                      "precision": round(precision, 3), "recall": round(recall, 3), "F1": round(f1, 3)},
                     dtype=object)
