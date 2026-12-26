"""Encrypt files that hold people's words, so that a runner can hand them to the author.

The certificate is public. The private key is not in the repository. Usage: python3 -m scripts.care_barriers.seal FILE KEY
"""

from __future__ import annotations

import gzip
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import CERTIFICATE


def seal(value: Any, target: Path) -> None:
    data = gzip.compress(json.dumps(value, ensure_ascii=False).encode("utf-8"), mtime=0)
    target.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes256", "-outform", "DER", "-out", str(target), str(CERTIFICATE)], input=data, check=True)


def unseal(source: Path, key: Path, certificate: Path = CERTIFICATE) -> Any:
    done = subprocess.run(["openssl", "cms", "-decrypt", "-binary", "-inform", "DER", "-in", str(source), "-inkey", str(key), "-recip", str(certificate)],
                          capture_output=True, check=True)
    return json.loads(gzip.decompress(done.stdout).decode("utf-8"))


if __name__ == "__main__":
    found = unseal(Path(sys.argv[1]), Path(sys.argv[2]))
    print(type(found).__name__, len(found))
