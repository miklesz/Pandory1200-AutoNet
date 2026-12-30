import shutil
import struct
import subprocess as sp
import sys
import tempfile
from pathlib import Path as P

if not __debug__:
    raise RuntimeError("Run tests without -O")
image = sys.argv[1] if len(sys.argv) > 1 else "Ready/pandory.sqxz"
s = sp.check_output(
    ["7zz", "x", "-so", image, "usr/libexec/pandory-hdf-session"]
).decode()
assert P("menu.sh").read_text() in s
assert b"wb-return" in sp.check_output(
    ["7zz", "x", "-so", image, "usr/libexec/pandory-persistent-services"]
)
for mode, ids, keys in [
    ("start", "1c59", []),
    ("select", "1c59", []),
    ("select", "always", [103]),
    ("start", "abcd", []),
    ("off", "1c59", []),
    ("start", "both", []),
    ("start", "none", []),
    ("start", "early", [103, 28]),
    ("start", "edge", [103, 28]),
    ("start", "always", [103, 28]),
    ("start", "blink", [103, 28]),
    ("start", "cancel", []),
    ("start", "lost", [103]),
]:
    with tempfile.TemporaryDirectory() as d:
        p = P(d)
        sys = p / "sys/class/input/event3/device"
        (sys / "id").mkdir(parents=True)
        (sys / "capabilities").mkdir()
        (sys / "capabilities/key").write_text("ffffffffffffffff")
        (sys / "phys").write_text("usb-test/input0")
        (sys / "id/vendor").write_text("abcd" if ids == "abcd" else "1c59")
        (sys / "id/product").write_text("fe01")
        other = sys.parents[1] / "event1/device"
        shutil.copytree(sys, other)
        (other / "phys").write_text("usb-test/input1")
        if ids != "both":
            (other / "capabilities/key").write_text("10000000")
        if ids == "none":
            (sys / "capabilities/key").write_text("10000000")
            (sys / "id/product").write_text("fe01")
            (sys / "name").write_text("A1200 KeyBoard")
        f = p / "dev/input/event3"
        f.parent.mkdir(parents=True)
        f.touch()
        g = f.with_name("event1")
        g.touch()
        (p / "StartWB.txt").write_text(mode)
        t = (
            s.split("set -eu")[0]
            .replace("/tmp/wb-return-once", d + "/once")
            .replace("/run/media/usb", d)
            .replace("/sys/class/", d + "/sys/class/")
            .replace("/dev/input/", d + "/dev/input/")
            .replace("[ -c ", "[ -f ")
            .replace("usleep ", ": ")
            .replace("sleep 7", ":")
            .replace("sleep 5", ":")
            .replace("usleep ", ": ")
        )
        fd = p / "native/23/fd"
        fd.mkdir(parents=True)
        (fd.parent / "comm").write_text("manhattan\n")
        (fd.parent / "stat").write_text("23 (manhattan) S 1\n")
        if ids in ("always", "blink"):
            (fd / "5").symlink_to(f)
        t = (
            t.replace("/proc/1/root/../proc", d + "/native")
            .replace(
                "read t rest </proc/uptime || exit 1",
                "tick=$((" + "${tick:-0}+10)); t=100.00",
            )
            .replace("ms=$((a*100+1$b-100))", "ms=$tick")
            .replace(
                "  age=",
                f"""
  if [ "{ids}" = blink ] && [ "$tick" = 70 ]; then unlink "{fd}/5"; fi
  if [ "$tick" = {30 if ids=="early" else 110} ]; then
    case {ids} in
     early|edge|lost|blink) ln -s "{f}" "{fd}/5";;
     cancel) echo off >"{p}/StartWB.txt";;
    esac
  fi
  age=""",
            )
            .replace(
                " echo up1",
                " echo up1"
                + (' ; unlink "' + str(fd) + '/5"' if ids == "lost" else ""),
            )
        )
        for _ in range(2):
            sp.run(["sh", "-c", t, "sh", "wb-return"], check=True)
        print((p / "StartWB.log").read_text() if (p / "StartWB.log").exists() else "-")
        if ids in ("early", "always"):
            assert "160 cs keyboard" in (p / "StartWB.log").read_text()
        if ids in ("edge", "blink"):
            assert "210 cs keyboard" in (p / "StartWB.log").read_text()
        if mode != "off" and ids == "1c59":
            assert "710 cs timer" in (p / "StartWB.log").read_text()
        assert g.stat().st_size == 0
        events = list(struct.iter_unpack("<IIHHi", f.read_bytes()))
        assert events == [
            e
            for key in keys
            for v in [1, 0]
            for e in [(0, 0, 1, key, v), (0, 0, 0, 0, 0)]
        ], events[:6]
        print(mode, ids, len(events), "pass")
