import subprocess as sp, sys, os, shutil
from pathlib import Path

os.chdir(Path(__file__).parent)
os.environ.update(PYTHONUTF8="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
if "--snapshot" in sys.argv:
    os.environ["BANK_BACKEND"] = str(Path("snapshot").resolve())
if "--repo" in sys.argv:
    os.environ["BANK_BACKEND"] = str(Path("../backend").resolve())
base = Path(os.environ.get("BANK_BACKEND", "../backend"))
if not (base / "app/core/security.py").is_file() and "BANK_BACKEND" not in os.environ:
    base = Path("snapshot")
if not (base / "app/core/security.py").is_file():
    raise FileNotFoundError(base)
print("Backend:", base.resolve(), flush=True)
sp.run(["dotnet", "build", "Banking.sln", "-c", "Release"], check=True)
out = Path("reports")
if out.exists() and any(out.iterdir()):
    import time

    out.rename("reports-" + str(time.time_ns()))
out.mkdir(exist_ok=True)
sp.run(
    [
        "dotnet",
        "bin/Release/net8.0/Banking.UnitTests.dll",
        "--workers=0",
        "--result=reports/NUnit.xml",
    ],
    check=True,
)
sp.run([sys.executable, "report.py", *sys.argv[1:]], check=True)