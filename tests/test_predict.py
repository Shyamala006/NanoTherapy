"""Upload validation. These run with no model present: decoding happens first."""
import io
import numpy as np
import pytest
from PIL import Image

from ml.predict import InvalidImage, ModelUnavailable, decode_image, load_model, preprocess
from ml.registry import load_registry


def _png(w=64, h=64) -> bytes:
    buf = io.BytesIO()
    Image.fromarray(
        np.random.default_rng(0).integers(0, 255, (h, w, 3), dtype=np.uint8)
    ).save(buf, format="PNG")
    return buf.getvalue()


def test_valid_png_decodes_to_rgb():
    img = decode_image(_png())
    assert img.mode == "RGB" and img.size == (64, 64)


@pytest.mark.parametrize("raw,match", [
    (b"", "empty"),
    (b"not an image at all", "could not be read"),
])
def test_junk_is_rejected_with_a_readable_message(raw, match):
    with pytest.raises(InvalidImage, match=match):
        decode_image(raw)


def test_tiny_images_are_rejected():
    with pytest.raises(InvalidImage, match="too small"):
        decode_image(_png(8, 8))


def test_oversized_upload_is_rejected_before_decoding():
    with pytest.raises(InvalidImage, match="limit"):
        decode_image(b"\x89PNG" + b"\x00" * (17 * 1024 * 1024))


def test_preprocess_produces_a_normalised_nchw_batch():
    x = preprocess(decode_image(_png()), 28)
    assert x.shape == (1, 3, 28, 28)
    assert -5 < float(x.min()) and float(x.max()) < 5     # ImageNet-normalised range


def test_unknown_task_is_rejected_rather_than_guessed():
    with pytest.raises(KeyError):
        load_model("no_such_task_at_all")


def test_untrained_task_raises_model_unavailable():
    from ml.registry import STATUS_TRAINED, load_registry
    reg = load_registry(refresh=True)
    untrained = [t for t in reg.tasks.values() if t.effective_status() != STATUS_TRAINED]
    if not untrained:
        pytest.skip("every task is trained in this checkout")
    with pytest.raises(ModelUnavailable):
        load_model(untrained[0].task_id)


def test_saliency_returns_none_instead_of_raising():
    """Grad-CAM is an extra: a failure must degrade to None, never to an error.

    predict_image calls it unguarded, so if this contract broke, an
    explainability problem would turn a correct prediction into a 500.
    """
    from ml.saliency import gradcam_overlay

    class NoCamLayer:
        """A model with no cam_target_layer, the most likely real failure."""

    assert gradcam_overlay(NoCamLayer(), None, 0, None) is None

    class Exploding:
        cam_target_layer = "not a module at all"

    assert gradcam_overlay(Exploding(), None, 0, None) is None


def test_saliency_reports_the_true_activation_grid():
    """The caveat must state the layer's own resolution, not the upsampled size.

    Reporting 28x28 for a 7x7 activation map would overstate how fine-grained
    the evidence is, in the very text written to prevent that.
    """
    from ml.saliency import gradcam_overlay
    trained = load_registry(refresh=True).trained_tasks()
    if not trained:
        pytest.skip("no trained checkpoint on this machine")
    task = trained[0]
    model, ckpt = load_model(task.task_id)
    size = int(ckpt.get("input_size", task.image_size))
    img = Image.new("RGB", (size * 2, size * 2), (120, 90, 150))
    x = preprocess(img, size)
    out = gradcam_overlay(model, x, 0, img)
    assert out is not None, "Grad-CAM should run on a trained checkpoint"
    assert out["overlay_png"].startswith("data:image/png;base64,")
    grid = out["source_grid"]
    h, w = (int(v) for v in grid.split("x"))
    assert h < size and w < size, \
        f"source_grid {grid} is not coarser than the {size}px input; it is reporting " \
        f"the upsampled size, which would overstate the map's real resolution"
