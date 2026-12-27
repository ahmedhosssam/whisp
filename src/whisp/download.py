"""Download a speech model from Hugging Face, unless it's already on this Mac."""

from collections.abc import Callable
from pathlib import Path

from huggingface_hub import hf_hub_download
from tqdm import tqdm


def download(
    repo: str,
    file: str,
    revision: str,
    folder: Path | None = None,
    on_progress: Callable[[int], None] | None = None,
) -> str:
    """Return the path of the file, downloading it first if it's missing.

    It appears there only once it's complete, so quitting halfway never leaves a broken model.
    `on_progress` gets the percentage each time it goes up, and nothing if there's no download.
    Without it, the progress is shown in the terminal.
    """
    shown = -1

    class Progress(tqdm):
        """Stands in for the progress bar that Hugging Face would draw in the terminal."""

        def __init__(self, *args, **kwargs) -> None:
            super().__init__(*args, **kwargs, disable=True)  # draws nothing
            self.update(0)

        def update(self, n: float | None = 1) -> None:
            nonlocal shown
            self.n += n or 0
            # There are two bars, for the bytes received and the bytes saved. Follow the one ahead.
            percent = min(int(100 * self.n / self.total), 100) if self.total else 0
            if percent > shown:
                shown = percent
                on_progress(percent)

    return hf_hub_download(
        repo,
        file,
        revision=revision,
        local_dir=folder,
        tqdm_class=Progress if on_progress else None,
    )
