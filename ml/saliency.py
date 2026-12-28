"""Grad-CAM saliency overlays.

What this shows: which regions of the input most increased the score for the
predicted class, computed from gradients at the last convolutional layer.

What this does NOT show, and what a viva examiner will press on:

  * It is not an explanation of the model's reasoning. It is a coarse record of
    where gradient magnitude concentrated. A model can attend to the right
    region and still be wrong, and can be right while attending to an artefact.
  * At 28x28 the map is upsampled from a 7x7 or 3x3 activation grid. Every
    smooth contour you see is interpolation, not evidence. Treat it as a blob,
    never as a boundary.
  * Saliency methods have failed sanity checks in the literature: some produce
    near-identical maps for a trained model and one with randomised weights.
    A plausible-looking heatmap is not evidence the model learned anything.

It is included because reviewers reasonably ask "where did it look?", and
refusing to answer is worse than answering with the caveats attached.
"""
from __future__ import annotations

import base64
import io

import numpy as np
import torch
from PIL import Image

# Resolution of the returned overlay. The underlying map is far coarser; this is
# only so the image is legible in a browser next to the original.
OVERLAY_PX = 224


def _jet(gray: np.ndarray) -> np.ndarray:
    """Map [0,1] to a blue-to-red colour ramp, as uint8 RGB.

    Hand-rolled rather than pulling in matplotlib for one colormap: this module
    runs inside an API request and matplotlib is a heavy, stateful import.
    """
    g = np.clip(gray, 0.0, 1.0)
    # Piecewise ramp approximating 'jet': blue -> cyan -> yellow -> red.
    r = np.clip(1.5 - np.abs(4.0 * g - 3.0), 0, 1)
    b = np.clip(1.5 - np.abs(4.0 * g - 1.0), 0, 1)
    gr = np.clip(1.5 - np.abs(4.0 * g - 2.0), 0, 1)
    return (np.stack([r, gr, b], axis=-1) * 255).astype(np.uint8)


def gradcam_overlay(model, x: torch.Tensor, class_idx: int,
                    original: Image.Image) -> dict | None:
    """Return a Grad-CAM overlay as a PNG data URL, or None if it cannot run.

    Never raises: an explainability extra must not be able to fail a prediction
    the user actually asked for.
    """
    try:
        from pytorch_grad_cam import GradCAM
        from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

        layer = getattr(model, "cam_target_layer", None)
        if layer is None:
            return None

        # pytorch-grad-cam returns a map already upsampled to the input size, so
        # its shape hides how coarse the evidence really is. Record the target
        # layer's own spatial resolution, which is the number that matters.
        grid: tuple[int, int] | None = None

        def record(_module, _inp, out):
            nonlocal grid
            if out.ndim == 4:
                grid = (int(out.shape[-2]), int(out.shape[-1]))

        handle = layer.register_forward_hook(record)
        try:
            # Grad-CAM needs gradients, so this runs outside the caller's no_grad.
            with torch.enable_grad():
                cam = GradCAM(model=model, target_layers=[layer])
                grayscale = cam(input_tensor=x.clone(),
                                targets=[ClassifierOutputTarget(int(class_idx))])[0]
        finally:
            handle.remove()

        if grid is None:                      # hook never fired; don't guess
            return None
        m = grayscale - grayscale.min()
        m = m / m.max() if m.max() > 0 else m

        heat = Image.fromarray(_jet(m)).resize((OVERLAY_PX, OVERLAY_PX), Image.BILINEAR)
        base = original.convert("RGB").resize((OVERLAY_PX, OVERLAY_PX), Image.BILINEAR)
        blended = Image.blend(base, heat, alpha=0.45)

        buf = io.BytesIO()
        blended.save(buf, format="PNG", optimize=True)
        return {
            "overlay_png": "data:image/png;base64,"
                           + base64.b64encode(buf.getvalue()).decode("ascii"),
            "source_grid": f"{grid[0]}x{grid[1]}",
            "method": "Grad-CAM",
            "caveat": (
                f"Computed at {grid[0]}x{grid[1]} and upsampled to {OVERLAY_PX}px. "
                f"The smooth shapes are interpolation, not detected boundaries. "
                f"This shows where gradients concentrated, which is not the same "
                f"as what the model understood, and a convincing heatmap is not "
                f"evidence the prediction is correct."),
        }
    except Exception:
        # Explainability is a nice-to-have; a failure here must stay invisible
        # to the prediction path rather than turning a good answer into a 500.
        return None
