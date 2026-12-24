"""Registered lower-band layout without rendering or manufacturing geometry."""
# Copyright 2026 LowKeyLabs LLC
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path

import pytest

from lowkey_artifact_builder.model.models.shape.field_layout import (
    FieldBox,
    NameTagRegions,
    plan_name_tag_regions,
)
from lowkey_artifact_builder.model.models.shape.qr import (
    QRInterior,
    compose_qr,
    encode_qr,
    minimum_qr_footprint,
)

INTERIOR = FieldBox(-0.49, -0.30, 0.98, 0.60)


def _plan(
    *,
    logo: bool,
    contact: bool,
    qr: float | None,
    layout: str = "auto",
) -> NameTagRegions:
    return plan_name_tag_regions(
        INTERIOR,
        fraction=1 / 3,
        margin=0.02,
        gap=0.02,
        layout=layout,
        has_logo=logo,
        has_contact=contact,
        qr_size=qr,
    )


@pytest.mark.parametrize(
    "logo,contact,qr",
    [
        (False, False, None),
        (False, True, None),
        (True, False, None),
        (False, False, 0.25),
        (True, True, None),
        (False, True, 0.25),
        (True, False, 0.25),
        (True, True, 0.25),
    ],
)
def test_auto_regions_are_disjoint_and_name_band_is_invariant(
    logo: bool, contact: bool, qr: float | None
) -> None:
    plan = _plan(logo=logo, contact=contact, qr=qr)
    assert plan.upper == FieldBox(-0.49, -0.30, 0.98, 0.60 / 3)
    assert (plan.logo is not None) is logo
    assert (plan.contact is not None) is contact
    assert (plan.qr is not None) is (qr is not None)
    usable = plan.lower.inset(0.02)
    boxes = [box for box in (plan.logo, plan.contact, plan.qr) if box is not None]
    for index, box in enumerate(boxes):
        assert not plan.upper.overlaps(box)
        assert box.width > 0 and box.height > 0
        assert box.x >= usable.x - 1e-10
        assert box.right <= usable.right + 1e-10
        assert box.y >= usable.y - 1e-10
        assert box.bottom <= usable.bottom + 1e-10
        assert not any(box.overlaps(other) for other in boxes[index + 1 :])
    if plan.qr is not None:
        assert plan.qr.width == plan.qr.height == qr


def test_unused_regions_release_width_and_presets_can_hide_contact() -> None:
    full = _plan(logo=True, contact=True, qr=0.25)
    no_contact = _plan(logo=True, contact=True, qr=0.25, layout="logo-qr")
    no_qr = _plan(logo=True, contact=True, qr=None)
    assert full.logo is not None and no_contact.logo is not None
    assert full.contact is not None and no_qr.contact is not None
    assert no_contact.contact is None
    assert no_contact.logo.width > full.logo.width
    assert no_qr.contact.width > full.contact.width
    assert full.upper == no_contact.upper == no_qr.upper


def test_explicit_preset_rejects_missing_or_unrequested_foreground() -> None:
    with pytest.raises(ValueError, match="matching Artwork and QR"):
        _plan(logo=False, contact=True, qr=0.25, layout="logo-contact-qr")
    with pytest.raises(ValueError, match="matching Artwork and QR"):
        _plan(logo=True, contact=True, qr=None, layout="contact")
    with pytest.raises(ValueError, match="requires visible contact"):
        _plan(logo=False, contact=False, qr=None, layout="contact")


def test_qr_footprint_is_not_shrunk_to_fit() -> None:
    with pytest.raises(ValueError, match="cannot fit in the lower"):
        _plan(logo=True, contact=True, qr=0.5)


def test_qr_explicit_center_retains_size_and_reports_actual_minimum(tmp_path: Path) -> None:
    payload = "https://example.test"
    minimum = minimum_qr_footprint(encode_qr(payload))
    interior = QRInterior(vertices=((-0.5, -0.3), (0.5, -0.3), (0.5, 0.3), (-0.5, 0.3)))
    with pytest.raises(ValueError, match=f"at least {minimum:g} mm"):
        compose_qr(
            tmp_path,
            payload=payload,
            qr_size=minimum - 0.1,
            shape_size=100,
            alignment="centered",
            position=0,
            interior=interior,
            center=(0.30, 0.10),
        )
    qr = compose_qr(
        tmp_path,
        payload=payload,
        qr_size=25,
        shape_size=100,
        alignment="centered",
        position=0,
        interior=interior,
        center=(0.30, 0.10),
    )
    assert qr.footprint.x == pytest.approx(0.175)
    assert qr.footprint.y == pytest.approx(-0.025)
    assert qr.footprint.width == pytest.approx(0.25)
    assert qr.footprint.height == pytest.approx(0.25)
