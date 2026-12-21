# LAB Phase 7A.2 — source delivery and local materialization

Baseline: `96c3534657ecd133b9648c3fe8bc32b720497362` (`feat(shape): Reusable rectangular geometry`).

This archive contains complete new source/test files and a deterministic materializer for the existing files. The GitHub connector could read the exact baseline, but the file container could not retrieve the repository's raw bytes. Therefore this is **not** a direct repository overlay. The materializer reconstructs the complete replacement files from your local baseline and creates a separate repository-relative ZIP. It verifies every existing file against its Git blob SHA before generating any output, rejects conflicting new files, and does not modify the working tree or run project tests.

## Generate and install the whole-file replacement ZIP

From the repository root in WSL (adjust the first archive path to your download location):

```bash
unzip -o /path/to/7A.2-materializer.zip -d /tmp/lab-7a2
python /tmp/lab-7a2/materialize_7a2.py --repo . --output /tmp/7A.2-replacements.zip
unzip -o /tmp/7A.2-replacements.zip
git diff --stat
git status --short
```

The output ZIP contains 12 complete replacement files and 5 new files. The materializer refuses an existing output path. Use a clean 7A.1 baseline; do not bypass the hash check if the repository has changed. No GitHub writes or commits are performed.

## Intended operator workflow

For an existing source-less or source-backed Artifact:

```bash
artifact config customer --realization=shape_business_card --vcard=/path/to/contact.vcf
artifact build customer --realization=shape_business_card --product=svg
```

From the focused Artifact directory, omit `customer`. The import accepts `.vcf` and `.vcard`. It stores a normalized snapshot in `shape_field_imported` in the selected Realization. It does not depend on the external file after import. Reimport updates the snapshot and leaves manually authored `shape_field` overrides alone.

```toml
[realizations.shape_business_card.parameters.shape_field]
formatted_name = "Jane Example"
telephone = []
email = ["jane@example.test"]
```

The default business card is 86.36 × 53.34 mm with provisional 3 mm corners, no CUT or background fills, outline-only contact text and a generated vCard QR when contact data is present. `shape_qr_mode` may be `vcard`, `website`, or `custom`; an explicit nonempty `shape_qr_payload` wins. To disable QR, use custom mode with an empty payload. The layout uses one fitted contact column, shared typography, and the existing Artwork and QR geometry. Use Artwork scale/offset to reserve room for a logo or photo. The code does not fetch remote media, render embedded vCard photos, support independent logo/photo instances, or implement per-block style/position overrides. Those extensions remain open in CHANGEPLAN. The vCard import supports one UTF-8 3.0/4.0 card, folded lines, escapes, repeated contact properties and mobile/fax classification; other TYPE/PREF metadata and unrelated personal properties are not preserved. The generated QR is a new vCard 4.0, not a verbatim copy of the supplied file.

## Local verification (operator-owned)

```bash
uv run pytest -m 'not slow' tests/model/shape/test_contact_fields.py tests/cli/test_vcard_import.py tests/model/shape/test_shape.py tests/model/shape/test_rectangle.py
uv run pytest -m 'not slow'
uv run pyright
uv run ruff check .
uv run pytest -m slow tests/acceptance/test_business_card.py
uv run pytest -m slow
```

Check actual card dimensions and radius. Import both orientations into xTool Studio, inspect outline-only contact blocks, confirm no actionable CUT by default, explicitly enable CUT for stock cutting, verify QR contrast and scanning with a phone, and exercise Artwork plus contact text with reserved space. Check reimport freshness, manual overrides, and existing circle/square/polygon/3MF behavior. Phase 8 slow/manual verification remains outstanding.

Combined source/tests supplied; neither RED nor GREEN has been observed. The assistant checked exact baseline anchors, new-file syntax by static parsing, and delivery archive integrity. The complete replacement archive is generated and checked on your local machine; the assistant did not execute project tests, Pyright, Ruff, Inkscape or xTool Studio.
