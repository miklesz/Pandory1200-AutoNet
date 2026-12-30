import os
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def emulator():
    name = (
        os.environ.get("AMIBERRY")
        or shutil.which("amiberry")
        or "/Applications/Amiberry.app/Contents/MacOS/Amiberry"
    )
    binary = Path(name).expanduser().resolve()
    if not binary.is_file() or not os.access(binary, os.X_OK):
        raise ValueError("Set AMIBERRY to the full executable path")
    return str(binary)


def run(d, rom, body):
    d = d.resolve()
    for path in (d, rom):
        if any(c in str(path) for c in ",:\r\n"):
            raise ValueError("Unsupported path")
    (d / "S").mkdir(exist_ok=True)
    (d / "home").mkdir(exist_ok=True)
    (d / "Done").unlink(missing_ok=True)
    (d / "S/Startup-Sequence").write_text(
        (ROOT / "base").read_text() + "FailAt 5\n" + body + "\nEcho OK >NETLAB:Done\n"
    )
    cfg = d / "tools.uae"
    cfg.write_text(f"""use_gui=no
kickstart_rom_file={rom}
chipset=aga
cpu_model=68020
chipmem_size=4
fastmem_size=4
cachesize=0
sound_output=none
bsdsocket_emu=false
hardfile2=rw,DH0:{d}/system.vhd,0,0,0,512,0,,uae
uaehf0=hdf,rw,DH0:{d}/system.vhd,0,0,0,512,0,,uae
filesystem2=rw,DH2:NETLAB:{d},100
uaehf2=dir,rw,DH2:NETLAB:{d},100
""")
    with (d / "emulator.log").open("ab") as log:
        proc = subprocess.Popen(
            [emulator(), "-f", str(cfg)],
            cwd=d,
            env=dict(
                os.environ,
                HOME=str(d / "home"),
                XDG_CONFIG_HOME=str(d / "home/config"),
                XDG_DATA_HOME=str(d / "home/data"),
                XDG_CACHE_HOME=str(d / "home/cache"),
                SDL_AUDIODRIVER="dummy",
                SDL_VIDEODRIVER="dummy",
            ),
            stdout=log,
            stderr=log,
        )
        try:
            for i in range(150):
                if proc.poll() is not None:
                    break
                if (d / "Done").exists():
                    time.sleep(2)
                    return
                time.sleep(0.2)
            raise RuntimeError(
                "Guest did not finish. Check emulator.log and disk layout"
            )
        finally:
            if proc.poll() is None:
                proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
