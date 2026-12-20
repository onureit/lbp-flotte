"""Use files uploaded in the app instead of the reference dataset, which is never changed."""

import shutil
import tempfile
from pathlib import Path

from fleet.pipeline import compute

WAVE_FILE = "wave_business_transactions.csv"
WHATSAPP_FILE = "whatsapp_ops_group_export.txt"


def active_input_dir(reference_dir: Path, uploads_dir: Path) -> Path:
    """Return the folder to compute from: the uploads if there are any."""
    return uploads_dir if uploads_dir.exists() else reference_dir


def install_uploads(
    files: dict[str, bytes], reference_dir: Path, uploads_dir: Path, manual_dir: Path, config: dict
) -> None:
    """Replace the given files and keep the others. Nothing changes if the engine rejects them."""
    unknown = set(files) - {WAVE_FILE, WHATSAPP_FILE}
    if unknown:
        raise ValueError(f"These files cannot be uploaded: {sorted(unknown)}")
    with tempfile.TemporaryDirectory() as folder:
        candidate = Path(folder) / "input"
        shutil.copytree(active_input_dir(reference_dir, uploads_dir), candidate)
        for name, content in files.items():
            (candidate / name).write_bytes(content)
        compute(candidate, manual_dir, config)
        shutil.copytree(candidate, uploads_dir, dirs_exist_ok=True)


def remove_uploads(uploads_dir: Path) -> None:
    """Go back to the reference dataset."""
    shutil.rmtree(uploads_dir)
