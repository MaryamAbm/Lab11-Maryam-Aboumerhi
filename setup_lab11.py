"""Build Lab 11 packages, then publish the GitHub repo.

Double-click setup_lab11.bat. This uses Windows PowerShell 5.1, csc, WiX, and WSL.
"""
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DESKTOP = ROOT.parent
BUILD = ROOT / "build"
TOOLS = ROOT / "tools"
PROOF = ROOT / "proof"
REPO = "Lab11-Maryam-Aboumerhi"
DESCRIPTION = "EECE 435 Lab 11 MSI and DEB packages - Maryam Aboumerhi"
COLLABORATORS = ["NourSN2004", "HusseinMoukalled", "RanimTahmoush"]
HELLO = "Hello, World from Maryam_Aboumerhi!"
CSC = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
GIT = Path(r"C:\Program Files\Git\cmd\git.exe")
POWERSHELL = Path(r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe")
WIX_URLS = [
    "https://github.com/wixtoolset/wix3/releases/download/wix3141rtm/wix314-binaries.zip",
    "https://github.com/wixtoolset/wix3/releases/download/wix314rtm/wix314-binaries.zip",
]
INSTALL_DIR = Path(os.environ["LOCALAPPDATA"]) / "HelloWorld_Maryam_Aboumerhi"


def say(message):
    print(message, flush=True)


def run(args, cwd=ROOT, check=True, env=None):
    say("+ " + " ".join(str(part) for part in args))
    result = subprocess.run(
        [str(part) for part in args],
        cwd=str(cwd),
        text=True,
        capture_output=True,
        env=env,
    )
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, end="" if result.stderr.endswith("\n") else "\n")
    if check and result.returncode not in (0, 3010):
        raise SystemExit(result.returncode)
    return result


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def gh_executable():
    found = shutil.which("gh")
    if found:
        return found
    for path in (
        Path(r"C:\Users\User\AppData\Local\Programs\GitHub CLI\gh.exe"),
        Path(r"C:\Program Files\GitHub CLI\gh.exe"),
    ):
        if path.is_file():
            return str(path)
    return None


def git_executable():
    if GIT.is_file():
        return str(GIT)
    found = shutil.which("git")
    if not found:
        raise SystemExit("git was not found.")
    return found


def find_candle():
    found = []
    for root in (Path(r"C:\Program Files (x86)"), Path(r"C:\Program Files")):
        if not root.is_dir():
            continue
        try:
            children = list(root.iterdir())
        except OSError:
            continue
        for child in children:
            if child.is_dir() and "wix" in child.name.lower():
                found.extend(child.rglob("candle.exe"))
    if TOOLS.is_dir():
        found.extend(TOOLS.rglob("candle.exe"))
    found = [path for path in found if path.is_file()]
    if not found:
        return None
    found.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return found[0]


def download_wix():
    TOOLS.mkdir(parents=True, exist_ok=True)
    zip_path = TOOLS / "wix-binaries.zip"
    last_error = None
    for url in WIX_URLS:
        say("Downloading " + url)
        request = urllib.request.Request(url, headers={"User-Agent": "lab11-setup"})
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                zip_path.write_bytes(response.read())
            break
        except Exception as error:
            last_error = error
            say("Download failed: " + str(error))
    else:
        raise SystemExit("Could not download WiX: " + str(last_error))
    dest = TOOLS / "wix"
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(dest)
    candle = find_candle()
    if candle is None:
        raise SystemExit("WiX zip did not contain candle.exe")
    return candle


def compile_windows():
    if not CSC.is_file():
        raise SystemExit("csc.exe was not found at " + str(CSC))
    stage = BUILD / "payload"
    stage.mkdir(parents=True, exist_ok=True)
    exe = stage / "helloworld.exe"
    run([CSC, "/nologo", "/platform:anycpu", "/out:" + str(exe), str(ROOT / "helloworld.cs")])
    for name in ("README.md", "help.txt", "user_guide.txt"):
        shutil.copy2(ROOT / name, stage / name)
    result = run([exe], check=False)
    output = (result.stdout or "").strip()
    write_text(PROOF / "windows-run.txt", output + "\n")
    if output != HELLO:
        raise SystemExit("Windows program printed " + repr(output))
    say("Windows program OK")
    return exe


def build_msi(candle):
    light = candle.with_name("light.exe")
    if not light.is_file():
        raise SystemExit("light.exe is missing next to " + str(candle))
    stage = BUILD / "payload"
    wix_dir = BUILD / "wix"
    wix_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "packaging" / "Product.wxs", wix_dir / "Product.wxs")
    payload = str(stage).replace("\\", "/")
    obj = wix_dir / "helloworld.wixobj"
    msi = ROOT / "helloworld.msi"
    candle_log = run(
        [candle, "Product.wxs", "-dPayloadDir=" + payload, "-o", str(obj), "-nologo"],
        cwd=wix_dir,
        check=False,
    )
    light_args = [light, "-nologo", "-o", str(msi), str(obj)]
    light_log = run(light_args, cwd=wix_dir, check=False)
    if light_log.returncode != 0:
        say("Retrying light.exe with ICE checks suppressed")
        light_log = run(
            light_args + ["-sice:ICE38", "-sice:ICE64", "-sice:ICE91"],
            cwd=wix_dir,
            check=False,
        )
    text = candle_log.stdout + candle_log.stderr + "\n" + light_log.stdout + light_log.stderr
    write_text(PROOF / "wix-build.txt", text)
    if light_log.returncode != 0 or not msi.is_file():
        raise SystemExit("WiX did not produce helloworld.msi")
    say("MSI written to " + str(msi))
    return msi


def msi_properties(msi):
    script = PROOF / "read-msi.ps1"
    write_text(
        script,
        "\n".join(
            [
                "$path = $env:LAB11_MSI",
                "$installer = New-Object -ComObject WindowsInstaller.Installer",
                "$db = $installer.OpenDatabase($path, 0)",
                "$view = $db.OpenView('SELECT `Property`, `Value` FROM `Property`')",
                "$view.Execute() | Out-Null",
                "while ($rec = $view.Fetch()) {",
                "  Write-Output ($rec.StringData(1) + '=' + $rec.StringData(2))",
                "}",
                "",
            ]
        ),
    )
    env = os.environ.copy()
    env["LAB11_MSI"] = str(msi)
    result = run(
        [POWERSHELL, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
        check=False,
        env=env,
    )
    write_text(PROOF / "msi-properties.txt", (result.stdout or "") + (result.stderr or ""))
    say("----- MSI properties -----")
    say(result.stdout or "")


def install_msi(msi):
    log = PROOF / "msi-install.log"
    result = run(
        ["msiexec", "/i", str(msi), "/qn", "/l*v", str(log)],
        check=False,
    )
    exe = INSTALL_DIR / "helloworld.exe"
    for _ in range(20):
        if exe.is_file():
            break
        time.sleep(0.5)
    if not exe.is_file():
        raise SystemExit("MSI install did not place " + str(exe) + " (msiexec " + str(result.returncode) + ")")
    ran = run([exe], check=False)
    write_text(PROOF / "installed-run.txt", (ran.stdout or "") + (ran.stderr or ""))
    if (ran.stdout or "").strip() != HELLO:
        raise SystemExit("Installed program output was " + repr(ran.stdout))
    listing = run(
        [
            POWERSHELL,
            "-NoProfile",
            "-Command",
            "Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*' "
            "| Where-Object { $_.DisplayName -like '*Maryam*' } "
            "| Select-Object DisplayName, DisplayVersion, Publisher, InstallLocation "
            "| Format-List | Out-String",
        ],
        check=False,
    )
    write_text(PROOF / "uninstall-entry.txt", listing.stdout or "")
    say(listing.stdout or "")
    return exe


def capture_window(title, out_path):
    script = r"""
param([string]$Title, [string]$OutPath)
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class WinShot {
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hWnd, out RECT lpRect);
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hWnd);
  public struct RECT { public int Left; public int Top; public int Right; public int Bottom; }
}
"@
$proc = Get-Process | Where-Object { $_.MainWindowTitle -like "*$Title*" } | Select-Object -First 1
if (-not $proc) { exit 2 }
$hwnd = $proc.MainWindowHandle
[void][WinShot]::SetForegroundWindow($hwnd)
Start-Sleep -Milliseconds 500
$rect = New-Object WinShot+RECT
[void][WinShot]::GetWindowRect($hwnd, [ref]$rect)
$w = $rect.Right - $rect.Left
$h = $rect.Bottom - $rect.Top
if ($w -lt 40 -or $h -lt 40) { exit 3 }
$bmp = New-Object System.Drawing.Bitmap $w, $h
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($rect.Left, $rect.Top, 0, 0, (New-Object System.Drawing.Size($w, $h)))
$bmp.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bmp.Dispose()
"""
    ps1 = BUILD / "capture-window.ps1"
    write_text(ps1, script)
    result = run(
        [
            POWERSHELL,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(ps1),
            "-Title",
            title,
            "-OutPath",
            str(out_path),
        ],
        check=False,
    )
    if result.returncode == 0 and out_path.is_file():
        say("Saved " + str(out_path))
        return True
    say("Could not capture window " + title)
    return False


def screenshot_running_app(exe):
    subprocess.Popen(
        ["cmd.exe", "/c", 'title Hello World Maryam Aboumerhi & "' + str(exe) + '" & timeout /t 15 >nul'],
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )
    time.sleep(2)
    capture_window("Hello World Maryam Aboumerhi", PROOF / "hello-world-running.png")


def screenshot_programs():
    subprocess.Popen(["control.exe", "appwiz.cpl"])
    time.sleep(4)
    capture_window("Programs and Features", PROOF / "programs-and-features.png")


def bash_quote(text):
    return "'" + text.replace("'", "'\"'\"'") + "'"


def wsl_bash(script):
    env = os.environ.copy()
    env["WSL_UTF8"] = "1"
    say("+ wsl.exe bash -lc <script>")
    # Send raw LF bytes. text=True on Windows would turn each newline into CRLF,
    # and bash then reads "set -eu" as an invalid option.
    payload = script.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    result = subprocess.run(
        [
            "wsl.exe",
            "-e",
            "bash",
            "-lc",
            "cat > \"$HOME/lab11-run.sh\" && sed -i 's/\\r$//' \"$HOME/lab11-run.sh\" && bash \"$HOME/lab11-run.sh\"",
        ],
        input=payload,
        capture_output=True,
        env=env,
        cwd=str(ROOT),
    )
    result.stdout = result.stdout.decode("utf-8", errors="replace")
    result.stderr = result.stderr.decode("utf-8", errors="replace")
    if result.stdout:
        print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
    if result.stderr:
        print(result.stderr, end="" if result.stderr.endswith("\n") else "\n")
    return result


def to_wsl(path):
    env = os.environ.copy()
    env["WSL_UTF8"] = "1"
    result = run(["wsl.exe", "-e", "wslpath", "-a", str(path)], check=False, env=env)
    line = (result.stdout or "").strip().splitlines()
    if result.returncode != 0 or not line:
        raise SystemExit("wslpath failed for " + str(path) + "\n" + (result.stderr or ""))
    return line[-1].strip()


def build_deb():
    wsl_check = run(["wsl.exe", "-e", "echo", "wsl-ok"], check=False)
    if wsl_check.returncode != 0 or "wsl-ok" not in (wsl_check.stdout or ""):
        detail = (wsl_check.stdout or "") + (wsl_check.stderr or "")
        write_text(PROOF / "deb-build.txt", detail)
        raise SystemExit(
            "WSL is not ready. Install Ubuntu with: wsl --install -d Ubuntu\n" + detail
        )
    src = to_wsl(ROOT)
    script = "\n".join(
        [
            "set -eu",
            "SRC=" + bash_quote(src),
            'STAGE="$HOME/lab11-helloworld-deb"',
            'rm -rf "$STAGE"',
            'mkdir -p "$STAGE/DEBIAN" "$STAGE/usr/local/bin" "$STAGE/usr/share/doc/helloworld"',
            "if ! command -v gcc >/dev/null 2>&1 || ! command -v dpkg-deb >/dev/null 2>&1; then",
            "  if ! command -v apt-get >/dev/null 2>&1; then",
            "    echo 'This WSL distro has no apt-get. Install Ubuntu: wsl --install -d Ubuntu'",
            "    exit 1",
            "  fi",
            "  if ! sudo -n true >/dev/null 2>&1; then",
            "    echo 'gcc or dpkg-deb is missing, and sudo needs a password.'",
            "    echo 'In Ubuntu run: sudo apt-get update && sudo apt-get install -y gcc dpkg-dev'",
            "    exit 1",
            "  fi",
            "  sudo -n apt-get update",
            "  sudo -n apt-get install -y gcc dpkg-dev",
            "fi",
            'gcc -o "$STAGE/usr/local/bin/helloworld" "$SRC/helloworld.c"',
            'chmod 755 "$STAGE/usr/local/bin/helloworld"',
            'cp "$SRC/README.md" "$SRC/help.txt" "$SRC/user_guide.txt" "$STAGE/usr/share/doc/helloworld/"',
            'cp "$SRC/packaging/debian/control" "$STAGE/DEBIAN/control"',
            "sed -i 's/\\r$//' \"$STAGE/DEBIAN/control\"",
            "arch=$(uname -m)",
            "debarch=amd64",
            'if [ "$arch" = "aarch64" ]; then debarch=arm64; fi',
            'sed -i "s/^Architecture: .*/Architecture: ${debarch}/" "$STAGE/DEBIAN/control"',
            'dpkg-deb --build "$STAGE" "$SRC/helloworld.deb"',
            'cp "$STAGE/DEBIAN/control" "$SRC/control"',
            'cp "$STAGE/DEBIAN/control" "$SRC/packaging/debian/control"',
            'echo "===== dpkg-deb -I ====="',
            'dpkg-deb -I "$SRC/helloworld.deb"',
            'echo "===== dpkg-deb -c ====="',
            'dpkg-deb -c "$SRC/helloworld.deb"',
            "if sudo -n true >/dev/null 2>&1; then",
            '  sudo -n dpkg -i "$SRC/helloworld.deb"',
            '  echo "===== dpkg -l ====="',
            "  dpkg -l | grep helloworld || true",
            '  echo "===== run ====="',
            "  /usr/local/bin/helloworld",
            "else",
            '  echo "sudo needs a password; the deb was built but not installed"',
            "fi",
            "",
        ]
    )
    write_text(BUILD / "build-deb.sh", script)
    result = wsl_bash(script)
    text = (result.stdout or "") + (result.stderr or "")
    write_text(PROOF / "deb-build.txt", text)
    deb = ROOT / "helloworld.deb"
    if result.returncode != 0 or not deb.is_file():
        raise SystemExit("DEB build failed")
    say("DEB written to " + str(deb))
    say("----- DEB verification -----")
    say(text)
    try_rpm(src)
    return deb


def try_rpm(src):
    script = "\n".join(
        [
            "set -eu",
            "SRC=" + bash_quote(src),
            "if ! command -v rpmbuild >/dev/null 2>&1; then",
            "  if command -v dnf >/dev/null 2>&1; then sudo -n dnf install -y rpm-build",
            "  elif command -v yum >/dev/null 2>&1; then sudo -n yum install -y rpm-build",
            "  else echo 'rpmbuild is not installed'; exit 0",
            "  fi",
            "fi",
            "if ! command -v rpmbuild >/dev/null 2>&1; then echo 'rpmbuild still missing'; exit 0; fi",
            'rm -rf "$HOME/rpmbuild"',
            'mkdir -p "$HOME/rpmbuild"/{BUILD,RPMS,SOURCES,SPECS,SRPMS}',
            'WORKDIR=$(mktemp -d)',
            'mkdir -p "$WORKDIR/helloworld-1.0"',
            'gcc -o "$WORKDIR/helloworld-1.0/helloworld" "$SRC/helloworld.c"',
            'cp "$SRC/README.md" "$SRC/help.txt" "$SRC/user_guide.txt" "$WORKDIR/helloworld-1.0/"',
            'tar -C "$WORKDIR" -czf "$HOME/rpmbuild/SOURCES/helloworld-1.0.tar.gz" helloworld-1.0',
            'cp "$SRC/packaging/rpm/helloworld.spec" "$HOME/rpmbuild/SPECS/helloworld.spec"',
            'rpmbuild -bb "$HOME/rpmbuild/SPECS/helloworld.spec"',
            'find "$HOME/rpmbuild/RPMS" -name "*.rpm" -exec cp {} "$SRC/" \\;',
            "",
        ]
    )
    write_text(BUILD / "build-rpm.sh", script)
    result = wsl_bash(script)
    write_text(PROOF / "rpm-build.txt", (result.stdout or "") + (result.stderr or ""))
    if result.returncode != 0:
        say("RPM build was skipped or failed. The lab marks RPM as optional.")


def make_source_zip():
    import zipfile as zf

    archive = ROOT / "source.zip"
    names = [
        "helloworld.cs",
        "helloworld.c",
        "README.md",
        "help.txt",
        "user_guide.txt",
        "packaging/Product.wxs",
        "packaging/debian/control",
        "packaging/rpm/helloworld.spec",
    ]
    if archive.exists():
        archive.unlink()
    with zf.ZipFile(archive, "w", compression=zf.ZIP_DEFLATED) as bundle:
        for name in names:
            bundle.write(ROOT / name, name)
    say("Wrote " + str(archive))


def tracked_paths():
    names = [
        ".gitignore",
        "README.md",
        "helloworld.cs",
        "helloworld.c",
        "help.txt",
        "user_guide.txt",
        "setup_lab11.bat",
        "setup_lab11.py",
        "packaging/Product.wxs",
        "packaging/debian/control",
        "packaging/rpm/helloworld.spec",
        "helloworld.msi",
        "helloworld.deb",
        "source.zip",
        "control",
        "github_link.txt",
    ]
    if PROOF.is_dir():
        for path in PROOF.iterdir():
            if path.is_file() and path.name != "programs-and-features.png":
                names.append(str(path.relative_to(ROOT)).replace("\\", "/"))
    for rpm in ROOT.glob("*.rpm"):
        names.append(rpm.name)
    present = [name for name in names if (ROOT / name).exists()]
    required = [
        "helloworld.msi",
        "helloworld.deb",
        "source.zip",
        "control",
        "README.md",
        "helloworld.cs",
        "helloworld.c",
    ]
    missing = [name for name in required if name not in present]
    if missing:
        raise SystemExit("Missing files: " + ", ".join(missing))
    return present


def ensure_commit(git):
    name = run([git, "config", "--get", "user.name"], check=False)
    email = run([git, "config", "--get", "user.email"], check=False)
    if not name.stdout.strip() or not email.stdout.strip():
        raise SystemExit("Git has no user.name or user.email. Set them, then run this script again.")
    if not (ROOT / ".git").exists():
        run([git, "init", "-b", "main"])
    files = tracked_paths()
    run([git, "add", "--"] + files)
    status = run([git, "status", "--porcelain"], check=False)
    if status.stdout.strip():
        run([git, "commit", "-m", "feat: add Hello World MSI and DEB packages"])
    else:
        say("Nothing new to commit.")


def write_links(url):
    text = url.rstrip() + "\n"
    write_text(ROOT / "github_link.txt", text)
    write_text(ROOT / "Lab11-Maryam-Aboumerhi-github.txt", text)
    write_text(DESKTOP / "Lab11-Maryam-Aboumerhi-github.txt", text)


def publish(git):
    gh = gh_executable()
    if not gh:
        raise SystemExit("GitHub CLI is not installed.")
    auth = run([gh, "auth", "status"], check=False)
    if auth.returncode != 0:
        raise SystemExit("GitHub CLI is not logged in. Run: gh auth login")
    who = run([gh, "api", "user", "-q", ".login"])
    owner = who.stdout.strip()
    view = run(
        [gh, "repo", "view", owner + "/" + REPO, "--json", "url", "-q", ".url"],
        check=False,
    )
    if view.returncode != 0:
        created = run(
            [
                gh,
                "repo",
                "create",
                REPO,
                "--public",
                "--source=.",
                "--remote=origin",
                "--push",
                "--description",
                DESCRIPTION,
            ]
        )
        url = ""
        for line in (created.stdout + "\n" + created.stderr).splitlines():
            if "https://github.com/" in line:
                url = line.strip().split()[-1]
        if not url:
            url = "https://github.com/" + owner + "/" + REPO
    else:
        url = view.stdout.strip()
        remotes = run([git, "remote"], check=False)
        if "origin" not in remotes.stdout.split():
            run([git, "remote", "add", "origin", url + ".git"])
        run([git, "push", "-u", "origin", "main"])

    for username in COLLABORATORS:
        invite = run(
            [
                gh,
                "api",
                "--method",
                "PUT",
                "-H",
                "Accept: application/vnd.github+json",
                "/repos/" + owner + "/" + REPO + "/collaborators/" + username,
                "-f",
                "permission=pull",
            ],
            check=False,
        )
        if invite.returncode == 0:
            say("Shared with " + username)
        else:
            say("Could not share with " + username)

    write_links(url)
    run([git, "add", "--", "github_link.txt", "Lab11-Maryam-Aboumerhi-github.txt"])
    status = run([git, "status", "--porcelain"], check=False)
    if status.stdout.strip():
        run([git, "commit", "-m", "docs: add GitHub repository link"])
        run([git, "push", "origin", "main"])
    say("Repo link: " + url)


def main():
    PROOF.mkdir(parents=True, exist_ok=True)
    BUILD.mkdir(parents=True, exist_ok=True)
    leftover = ROOT / "_bintest.txt"
    if leftover.exists():
        leftover.unlink()
    exe = compile_windows()
    candle = find_candle() or download_wix()
    say("Using " + str(candle))
    msi = build_msi(candle)
    msi_properties(msi)
    installed = install_msi(msi)
    say("========== MSI READY ==========")
    say("candle/light produced " + str(msi))
    say("Installed copy: " + str(installed))
    capture_window("Lab 11 Maryam Aboumerhi", PROOF / "msi-build-console.png")
    screenshot_running_app(installed)
    screenshot_programs()
    build_deb()
    say("========== DEB READY ==========")
    say("dpkg-deb output is in proof/deb-build.txt")
    time.sleep(1)
    capture_window("Lab 11 Maryam Aboumerhi", PROOF / "deb-terminal.png")
    make_source_zip()
    git = git_executable()
    ensure_commit(git)
    publish(git)
    say("Done.")
    say("Moodle file: " + str(DESKTOP / "Lab11-Maryam-Aboumerhi-github.txt"))
    say("Programs and Features screenshot (local only): " + str(PROOF / "programs-and-features.png"))


if __name__ == "__main__":
    sys.exit(main() or 0)
