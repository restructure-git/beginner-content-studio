import shutil
from pathlib import Path

import pytest

FIXTURE_PACKAGE = Path(__file__).parent / "fixtures" / "content-package"


@pytest.fixture
def content_package_dir(tmp_path: Path) -> Path:
    """A throwaway copy of tests/fixtures/content-package so tests never
    read or write the checked-in fixture (or any real content-package)."""
    dest = tmp_path / "content-package"
    shutil.copytree(FIXTURE_PACKAGE, dest)
    return dest
