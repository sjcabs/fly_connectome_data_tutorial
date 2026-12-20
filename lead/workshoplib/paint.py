"""Task 7: paint your own ground truth in the notebook.

`Painter` shows a stack of EM sections and lets you paint over them with the
mouse. The painting happens in the browser, so it stays quick on a remote
machine; the mask is sent back to Python when you lift the mouse. Read it with
`painter.labels`.

Works in JupyterLab, Jupyter Notebook, VS Code and Colab (it is an anywidget).
"""

from __future__ import annotations

import anywidget
import numpy as np
import traitlets

_ESM = r"""
function render({ model, el }) {
  const [depth, height, width] = model.get("shape");
  const scale = model.get("scale");
  const em = new Uint8Array(model.get("em").buffer);
  const region = model.get("region");
  const outline = region && region.byteLength ? new Uint8Array(region.buffer) : null;
  const mask = new Uint8Array(depth * height * width);
  const start = model.get("mask");
  if (start && start.byteLength === mask.length) mask.set(new Uint8Array(start.buffer));
  let z = 0, painting = false, erasing = false;

  const bar = document.createElement("div");
  bar.className = "painter-bar";
  const button = (label, onclick) => {
    const b = document.createElement("button");
    b.textContent = label; b.onclick = onclick; bar.appendChild(b); return b;
  };
  const back = button("◀", () => show(z - 1));
  const label = document.createElement("span"); bar.appendChild(label);
  const next = button("▶", () => show(z + 1));
  const mode = button("paint", () => { erasing = !erasing; mode.textContent = erasing ? "erase" : "paint"; });
  const size = document.createElement("input");
  size.type = "range"; size.min = 1; size.max = 12; size.value = model.get("brush");
  size.title = "brush radius (pixels)";
  bar.appendChild(document.createTextNode(" brush ")); bar.appendChild(size);
  button("clear section", () => { mask.fill(0, z * height * width, (z + 1) * height * width); draw(); send(); });
  const count = document.createElement("span"); bar.appendChild(count);

  const canvas = document.createElement("canvas");
  canvas.width = width; canvas.height = height;
  canvas.style.width = `${width * scale}px`; canvas.style.height = `${height * scale}px`;
  canvas.style.imageRendering = "pixelated"; canvas.style.cursor = "crosshair";
  canvas.style.touchAction = "none";
  const context = canvas.getContext("2d");
  const pixels = context.createImageData(width, height);
  el.appendChild(bar); el.appendChild(canvas);

  function draw() {
    const offset = z * height * width;
    for (let i = 0; i < height * width; i++) {
      const v = em[offset + i], p = 4 * i;
      if (mask[offset + i]) {          // painted: blend with yellow
        pixels.data[p] = 0.5 * v + 127; pixels.data[p + 1] = 0.5 * v + 100; pixels.data[p + 2] = 0.5 * v;
      } else if (outline && outline[offset + i]) {   // edge of the region to paint: cyan
        pixels.data[p] = 0; pixels.data[p + 1] = 200; pixels.data[p + 2] = 255;
      } else {
        pixels.data[p] = v; pixels.data[p + 1] = v; pixels.data[p + 2] = v;
      }
      pixels.data[p + 3] = 255;
    }
    context.putImageData(pixels, 0, 0);
    label.textContent = ` section ${z + 1} of ${depth} `;
    back.disabled = z === 0; next.disabled = z === depth - 1;
    let painted = 0;
    for (let i = offset; i < offset + height * width; i++) painted += mask[i];
    count.textContent = `  ${painted} pixels painted here`;
  }
  function show(k) { z = Math.max(0, Math.min(depth - 1, k)); draw(); }
  function dab(event) {
    const box = canvas.getBoundingClientRect();
    const cx = (event.clientX - box.left) * width / box.width;
    const cy = (event.clientY - box.top) * height / box.height;
    const r = Number(size.value), offset = z * height * width;
    for (let y = Math.floor(cy - r); y <= Math.ceil(cy + r); y++) {
      for (let x = Math.floor(cx - r); x <= Math.ceil(cx + r); x++) {
        if (x < 0 || y < 0 || x >= width || y >= height) continue;
        if ((x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r) mask[offset + y * width + x] = erasing ? 0 : 1;
      }
    }
    draw();
  }
  function send() {
    model.set("mask", new DataView(mask.slice().buffer));
    model.set("brush", Number(size.value));
    model.save_changes();
  }
  canvas.addEventListener("pointerdown", (e) => { painting = true; canvas.setPointerCapture(e.pointerId); dab(e); });
  canvas.addEventListener("pointermove", (e) => { if (painting) dab(e); });
  const stop = () => { if (painting) { painting = false; send(); } };
  canvas.addEventListener("pointerup", stop);
  canvas.addEventListener("pointerleave", stop);
  draw();
}
export default { render };
"""

_CSS = """
.painter-bar { display: flex; align-items: center; gap: 6px; margin-bottom: 4px; font: 13px sans-serif; }
.painter-bar button { padding: 2px 8px; }
"""


class Painter(anywidget.AnyWidget):
    """Paint over EM sections with the mouse.

    Parameters
    ----------
    em : array (z, y, x) or (y, x) of uint8
        The sections to paint.
    labels : array of the same shape, optional
        A mask to start from, for example someone else's painting.
    region : array of the same shape, optional
        Where to paint (for example the soma). Its edge is drawn in cyan.
    scale : float, optional
        Screen pixels per image pixel. By default the image is about 900
        pixels wide on screen.
    """

    _esm = _ESM
    _css = _CSS
    em = traitlets.Bytes().tag(sync=True)
    # The browser sends the mask back as a memoryview; keep it as bytes.
    mask = traitlets.Bytes().tag(sync=True, from_json=lambda value, widget: bytes(value))
    region = traitlets.Bytes(b"").tag(sync=True)
    shape = traitlets.List(traitlets.Int()).tag(sync=True)
    scale = traitlets.Float(2.0).tag(sync=True)
    brush = traitlets.Int(4).tag(sync=True)

    def __init__(self, em: np.ndarray, labels: np.ndarray | None = None,
                 region: np.ndarray | None = None, scale: float | None = None, brush: int = 4):
        em = np.asarray(em)
        if em.ndim == 2:
            em = em[None]
        em = np.ascontiguousarray(em, dtype=np.uint8)
        start = np.zeros(em.shape, np.uint8) if labels is None else np.asarray(labels, np.uint8).reshape(em.shape)
        edge = b""
        if region is not None:
            from scipy import ndimage

            inside = np.asarray(region, bool).reshape(em.shape)
            edge = np.stack([r & ~ndimage.binary_erosion(r, iterations=2) for r in inside])
            edge = np.ascontiguousarray(edge, dtype=np.uint8).tobytes()
        if scale is None:
            scale = min(2.0, 900 / em.shape[2])
        super().__init__(em=em.tobytes(), mask=np.ascontiguousarray(start).tobytes(), region=edge,
                         shape=list(em.shape), scale=float(scale), brush=brush)

    @property
    def labels(self) -> np.ndarray:
        """What has been painted: a boolean array the shape of the sections."""
        return np.frombuffer(self.mask, dtype=np.uint8).reshape(self.shape) > 0
