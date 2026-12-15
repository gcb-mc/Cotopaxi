import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "basecamp"))

os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ.pop("APPLICATIONINSIGHTS_CONNECTION_STRING", None)
