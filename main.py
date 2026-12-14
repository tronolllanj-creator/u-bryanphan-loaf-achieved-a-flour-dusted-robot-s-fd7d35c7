"""Write the bundled loaf.jpg asset verbatim as entry.png for the make.fun gate."""
import os
import struct


def _read_dimensions(data: bytes) -> tuple[int, int]:
    """Parse width and height from the JPEG SOF0 or SOF2 marker."""
    idx = 2  # skip SOS-free start marker already verified as FF D8
    n = len(data)
    while idx + 4 <= n:
        if data[idx] != 0xFF:
            raise ValueError("invalid JPEG stream framing")
        marker = data[idx + 1]
        length = struct.unpack(">H", data[idx + 2 : idx + 4])[0]
        if marker in (0xC0, 0xC2):
            if idx + 9 > n:
                raise ValueError("truncated SOF segment")
            height = struct.unpack(">H", data[idx + 5 : idx + 7])[0]
            width = struct.unpack(">H", data[idx + 7 : idx + 9])[0]
            return width, height
        if marker == 0xD9:
            raise ValueError("no SOF marker found")
        # skip segment payload (length includes length field itself)
        idx += 2 + length
    raise ValueError("unexpected EOF while scanning JPEG markers")


def main() -> None:
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    primary_path = os.path.join(output_dir, "entry.png")
    fallback_path = "/output/entry.png"

    script_dir = os.path.dirname(os.path.abspath(__file__))
    asset_path = os.path.join(script_dir, "loaf.jpg")
    if not os.path.isfile(asset_path):
        asset_path = "loaf.jpg"  # resolve relative to CWD if not next to script

    with open(asset_path, "rb") as fh:
        data = fh.read()

    if len(data) < 4:
        raise ValueError("JPEG too small")
    if not data.startswith(b"\xff\xd8"):
        raise ValueError("missing JPEG start marker")
    if not data.endswith(b"\xff\xd9"):
        raise ValueError("missing JPEG end marker")
    if len(data) > 1048576:
        raise ValueError("JPEG exceeds 1 MiB")

    width, height = _read_dimensions(data)
    if width > 1024 or height > 1024:
        raise ValueError("dimensions exceed 1024x1024")

    os.makedirs(output_dir, exist_ok=True)
    try:
        os.makedirs("/output", exist_ok=True)
    except OSError:
        pass

    with open(primary_path, "wb") as fh:
        fh.write(data)

    if primary_path != fallback_path:
        try:
            with open(fallback_path, "wb") as fh:
                fh.write(data)
        except OSError:
            pass

    print(f"{primary_path}: {len(data)} bytes ({len(data)/1024:.1f} KiB) {width}x{height}")


if __name__ == "__main__":
    main()
