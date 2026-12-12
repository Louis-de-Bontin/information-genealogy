"""Backend package.

Put `pipeline/ai` on sys.path so `import ai_layer` works even when the editable
install is skipped. Python 3.13+ ignores hidden .pth files, and iCloud Drive
marks files in a synced venv hidden.
"""

import sys
from pathlib import Path

_AI_LAYER = Path(__file__).resolve().parents[2] / "pipeline" / "ai"
if _AI_LAYER.is_dir() and str(_AI_LAYER) not in sys.path:
    sys.path.insert(0, str(_AI_LAYER))
