import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".github" / "docs" / "scripts"))
sys.path.insert(0, str(ROOT / "camps" / "base-camp" / "setup"))
sys.path.insert(0, str(ROOT / "camps" / "camp-1" / "scripts"))

os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ.pop("APPLICATIONINSIGHTS_CONNECTION_STRING", None)
