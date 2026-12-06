import signal
import sys
from types import FrameType


class AppError(Exception):
    """Base for every expected, cleanly reported failure."""


def signal_handler(sig: int, _frame: FrameType | None) -> None:
    signal.signal(sig, signal.SIG_IGN)
    print("\n\n\n############   Signal received"
          " quitting application   #################\n\n",
          file=sys.stderr, flush=True)
    sys.exit(128 + sig)
