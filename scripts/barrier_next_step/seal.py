"""Encrypt files that hold conversation text, so that a runner can hand them to the author through the public branch.

The certificate is public and stands beside the encrypted files. The private key is not in the repository.
"""

from __future__ import annotations

import gzip
import json
import subprocess
from pathlib import Path
from typing import Any

from . import SEALED

CERTIFICATE = SEALED / "certificate.pem"


def seal(value: Any, target: Path) -> None:
    """Write `value` as encrypted, compressed JSON (CMS, AES-256)."""
    data = gzip.compress(json.dumps(value, ensure_ascii=False).encode("utf-8"), mtime=0)
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes256", "-outform", "DER", "-out", str(target), str(CERTIFICATE)],
                   input=data, check=True)


def unseal(source: Path, key: Path) -> Any:
    data = subprocess.run(["openssl", "cms", "-decrypt", "-binary", "-inform", "DER", "-in", str(source), "-inkey", str(key),
                           "-recip", str(CERTIFICATE)], capture_output=True, check=True).stdout
    return json.loads(gzip.decompress(data).decode("utf-8"))
