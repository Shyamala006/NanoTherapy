"""Upload validation. These run with no model present: decoding happens first."""
import io
import numpy as np
import pytest
from PIL import Image

from ml.predict import InvalidImage, ModelUnavailable, decode_image, load_model, preprocess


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
