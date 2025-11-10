# Photo Forge

Photo Forge is a lightweight set of Python tools for offloading and organising photos.  

It rebuilds functionality that was lost during a rushed OS upgrade, restoring a simple
workflow for copying files from SD cards into date-based folders.

The project is managed via **`pyproject.toml`** and developed using **`uv`** for fast,
reproducible environments.

---

## Installation

```bash
git clone https://github.com/oiraoira/photo-forge.git
cd photo-forge
uv sync
```

Run tools with:

```bash
uv run mdcopy <source> <destination>
```

---

## mdcopy

The script `mdcopy` scans a source directory for RAW, JPEG and TIFF files, groups them by
**modification date**, compares with the destination, shows a colourised summary, and
copies only the missing files.

### Example

```bash
uv run mdcopy /media/sdcard ~/Pictures/2025
```

### Screenshot

![mdcopy screenshot](mdcopy_screenshot.png)

Green = total files for that date.
Red = existing files in destination + new files to copy.

---

### RAW Format Support

RAW extensions are defined in:

```
photo_forge/files_ext.yaml
```

Add new formats by extending the YAML; `mdcopy` picks them up automatically.

## License

MIT License.
