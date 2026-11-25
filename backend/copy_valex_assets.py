"""
Selectively copy required Valex assets from ../../valex/HTML/dist/assets into static/valex/
without modifying the original valex/ folder.
Excludes unused raw SVG/PNG icon source trees and SCSS/LESS build sources.
"""

import shutil
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
SRC_ASSETS = (BASE_DIR / ".." / ".." / "valex" / "HTML" / "dist" / "assets").resolve()
DEST_VALEX = BASE_DIR / "static" / "valex"

ASSET_FILES = [
    "css/style.css",
    "js/main.js",
    "js/defaultmenu.js",
    "js/sticky.js",
    "js/custom.js",
    "js/show-password.js",
    "js/authentication-main.js",
    "images/media/loader.svg",
    "libs/@popperjs/core/umd/popper.min.js",
    "libs/@simonwep/pickr/themes/nano.min.css",
    "libs/@simonwep/pickr/pickr.es5.min.js",
    "libs/simplebar/simplebar.min.css",
    "libs/simplebar/simplebar.min.js",
    "libs/preline/preline.js",
    "libs/apexcharts/apexcharts.min.js",
    "libs/apexcharts/apexcharts.css",
    "libs/sweetalert2/sweetalert2.min.css",
    "libs/sweetalert2/sweetalert2.all.min.js",
]

ASSET_DIRS = [
    "images/brand-logos",
    "libs/remixicon/fonts",
    "iconfonts/RemixIcons/fonts",
    "iconfonts/tabler-icons/iconfont",
    "iconfonts/feather",
    "iconfonts/bootstrap-icons/icons/font",
    "iconfonts/line-awesome/1.3.0/css",
    "iconfonts/line-awesome/1.3.0/fonts",
    "iconfonts/boxicons/css",
    "iconfonts/boxicons/fonts",
    "iconfonts/fontawesome/css",
    "iconfonts/fontawesome/webfonts",
    "iconfonts/ionicons/css",
    "iconfonts/ionicons/fonts",
    "iconfonts/materialdesignicons",
    "iconfonts/pe7-icons/pe-icon-7-stroke/css",
    "iconfonts/pe7-icons/pe-icon-7-stroke/fonts",
    "iconfonts/simple-line-icons",
    "iconfonts/typicons.font",
    "iconfonts/weather-icons-master/css",
    "iconfonts/weather-icons-master/font",
]

UNUSED_DIRS_TO_PRUNE = [
    "iconfonts/tabler-icons/icons",
    "iconfonts/tabler-icons/icons-png",
    "iconfonts/tabler-icons/icons-react",
    "iconfonts/fontawesome/svgs",
    "iconfonts/fontawesome/sprites",
    "iconfonts/fontawesome/less",
    "iconfonts/fontawesome/scss",
    "iconfonts/fontawesome/metadata",
    "iconfonts/boxicons/svg",
    "iconfonts/boxicons/src",
    "iconfonts/ionicons/ionicons",
    "iconfonts/ionicons/collection",
    "iconfonts/ionicons/esm",
    "iconfonts/line-awesome/1.3.0/svg",
    "iconfonts/line-awesome/1.3.0/scss",
]

SKIP_EXTENSIONS = {".scss", ".less", ".map", ".html", ".md", ".txt", ".json", ".yml"}


def safe_rmtree(path: Path):
    if not path.exists():
        return
    for attempt in range(4):
        try:
            shutil.rmtree(path)
            return
        except PermissionError:
            time.sleep(0.4)
    shutil.rmtree(path, ignore_errors=True)


def main():
    if not (SRC_ASSETS / "css" / "style.css").exists():
        raise FileNotFoundError(f"Valex assets not found at {SRC_ASSETS}")

    DEST_VALEX.mkdir(parents=True, exist_ok=True)
    for rel in UNUSED_DIRS_TO_PRUNE:
        safe_rmtree(DEST_VALEX / rel)

    copied = 0
    for rel in ASSET_FILES:
        src = SRC_ASSETS / rel
        dst = DEST_VALEX / rel
        if not src.exists():
            print(f"[SKIP] Missing optional file: {src}")
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1

    for rel in ASSET_DIRS:
        src = SRC_ASSETS / rel
        dst = DEST_VALEX / rel
        if not src.exists():
            print(f"[SKIP] Missing optional dir: {src}")
            continue
        for item in src.rglob("*"):
            if not item.is_file():
                continue
            if item.suffix.lower() in SKIP_EXTENSIONS:
                continue
            target = dst / item.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
            copied += 1

    print(f"Synced {copied} essential Valex asset files into {DEST_VALEX}")


if __name__ == "__main__":
    main()
