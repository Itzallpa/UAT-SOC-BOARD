"""Build SOC_Dashboard_Setup.zip: the dashboard + its own Python, for a PC that has nothing installed.

    py installer\\build_installer.py [output folder]      (default: Desktop)

Code comes from the last commit (git HEAD). Never packed: user accounts, SPX cookie, SPX Chrome profile, logs.
Run it with Python 3.12 (64-bit): the packages must match the bundled Python.
"""
import io
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

PY_VERSION = "3.12.10"
PY_URL = f"https://www.python.org/ftp/python/{PY_VERSION}/python-{PY_VERSION}-embed-amd64.zip"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
NAME = "SOC_Dashboard_Setup"

SKIP_DIRS = ("installer/", "scripts/", "Skip/", "apps_script/")
SKIP_FILES = {
    "SOCN-Dashboard", ".gitignore", "data/activity_logs.json",
    # these start the server with an installed Python / belong to other machines
    "run_app.bat", "run_uat.bat", "run_dashboard.bat", "run_company_network.bat", "run_serveo_tunnel.bat",
    "start_background_server.vbs",
}
# current settings and lookup tables of this machine (no accounts, no cookies)
LOCAL_DATA = ["system_settings.json", "upc_ndd_hubs.json", "lh_trip_refs_cache.json", "ttb_cot_cache.json",
              "cutoff_sheet_cache.json", "obd_zone_map.json", "hub_zone_map.json"]
FORBIDDEN = ("users_db", "spx_session", "spx_chrome_profile", "spx_outbound_")


def main():
    if sys.version_info[:2] != (3, 12) or sys.maxsize < 2 ** 32:
        sys.exit("Run this with 64-bit Python 3.12")
    out_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser("~"), "Desktop")
    work = tempfile.mkdtemp(prefix="soc_setup_")
    try:
        root = os.path.join(work, NAME)
        app, py = os.path.join(root, "payload", "app"), os.path.join(root, "payload", "python")
        os.makedirs(app)

        print("1/4 dashboard files (git HEAD)")
        tar = subprocess.run(["git", "-C", REPO, "archive", "--format=tar", "HEAD"], check=True, capture_output=True).stdout
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            t.extractall(app, filter="data", members=[
                m for m in t.getmembers()
                if m.name not in SKIP_FILES and not (m.name + "/").startswith(SKIP_DIRS)])
        for f in LOCAL_DATA:
            src = os.path.join(REPO, "data", f)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(app, "data", f))

        print("2/4 Python", PY_VERSION)
        with urllib.request.urlopen(PY_URL, timeout=120) as r:
            zipfile.ZipFile(io.BytesIO(r.read())).extractall(py)
        # the embeddable Python only looks in the folders listed here
        with open(os.path.join(py, "python312._pth"), "w", encoding="ascii") as f:
            f.write("python312.zip\n.\nLib\\site-packages\n..\\app\n")
        sig = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "$s = Get-AuthenticodeSignature -LiteralPath $env:F; \"$($s.Status)|$($s.SignerCertificate.Subject)\""],
            env=dict(os.environ, F=os.path.join(py, "python.exe")), capture_output=True, text=True).stdout.strip()
        if not sig.startswith("Valid|") or "Python Software Foundation" not in sig:
            sys.exit("python.exe signature check failed: " + sig)

        print("3/4 packages")
        # same versions as this machine, where the dashboard is known to work
        frozen = os.path.join(work, "constraints.txt")
        with open(frozen, "w", encoding="utf-8") as f:
            out = subprocess.run([sys.executable, "-m", "pip", "freeze"], check=True, capture_output=True, text=True).stdout
            f.write("\n".join(x for x in out.splitlines() if "==" in x and "@" not in x))
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-compile",
                        "--only-binary=:all:", "--target", os.path.join(py, "Lib", "site-packages"),
                        "-r", os.path.join(app, "requirements.txt"), "-c", frozen], check=True)
        # the packages' own test suites are not needed (pandas.testing / numpy.testing are separate and stay)
        for pkg in ("pandas", "numpy"):
            for d, dirs, _ in os.walk(os.path.join(py, "Lib", "site-packages", pkg)):
                if "tests" in dirs:
                    shutil.rmtree(os.path.join(d, "tests"))
                    dirs.remove("tests")

        shutil.copy2(os.path.join(HERE, "START.bat"), os.path.join(root, "payload", "START.bat"))
        for f in ("INSTALL.bat", "README_TH.txt"):
            shutil.copy2(os.path.join(HERE, f), os.path.join(root, f))

        print("4/4 zip")
        bad, longest, target = [], 0, os.path.join(out_dir, NAME + ".zip")
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for d, _, files in os.walk(root):
                for f in files:
                    p = os.path.join(d, f)
                    rel = os.path.relpath(p, root)   # no top folder: "Extract All" already makes one
                    longest = max(longest, len(rel))
                    if "site-packages" not in rel and any(x in rel for x in FORBIDDEN):
                        bad.append(rel)
                    z.write(p, rel)
        if bad:
            os.remove(target)
            sys.exit("Private files would be packed, stopped: " + ", ".join(bad))
        # Windows stops at 260 characters; leave room for C:\Users\<name>\Downloads\SOC_Dashboard_Setup\
        if longest > 170:
            sys.exit(f"A path inside the zip is too long ({longest})")
        print(f"longest path inside: {longest}")
        print(f"OK {target} ({os.path.getsize(target) / 1e6:.0f} MB)")
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
