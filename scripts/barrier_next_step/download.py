"""Download the pinned model files. This is the only step that receives the Hugging Face token; it never prints it."""

from __future__ import annotations

import os
import sys

from . import MODEL


def main() -> None:
    from huggingface_hub import snapshot_download
    from huggingface_hub.errors import GatedRepoError, HfHubHTTPError

    repo, revision = MODEL
    try:
        snapshot_download(repo, revision=revision, local_dir=os.environ["MODEL_DIR"], token=os.environ["HF_TOKEN"] or False,
                          allow_patterns=["*.json", "*.safetensors", "tokenizer.model"])
    except (GatedRepoError, HfHubHTTPError) as error:
        sys.exit(f"The model files could not be downloaded: {type(error).__name__}")
    print("downloaded", repo, revision)


if __name__ == "__main__":
    main()
