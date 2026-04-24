"""Create placeholder PNG icons for the extension."""
import base64
from pathlib import Path

# Minimal valid 1x1 transparent PNG (Chrome will scale)
PNG_B64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
data = base64.b64decode(PNG_B64)

icons_dir = Path(__file__).resolve().parent.parent / "icons"
icons_dir.mkdir(exist_ok=True)
for size in [16, 32, 48]:
    (icons_dir / f"icon{size}.png").write_bytes(data)
print("Created icon16.png, icon32.png, icon48.png in extension/icons/")
