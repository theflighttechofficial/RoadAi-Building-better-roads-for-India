"""BumpAhead: a phone-based pothole early-warning network for two-wheeler riders."""

import sys

if sys.version_info < (3, 11):  # noqa: UP036 - pip may still install on old Python
    raise RuntimeError(
        f"BumpAhead needs Python 3.11 or newer; this is Python {sys.version.split()[0]}. "
        "Install Python 3.11+ from https://www.python.org/downloads/ and run setup again."
    )

from bumpahead.config import APP_VERSION as __version__

__all__ = ["__version__"]
