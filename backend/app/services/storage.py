import shutil
from pathlib import Path


def remove_asset_directory(root: Path, directory: Path) -> None:
    """Delete only one immediate asset directory inside the configured storage root."""
    resolved_root = root.resolve()
    resolved_target = directory.resolve()
    if resolved_target.parent != resolved_root or resolved_target == resolved_root:
        raise ValueError("Asset deletion target is outside the configured storage root")
    if resolved_target.exists():
        if not resolved_target.is_dir():
            raise ValueError("Asset deletion target must be a directory")
        shutil.rmtree(resolved_target)
