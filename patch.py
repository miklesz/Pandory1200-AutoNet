import hashlib
import lzma
import random
import string
import subprocess
from pathlib import Path as P

ROOT = P(__file__).resolve().parent


def patch(src):
    digest = hashlib.sha256(src).hexdigest()
    stock11 = 'a008cb81c2a11acb595ed8bb302c6043646bfbc7d86841d87854fa37c77684ea'
    if (
        hashlib.sha256(src).hexdigest()
        not in (stock11, "6e4f7c973d32e5ac03c78a7e425c56056bd685c8ea3a9e7930bf1f2020ed55dc")
    ):
        raise ValueError("Expected an unmodified supported Pandory1200 1.0 or 1.1 image")
    pads = []
    pos = 27106164
    n = 34288
    new_layout = digest in (stock11, )
    if new_layout:
        pos, n = 31853392, 34728
    raw = lzma.decompress(src[pos : pos + n])

    def change(name, command):
        nonlocal raw
        i, l = {"hdf-session": (45310 if new_layout else 42954, 16134), "persistent-services": (97692 if new_layout else 93901, 3125)}[
            name
        ]
        a = raw[i : i + l]
        b = b"".join(
            line
            for line in a.splitlines(True)
            if not line.lstrip().startswith(b"#")
            or line.startswith(b"#!")
            or b"PANDORY_HDF_RUNTIME_DNS_V1" in line
        )
        b = command(b)
        if not (len(b) + 3 < len(a) and raw.count(a) == 1):
            raise ValueError("Image validation failed")
        pads.append((raw.index(a) + len(b) + 1, raw.index(a) + len(a) - 1))
        b += b"\n#" + b" " * (len(a) - len(b) - 3) + b"\n"

        subprocess.run(["sh", "-n"], input=b, check=True)
        raw = raw.replace(a, b)

    change(
        "hdf-session",
        lambda s: s.replace(
            b"set -eu\n", ROOT.joinpath("menu.sh").read_bytes() + b"set -eu\n", 1
        ),
    )
    change(
        "persistent-services",
        lambda s: s.replace(
            b"'sleep 3;",
            b"'/bin/busybox sh /usr/libexec/pandory-hdf-session wb-return </dev/null >/dev/null 2>&1 & sleep 3;",
        ),
    )
    if not (b"wb-return </dev/null" in raw):
        raise ValueError("Image validation failed")

    def encode(x):
        return lzma.compress(
            x,
            check=lzma.CHECK_CRC32,
            filters=[{"id": lzma.FILTER_LZMA2, "dict_size": 131072, "preset": 6}],
        )

    size = len(encode(raw))

    if not (size <= n):
        raise ValueError("Image validation failed")

    spans = pads

    rng = random.Random(15)
    fill = "".join(
        rng.choices(
            string.ascii_letters + string.digits, k=sum(b - a - 1 for a, b in spans)
        )
    ).encode()
    k = int((n - size) * 1.27)
    for i in range(80):
        k = min(len(fill), k)
        new = bytearray(raw)
        left = fill[:k]
        for a, b in spans:
            part = left[: b - a - 1]
            left = left[len(part) :]
            new[a + 1 : a + 1 + len(part)] = part
        data = encode(bytes(new))
        if len(data) == n:
            break
        k += int((n - len(data)) * 1.28) + rng.randint(-4, 4)
    else:
        raise ValueError("fit failed")
    if not (lzma.decompress(data) == new):
        raise ValueError("Image validation failed")
    return src[:pos] + data + src[pos + n :]
