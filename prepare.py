"""Build offline copies only. Never write to the source stick."""

import argparse
import hashlib
import re
import shutil
import subprocess
from pathlib import Path

from guest import ROOT, run
from patch import patch


def require(test, reason):
    if not test:
        raise ValueError(reason)


def prepare(usb, rom, out):
    require(
        not out.is_relative_to(usb),
        "Choose an empty new output path outside the USB drive",
    )
    require(
        rom.is_file() and rom.stat().st_size == 524288, "Expected A1200 Kickstart ROM"
    )
    for f in ("StartWB.txt", "StartWB.log"):
        require(not (usb / f).exists(), "Existing installation or marker")
    img = usb / "Pandory/.fs/pandory.sqxz"
    vhd = "thea1200_system.vhd"
    uae = "thea1200_system.uae"
    h = (usb / "Activate Pandory Services.hdf").read_bytes()
    require(
        hashlib.sha256(h).hexdigest()
        == "31ae4b7a47ee54607d8d7dc9f9af9f13e479760e5b51382b3932cb31fd8ab3b3",
        "Unsupported Services HDF",
    )
    services = b"".join(h[i + 24 : i + 512] for i in range(71680, 84480, 512))[:11928]
    require(
        hashlib.sha256(services).hexdigest()
        == "4bfe355ff181b535289790722842ba2c021fa54d13d273dff32c92656be22e6e",
        "Launcher mismatch",
    )
    cfg = (usb / uae).read_bytes()
    require(
        not re.search(rb"(?im)^\s*bsdsocket_emu\s*=", cfg),
        "Use stock UAE settings without an existing bsdsocket override",
    )
    data = patch(img.read_bytes())
    out.mkdir()
    d = out / "work"
    d.mkdir()
    backup = out / "Backup"
    backup.mkdir()
    for f in (img, usb / vhd, usb / uae):
        shutil.copyfile(f, backup / f.name)
    shutil.copyfile(backup / vhd, d / "system.vhd")
    (d / "Services").write_bytes(services)
    for f in ["Early", "Late", "Probe"]:
        shutil.copyfile(ROOT / f, d / f)
    run(
        d,
        rom,
        """If EXISTS SYS:PNet29
 Quit 20
EndIf
Copy S:Startup-Sequence NETLAB:Old""",
    )
    old = (d / "Old").read_bytes()
    require(
        old.splitlines().count(b"BindDrivers") == 1
        and old.count(b"\nC:LoadWB\n") == 1
        and b"PNet29" not in old,
        "Unsupported startup sequence",
    )
    new = old.replace(
        b"\nBindDrivers\n",
        b"""
BindDrivers
If NOT EXISTS SYS:PNet29/Off
 If NOT EXISTS SYS:PNet29/Back16
  C:Execute SYS:PNet29/Early
 EndIf
EndIf
""",
    ).replace(
        b"\nC:LoadWB\n", b"\nC:LoadWB\nRun >NIL: <NIL: C:Execute SYS:PNet29/Late\n"
    )
    require(new != old and b"PNet29/Early" in new, "No insertion point")
    (d / "New").write_bytes(new)
    files = ["Services", "Early", "Late", "Probe"]
    run(
        d,
        rom,
        "MakeDir SYS:PNet29\n"
        + "".join(f"Copy NETLAB:{f} SYS:PNet29/{f}\n" for f in files)
        + "Protect SYS:PNet29/Probe rwed\nProtect SYS:PNet29/Services rwed\nCopy NETLAB:New S:Startup-Sequence",
    )
    run(
        d,
        rom,
        "Copy S:Startup-Sequence NETLAB:Check\n"
        + "".join(f"Copy SYS:PNet29/{f} NETLAB:Check{f}\n" for f in files),
    )
    require(
        (d / "Check").read_bytes() == new
        and all(
            (d / ("Check" + f)).read_bytes() == (d / f).read_bytes() for f in files
        ),
        "Guest verification failed",
    )
    stage = out / "stage"
    stage.mkdir()
    (stage / "pandory.sqxz").write_bytes(data)
    for name in ["hdf-session", "persistent-services"]:
        raw = subprocess.check_output(
            ["7zz", "x", "-so", stage / "pandory.sqxz", "usr/libexec/pandory-" + name]
        )
        require(b"wb-return" in raw, "Archive verification failed")
        subprocess.run(["sh", "-n"], input=raw, check=True)
    (stage / uae).write_bytes(cfg.rstrip(b"\n") + b"\nbsdsocket_emu=true\n")
    shutil.copyfile(d / "system.vhd", stage / vhd)
    (stage / "StartWB.txt").write_text("select\n")
    stage.rename(out / "Ready")
    print("Verified. Use the README to install from", out / "Ready")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for k in ("usb", "rom", "output"):
        ap.add_argument(k, type=Path)
    a = ap.parse_args()
    prepare(a.usb.resolve(), a.rom.resolve(), a.output.resolve())
