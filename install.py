#!/usr/bin/env python3
"""Puts the fixes for Settlers United, The Settlers III and The Settlers IV into your Wine prefix.

  python3 install.py --prefix PREFIX                  only checks, changes nothing
  python3 install.py --prefix PREFIX --apply          makes the changes, keeps backups
  python3 install.py --prefix PREFIX --restore        undoes everything it did
  python3 install.py --prefix PREFIX --stop           ends all programs of this prefix

PREFIX   the Wine prefix, the folder with drive_c in it. Lutris shows it:
         right-click Settlers United, Configure, Game options, Wine prefix

It finds out by itself what is there: The Settlers III, The Settlers IV, the HD patch. Run it again
when you have installed another game or switched the HD patch on. To choose yourself, add one or more of
         s3       The Settlers III
         s4       The Settlers IV
         s4hd     The Settlers IV with the HD patch (includes s4)
         common   only Settlers United itself. The other three include it

It makes a changed copy of Wine 11.2 and never touches the Wine you have. Lutris then lists the copy
as "wine-11.2-settlers". Choose it for Settlers United, or the fixes do nothing.
It looks for your Wine 11.2 and for a place for the copy in Lutris' folder. Without Lutris, say where:
  --wine FOLDER       the unpacked folder wine-11.2-staging-amd64-wow64
  --new-wine FOLDER   where to put the copy, about 700 MB

Close Settlers United and the games first, then use --stop: Ubisoft Connect keeps running after its
window is closed. --stop ends everything in this prefix at once, so save your game before.
Run it again after switching the HD patch off and on: Settlers United then puts its own file back.
The script says what it repaired.

Exit codes: 0 = everything in place, 1 = something to do, 2 = a problem, see the text
"""
import argparse, fcntl, hashlib, json, os, re, shlex, shutil, struct, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.realpath(__file__))
NAME = "settlers-united-linux"           # folder in the prefix for backups and notes
MARK = "changed-copy-of-wine.txt"        # tells our copy of Wine from others
NEW_WINE = "wine-11.2-settlers"          # its name in the list of Lutris
WINE_NAME = "wine-11.2-staging-amd64-wow64"
WINE_URL = f"https://github.com/Kron4ek/Wine-Builds/releases/download/11.2/{WINE_NAME}.tar.xz"
L32, L64 = "lib/wine/i386-windows/", "lib/wine/x86_64-windows/"
STOCK = {  # files of the one supported Wine, by SHA-256
    "bin/wineserver": "2b681c2174c9cc6d5510905f9739f3adee38a2dd306e1b1677a022333952f702",
    L32 + "wined3d.dll": "1f95f4e84eeafed175bd955018b1164e9dab803cd17e618eecfa9c7d971b106b",
    L32 + "d2d1.dll": "8b8087c3382044c77d9d44e08c8c66be5f7fdb212e7ba4f266d2709d0425c35d",
    L32 + "dwrite.dll": "9c49380bbb9e9c282388635b6fe1c93169f73164e15994da1badb3053020565a",
    L32 + "windowscodecs.dll": "fe07dc2e4dd675adc115ed3b637a3044822b6f4fd9d8ab91883375e55a2b6553",
    L32 + "kernelbase.dll": "25a1dce8daa7c6076f80d2d0e2beeddfecb21d3b50a25ac13b453965766d5008",
    L64 + "kernelbase.dll": "9282832b799e40421359057426a258d6b38d98a8f943b2e78a470eea17c12efc",
}
SHARPDX = ["SharpDX" + n + ".dll" for n in
           ("", ".D3DCompiler", ".Direct2D1", ".Direct3D11", ".Direct3D9", ".DXGI", ".Mathematics", ".MediaFoundation")]
S4_OVERRIDES = r"HKCU\Software\Wine\AppDefaults\S4_Main.exe\DllOverrides"
ALPHA = "{E6CD0116-EEBA-4161-AA85-27DD9FB3A895}"
CLSID = r"HKLM\Software\Classes\Wow6432Node\CLSID" + "\\"
HD_MISSING = ("the HD patch is not there. In Settlers United: gear, Settlers IV, GRAPHICS, HD-Patch, OK. "
              "Then start Settlers IV once, close it, and run this script again.")


class Problem(Exception):
    pass


def lutris_folders():
    """Where Lutris keeps its Wine versions: the normal package and the Flatpak."""
    data = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    folders = (data + "/lutris/runners/wine", os.path.expanduser("~/.var/app/net.lutris.Lutris/data/lutris/runners/wine"))
    return [os.path.realpath(f) for f in folders if os.path.isdir(f)]


def wine_differs(folder):
    """The first file that is not as in the one supported Wine, or None if all are."""
    return next((n for n, want in STOCK.items() if file_sum(os.path.join(folder, n)) != want), None)


def find_wine():
    """An unchanged Wine 11.2 in Lutris' folder, beside this script or in the current folder."""
    for place in (*lutris_folders(), HERE, os.path.dirname(HERE), os.getcwd()):
        for name in sorted(os.listdir(place)) if os.access(place, os.R_OK) else []:
            folder = os.path.join(place, name)
            if os.path.isfile(folder + "/bin/wine") and not wine_differs(folder):
                return folder
    return ""


# ---------------------------------------------------------------- small helpers
def reg_lines(key, name, text):
    """The lines of a .reg file that set a text value or a number (dword:...), or delete it if text is None."""
    quote = lambda t: '"' + t.replace("\\", "\\\\").replace('"', '\\"') + '"'
    value = "-" if text is None else text if re.fullmatch("dword:[0-9a-f]{8}", text) else quote(text)
    root = {"HKCU": "HKEY_CURRENT_USER", "HKLM": "HKEY_LOCAL_MACHINE"}[key[:4]]
    return f"[{root}{key[4:]}]\r\n{quote(name)}={value}\r\n"


def read(path):
    with open(path, "rb") as f:
        return f.read()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def file_sum(path):
    return digest(read(path)) if os.path.isfile(path) else None


def inside(path, folder):
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder + os.sep)


def write(path, data, like=None):
    """Writes beside the target first, then swaps, so that no half file is left behind."""
    fd, tmp = tempfile.mkstemp(prefix=".new-", dir=os.path.dirname(path))
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        if like:
            shutil.copystat(like, tmp)
        else:
            os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def parse_registry(path):
    """{key in lower case: {value name in lower case: text}} from a Wine registry file, reading only."""
    keys, values = {}, None
    unquote = lambda s: re.sub(r"\\(.)", r"\1", s)
    if os.path.isfile(path):
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("["):
                    values = keys.setdefault(unquote(line[1:line.rindex("]")]).lower(), {})
                elif values is not None and (m := re.match(r'"((?:[^"\\]|\\.)*)"=(.*)', line)):
                    text = m[2].strip()
                    values[unquote(m[1]).lower()] = unquote(text[1:-1]) if text.startswith('"') else text
    return keys


# ---------------------------------------------------------------- the prefix
class Setup:
    """The given folders, the notes about earlier changes, and Wine."""

    def __init__(self, a):
        self.prefix = os.path.realpath(os.path.expanduser(a.prefix))
        if os.path.basename(self.prefix) == "drive_c":
            self.prefix = os.path.dirname(self.prefix)
        if not os.path.isfile(self.prefix + "/system.reg") or not os.path.isdir(self.prefix + "/drive_c"):
            raise Problem(f"{a.prefix} is not a Wine prefix: drive_c or system.reg is missing.\n"
                          "In Lutris: right-click Settlers United, Configure, Game options, Wine prefix.")
        self.dir = os.path.join(self.prefix, NAME)
        self.notes_file = os.path.join(self.dir, "notes.json")
        self.notes = {"changes": []}
        if os.path.isfile(self.notes_file):
            self.notes = json.loads(read(self.notes_file))
            for c in self.notes["changes"]:   # kept relative, so that a moved or copied prefix never leads to the old place
                if c["path"].startswith("PREFIX/"):
                    c["path"] = self.prefix + c["path"][len("PREFIX"):]
        wine = a.wine or self.notes.get("wine")
        if not a.wine and (not wine or wine_differs(wine)):
            wine = find_wine() or wine
        self.wine = os.path.realpath(wine) if wine else ""
        new = a.new_wine or self.notes.get("new_wine")
        if not new and self.wine:       # beside the Wine that Lutris has, or else in its first folder
            beside = [os.path.dirname(self.wine)] if os.path.dirname(self.wine) in lutris_folders() else lutris_folders()
            new = os.path.join(beside[0], NEW_WINE) if beside else None
        self.new_wine = os.path.realpath(new) if new else None
        self.files = os.path.realpath(a.files or HERE)
        self.s4_given = a.s4_folder or self.notes.get("s4_given")
        self.allowed = [self.prefix] + [os.path.realpath(p) for p in (self.s4_given, self.new_wine) if p]
        self.queue, self.register = [], False     # registry changes, made together at the end
        self.load_registry()

    def load_registry(self):
        self.registry = {"HKCU": parse_registry(self.prefix + "/user.reg"),
                         "HKLM": parse_registry(self.prefix + "/system.reg")}

    def key(self, key):
        """The values of a key, {} for one that has none, None if there is no such key."""
        root, path = key.lower().split("\\", 1)
        keys = self.registry[root.upper()]  # Wine does not list a key that has only other keys in it
        return keys.get(path, {} if any(k.startswith(path + "\\") for k in keys) else None)

    def change_registry(self):
        """Hands all waiting changes to Wine's own reg program at once."""
        if self.queue:
            file = self.prefix + "/drive_c/settlers-united-linux.reg"
            text = "Windows Registry Editor Version 5.00\r\n\r\n" + "\r\n".join(self.queue) + "\r\n"
            write(file, text.encode("utf-16"))
            try:
                self.run_wine("reg", "import", r"C:\settlers-united-linux.reg")
            finally:
                os.unlink(file)
        if self.register:
            # the 32-bit program and, as in Wine's own setup, the 64-bit folder name, which it translates
            self.run_wine(r"C:\windows\syswow64\regsvr32.exe", "/s", r"C:\windows\system32\windowscodecs.dll", new=True)
        self.queue, self.register = [], False
        self.wait_wine()

    def save(self):
        os.makedirs(self.dir, exist_ok=True)
        self.notes.update(wine=self.wine, new_wine=self.new_wine, s4_given=self.s4_given)
        relative = lambda p: "PREFIX" + p[len(self.prefix):] if p.startswith(self.prefix + "/") else p
        text = {**self.notes, "changes": [{**c, "path": relative(c["path"])} for c in self.notes["changes"]]}
        write(self.notes_file, json.dumps(text, indent=1).encode())

    def note(self, **new):
        """Remembers a change before it is made. An older note keeps what was there first."""
        ident = {k: new[k] for k in ("kind", "path", "name") if k in new}
        for old in self.notes["changes"]:
            if all(old.get(k) == v for k, v in ident.items()):
                old["new"] = new.get("new")
                break
        else:
            self.notes["changes"].append(new)
        self.save()

    def noted(self, kind, path, name=None):
        return next((c for c in self.notes["changes"]
                     if c["kind"] == kind and c["path"] == path and c.get("name") == name), None)

    def running(self):
        """Does a Wine program use this prefix? wineserver holds a lock as long as it runs."""
        s = os.stat(self.prefix)
        lock = f"/tmp/.wine-{os.getuid()}/server-{s.st_dev:x}-{s.st_ino:x}/lock"
        if not os.path.exists(lock):
            return False
        with open(lock, "rb+") as f:
            query = struct.pack("hhqqi4x", fcntl.F_WRLCK, 0, 0, 0, 0)
            return struct.unpack("hhqqi4x", fcntl.fcntl(f, fcntl.F_GETLK, query))[0] != fcntl.F_UNLCK

    def still_runs(self):
        return ("A program still runs in this prefix. Close the game and Settlers United. Ubisoft Connect keeps running\n"
                f"after its window is closed. End all programs of this prefix with:\n"
                f"  python3 install.py --prefix {shlex.quote(self.prefix)} --stop")

    def check_wine(self):
        if not self.wine or not os.path.isfile(self.wine + "/bin/wine"):
            place = next(iter(lutris_folders()), None)
            raise Problem(f"Wine-Staging 11.2 was not found. Download\n{WINE_URL}\n" + (
                f"and unpack it in Lutris' folder for Wine versions:\n{place}\n"
                "Restart Lutris, choose it for Settlers United, start Settlers United once, close it, and run this again."
                if place else "unpack it, and give the folder with --wine FOLDER"))
        if name := wine_differs(self.wine):
            raise Problem(f"{self.wine}\nis not the Wine these files are made for ({name} differs). Leave out --wine and let the\n"
                          f"script look for it, or use the unpacked, unchanged folder {WINE_NAME} from\n{WINE_URL}")
        stamp = self.prefix + "/.update-timestamp"
        stamp = read(stamp).decode().strip() if os.path.isfile(stamp) else ""
        if stamp not in ("disable", str(int(os.stat(self.wine + "/share/wine/wine.inf").st_mtime))):
            raise Problem("This prefix was last used with another version of Wine. Start Settlers United once with this one:\n"
                          f"{self.wine}\nThen close it and run this script again.")

    def run_wine(self, *command, new=False):
        folder = self.new_wine if new else self.wine
        env = {k: v for k, v in os.environ.items() if not k.startswith(("WINE", "DISPLAY", "WAYLAND"))}
        env.update(WINEPREFIX=self.prefix, WINEDEBUG="-all", WINEDLLOVERRIDES="winemenubuilder.exe=d")
        r = subprocess.run([folder + "/bin/wine", *command], env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, errors="replace", timeout=180)
        if r.returncode:
            raise Problem(f"Wine reported an error for: {' '.join(command)}\n{r.stdout.strip()} {r.stderr.strip()}")

    def wait_wine(self):
        """Wine writes the registry files when its last program has ended."""
        env = {**os.environ, "WINEPREFIX": self.prefix}
        try:
            subprocess.run([self.wine + "/bin/wineserver", "-w"], env=env, timeout=120)
        except subprocess.TimeoutExpired:
            raise Problem("Wine did not end in time. Close all programs of this prefix and run the script again.")
        self.load_registry()

    def find(self):
        """Looks for the program files in drive_c, without following links."""
        wanted = {"s4_main.exe": [], "settlers united.exe": [], "s3_united.exe": [], "siedler3r.exe": []}
        for folder, dirs, names in os.walk(self.prefix + "/drive_c"):
            dirs[:] = [d for d in dirs if d.lower() not in ("windows", "updates")]
            for n in names:
                if n.lower() in wanted:
                    wanted[n.lower()].append(folder)
        self.s3 = wanted["siedler3r.exe"] + wanted["s3_united.exe"]
        self.s4 = self.one(self.s4_given, wanted["s4_main.exe"], "--s4-folder")
        self.su = wanted["settlers united.exe"]

    @staticmethod
    def one(given, found, option):
        if given:
            return os.path.realpath(given)
        if len(found) > 1:
            raise Problem(f"Found more than one, choose with {option}:\n" + "\n".join(sorted(found)))
        return found[0] if found else None


def helper(script, folder, action="--check"):
    """Runs s4hd-patch-fix.py: (exit code, its text)."""
    command = [sys.executable, os.path.join(HERE, script), folder] + ([action] if action != "--check" else [])
    r = subprocess.run(command, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


# ---------------------------------------------------------------- kinds of changes
# Each has state() -> "ok" or "to do", or raises Problem, and apply().
class Put:
    """A file of ours, or a copy of a file the reader has."""

    def __init__(self, s, path, get, ours=False):
        """ours: it goes into our copy of Wine. That whole folder comes from this script, so no backup is needed."""
        self.s, self.path, self.get, self.ours = s, path, get, ours

    def state(self):
        if not any(inside(self.path, a) for a in self.s.allowed) or os.path.islink(self.path):
            raise Problem(f"{self.path} leads out of the given folders. Left alone.")
        want = digest(self.get())
        now, note = file_sum(self.path), self.s.noted("file", self.path)
        if now == want:
            return "ok"
        if not self.ours and now not in (None, note and note["new"]):
            raise Problem(f"{self.path}\n  is an unknown file, not from here. Move it away first if you don't need it.")
        return "to do"

    def apply(self):
        data = self.get()
        if self.ours:
            return write(self.path, data)
        backup = None
        if os.path.isfile(self.path) and not self.s.noted("file", self.path):
            os.makedirs(self.s.dir, exist_ok=True)
            backup = f"{len(self.s.notes['changes']):02d}-{os.path.basename(self.path)}"
            shutil.copy2(self.path, os.path.join(self.s.dir, backup))
        self.s.note(kind="file", path=self.path, backup=backup, new=digest(data))
        write(self.path, data)


class Value:
    """One text value or number in the registry."""

    def __init__(self, s, key, name, text):
        self.s, self.key, self.name, self.text = s, key, name, text

    def now(self):
        return (self.s.key(self.key) or {}).get(self.name.lower())

    def state(self):
        return "ok" if self.now() == self.text else "to do"

    def apply(self):
        parts = self.key.split("\\")
        made = [k for k in ("\\".join(parts[:i]) for i in range(2, len(parts) + 1)) if self.s.key(k) is None]
        self.s.note(kind="value", path=self.key, name=self.name, old=self.now(), new=self.text, made=made)
        self.s.queue.append(reg_lines(self.key, self.name, self.text))


class Register:
    """Lets our windowscodecs.dll write its list of formats into the registry."""
    KEYS = [CLSID + ALPHA, CLSID + r"{2B46E70F-CDA7-473E-89F6-DC9630A2390B}\Instance" + "\\" + ALPHA,
            CLSID + r"{1A3F11DC-B514-4B17-8C5F-2154513852F1}\PixelFormats" + "\\" + ALPHA]

    def __init__(self, s):
        self.s = s

    def state(self):
        return "ok" if all(self.s.key(k) is not None for k in self.KEYS) else "to do"

    def apply(self):
        for k in self.KEYS:
            if self.s.key(k) is None:
                self.s.note(kind="key", path=k, new=None)
        self.s.register = True


class Script:
    """A change in a file of somebody else, made by a small script on the reader's own copy."""

    def __init__(self, s, script, folder, file):
        self.s, self.script, self.folder, self.file = s, script, folder, file

    def state(self):
        path = os.path.join(self.folder, self.file)
        if not any(inside(path, a) for a in self.s.allowed):
            raise Problem(f"{path} leads out of the given folders. Left alone.")
        code, text = helper(self.script, self.folder)
        if code == 2:
            raise Problem(text)
        return "ok" if code == 0 else "to do"

    def apply(self):
        had = [f for f in os.listdir(os.path.dirname(os.path.join(self.folder, self.file))) if f.endswith(".orig")]
        self.s.note(kind="script", path=self.folder, name=self.script, new=None, file=self.file, had=had)
        code, text = helper(self.script, self.folder, "--apply")
        if code:
            raise Problem(text)


class CopyWine:
    """A copy of the reader's Wine, so that the original stays unchanged. --restore leaves it: other prefixes may use it."""

    def __init__(self, s):
        self.s = s

    def state(self):
        n = self.s.new_wine
        if not n:
            raise Problem("Lutris was not found, so say where to put the changed copy of Wine (about 700 MB): --new-wine FOLDER")
        if inside(n, self.s.wine) or inside(self.s.wine, n):
            raise Problem("--new-wine must be another folder than --wine")
        if not os.path.lexists(n):
            return "to do"
        if not os.path.isfile(os.path.join(n, MARK)):
            raise Problem(f"{n} exists, but was not made by this script. Choose a new folder.")
        if file_sum(n + "/bin/wineserver") != STOCK["bin/wineserver"]:
            raise Problem(f"{n} is not a copy of the right Wine. Choose a new folder.")
        return "ok"

    def apply(self):
        n = self.s.new_wine
        if not os.path.isdir(os.path.dirname(n)):
            raise Problem(f"The folder {os.path.dirname(n)} does not exist.")
        part = n + ".part"
        if os.path.lexists(part):
            raise Problem(f"A half-finished copy is left over from an interrupted run. Delete it, then run this again:\n"
                          f"  rm -rf {shlex.quote(part)}")
        r = subprocess.run(["cp", "-a", "--reflink=auto", self.s.wine, part], capture_output=True, text=True)
        if r.returncode:
            shutil.rmtree(part, ignore_errors=True)
            raise Problem("Copying Wine failed: " + r.stderr.strip())
        with open(os.path.join(part, MARK), "w") as f:
            f.write(f"Copy of {WINE_NAME} with changed DLLs, made by install.py.\n")
        os.rename(part, n)
        self.s.save()


# ---------------------------------------------------------------- the list of fixes
def own(s, name):
    """A ready-made file, checked against SHA256SUMS unless --files names other ones."""
    path = os.path.join(s.files, name)
    if not os.path.isfile(path):
        raise Problem(f"{path} is missing. Download the whole repository again.")
    data = read(path)
    if s.files == HERE and f"{digest(data)}  {name}" not in read(HERE + "/SHA256SUMS").decode().split("\n"):
        raise Problem(f"{path} is damaged: it does not match SHA256SUMS.")
    return data


def fixes(s):
    """[(name, part, what it is for, function that returns the changes)], in the order they are made"""
    def in_s4(name, source):
        return Put(s, os.path.join(need_s4(), name), lambda: own(s, source))

    def in_wine(name):
        return Put(s, os.path.join(s.new_wine or "", name), lambda: own(s, "dlls/wine/" + name[len("lib/wine/"):]),
                   ours=True)

    def need_s4():
        if not s.s4:
            raise Problem("The Settlers IV was not found in this prefix. Install it first, or give --s4-folder.")
        names = [n for n in os.listdir(s.s4) if n.lower() == "s4_main.exe"] if os.path.isdir(s.s4) else []
        if not names:
            raise Problem(f"There is no S4_Main.exe in {s.s4}. Give the right folder with --s4-folder.")
        data = read(os.path.join(s.s4, names[0]))
        i = data.find(struct.pack("<I", 0xFEEF04BD))  # start of the version information
        version = struct.unpack("<HHHH", data[i + 8:i + 16]) if i >= 0 else None
        if version != (50, 2, 0, 1516):
            raise Problem("This is not version 2.50.1516 of The Settlers IV: History Edition. No other version is known here.")
        return s.s4

    def need_hd():
        if not os.path.isfile(os.path.join(need_s4(), "Plugins", "S4HD-Patch.asi")):
            raise Problem(HD_MISSING)
        return s.s4

    def libraries():
        lib = os.path.join(need_hd(), "Plugins/HDPatch/lib")
        missing = [n for n in SHARPDX if not os.path.isfile(os.path.join(lib, n))]
        if missing:
            raise Problem(f"{lib}\n  lacks {', '.join(missing)}. {HD_MISSING}")
        return [Put(s, os.path.join(s.s4, n), lambda n=n: read(os.path.join(lib, n))) for n in SHARPDX]

    return [
        ("su-launcher", "common", 'games start instead of "A timeout occurred"',
         lambda: [CopyWine(s), in_wine(L32 + "kernelbase.dll"), in_wine(L64 + "kernelbase.dll")]),
        ("su-titlebar", "common", "mouse clicks in Settlers United land where you point",
         lambda: [Value(s, r"HKCU\Software\Wine\AppDefaults\Settlers United.exe\X11 Driver", "Decorated", "N")]),
        ("s3-screens", "s3", "The Settlers III starts with more than one monitor",
         lambda: [Value(s, r"HKCU\Software\Wine\AppDefaults\s3_united.exe\X11 Driver", "EmulateModeset", "Y")]),
        ("s3-zoom", "s3", "no frozen map in The Settlers III (switches zooming off)",
         lambda: [Value(s, r"HKCU\Software\Settlers United\S3\Game", "Zoom", "dword:00000000")]),
        ("s4-scroll", "s4", "no broken terrain while scrolling",
         lambda: [in_s4("wined3d.dll", "dlls/s4-folder/wined3d.dll"),
                  Value(s, S4_OVERRIDES, "wined3d", "native")]),
        ("s4-music", "s4", "no two music tracks at once",
         lambda: [in_s4("S4MusicFix.asi", "plugins/S4MusicFix.asi")]),
        ("hd-libraries", "s4hd", "the HD patch finds its libraries", libraries),
        ("hd-units", "s4hd", "units and buildings are visible",
         lambda: [Script(s, "s4hd-patch-fix.py", need_hd(), "Plugins/S4HD-Patch.asi")]),
        ("hd-drawing", "s4hd", "minimap, masks, highlights and team icons",
         lambda: [in_s4("d2d1.dll", "dlls/s4-folder/d2d1.dll"), Value(s, S4_OVERRIDES, "d2d1", "native")]),
        ("hd-text", "s4hd", "no crash at the start and at the statistics button",
         lambda: [CopyWine(s), in_wine(L32 + "dwrite.dll")]),
        ("hd-masks", "s4hd", "maps start instead of hanging on the map choice",
         lambda: [CopyWine(s), in_wine(L32 + "windowscodecs.dll"), Register(s)]),
        ("hd-terrain", "s4hd", "no black terrain in the first map after a start",
         lambda: [in_s4("S4TerrainRefresh.asi", "plugins/S4TerrainRefresh.asi")]),
    ]


INCLUDES = {"common": ["common"], "s3": ["common", "s3"], "s4": ["common", "s4"], "s4hd": ["common", "s4", "s4hd"]}


def check_or_apply(s, a):
    s.check_wine()
    if s.running():
        if a.apply:
            raise Problem(s.still_runs())
        print("Note: a program runs in this prefix, so what is said about the registry may be out of date.\n")
    s.find()
    print(f"Prefix:        {s.prefix}\nWine 11.2:     {s.wine}\nChanged copy:  {s.new_wine or '-'}\n")
    found = not a.parts and not a.only    # no part given: take what is there. s3 is only registry values, so always
    if found:
        hd = s.s4 and os.path.isfile(os.path.join(s.s4, "Plugins", "S4HD-Patch.asi"))
        a.parts = ["s3"] + (["s4hd"] if hd else ["s4"] if s.s4 else [])
    parts = {p for part in a.parts for p in INCLUDES[part]}
    results = []  # [name, text, word, detail, changes, was it in place before?]
    for name, part, text, changes in fixes(s):
        if a.only and name not in a.only or name in a.skip or not a.only and part not in parts:
            continue
        row = [name, text, "ok", "", changes, name in s.notes.get("done", [])]
        results.append(row)
        try:
            for c in changes():
                if c.state() != "ok":
                    row[2] = "to do"
                    if a.apply:
                        c.apply()
        except (Problem, OSError) as e:
            row[2:4] = "PROBLEM", str(e)
    failed = ""
    if s.queue or s.register:
        try:
            s.change_registry()
        except (Problem, OSError, subprocess.TimeoutExpired) as e:
            failed = str(e)
    for row in results:
        name, text, word, detail, changes, before = row
        if word == "to do" and a.apply:
            try:
                good = all(c.state() == "ok" for c in changes())
                detail = failed or "It was changed, but the check afterwards fails."
            except (Problem, OSError) as e:
                good, detail = False, str(e)
            word = "PROBLEM" if not good else "REPAIRED" if before else "done"
            if good:
                detail = "It was in place before and had been undone since, probably by an update." if before else ""
                s.notes["done"] = sorted({*s.notes.get("done", []), name})
                s.save()
        elif word == "to do" and before:
            detail = "It was in place before and has been undone since, probably by an update."
        row[2] = word
        print(f"{word:>10}  {name}: {text}" + "".join("\n             " + l for l in detail.split("\n") if l))
    todo = sum(row[2] == "to do" for row in results)
    problems = sum(row[2] == "PROBLEM" for row in results)
    if not s.su:
        print("      note  Settlers United is not installed in this prefix yet.")
    if "s3" in a.parts and not s.s3:
        print("      note  The Settlers III was not found in this prefix.")
    if found and not s.s4:
        print("      note  The Settlers IV was not found in this prefix. If you install it later, run this again.")
    elif found and not hd:
        print("      note  The HD patch for The Settlers IV is not there. If you switch it on later, run this again.")
    if "s4hd" in a.parts and not os.path.isdir(s.prefix + "/drive_c/windows/mono/mono-2.0"):
        problems += 1
        print("   PROBLEM  Wine Mono is missing in this prefix. The HD patch cannot start without it.")
    print()
    if problems:
        print("There are problems, see above. Everything marked ok, done or REPAIRED is in place.")
    elif todo:
        print("Nothing was changed. Run the same command with --apply to do it.")
    else:
        print("Everything is in place.")
    if s.new_wine and os.path.isfile(os.path.join(s.new_wine, MARK)):
        if os.path.dirname(s.new_wine) in lutris_folders():
            print("Now choose this Wine in Lutris, if you have not yet: right-click Settlers United, Configure,\n"
                  f"Runner options, Wine version: {os.path.basename(s.new_wine)}. Not in the list? Restart Lutris.")
        else:
            print(f"Always start Settlers United with this Wine: {s.new_wine}")
    return 2 if problems else 1 if todo else 0


def stop(s):
    """Ends all programs of this prefix, and nothing else."""
    if not s.running():
        print("Nothing was running in this prefix.")
        return 0
    server = next((w + "/bin/wineserver" for w in (s.wine, s.new_wine) if w and os.path.isfile(w + "/bin/wineserver")), None)
    if not server:
        s.check_wine()  # explains where to get it
    r = subprocess.run([server, "-k"], env={**os.environ, "WINEPREFIX": s.prefix}, capture_output=True, text=True, timeout=60)
    end = time.time() + 30
    while s.running():
        if time.time() > end:
            raise Problem("Something still runs in this prefix, it did not end within 30 seconds. " + r.stderr.strip())
        time.sleep(0.2)
    print("Done. All programs of this prefix were ended, also Ubisoft Connect if it was still running.")
    return 0


def restore(s):
    if not s.notes["changes"]:
        print("Nothing to undo: this script has changed nothing in this prefix.")
        return 0
    if s.running():
        raise Problem(s.still_runs())
    if any(c["kind"] in ("value", "key") for c in s.notes["changes"]):
        if (not s.wine or wine_differs(s.wine)) and s.new_wine and os.path.isfile(os.path.join(s.new_wine, MARK)):
            s.wine = s.new_wine  # the Wine it was copied from is gone; the copy does it as well
        else:
            s.check_wine()
    made, left = [], 0

    def forget(key):
        """Deletes a whole key, in what we know and then in Wine."""
        path, keys = key.lower()[5:], s.registry[key[:4]]
        for k in [k for k in keys if k == path or k.startswith(path + "\\")]:
            del keys[k]
        s.queue.append("[-" + {"HKCU": "HKEY_CURRENT_USER", "HKLM": "HKEY_LOCAL_MACHINE"}[key[:4]] + key[4:] + "]\r\n")

    for c in reversed(list(s.notes["changes"])):
        path, name = c["path"], c.get("name")
        if c["kind"] == "file":
            now = file_sum(path)
            backup = c["backup"] and os.path.join(s.dir, c["backup"])
            if now == c["new"] and backup:
                write(path, read(backup), like=backup)
                print("put back  ", path)
            elif now == c["new"]:
                os.unlink(path)
                print("removed   ", path)
                log = os.path.splitext(path)[0] + ".log"
                if path.endswith("S4MusicFix.asi") and os.path.isfile(log):
                    os.unlink(log)
            elif now is not None and now != (backup and file_sum(backup)):
                left += 1
                print("left alone", path, "(changed by something else since)")
        elif c["kind"] == "value":
            now = (s.key(path) or {}).get(name.lower())
            if now == c["new"]:
                s.queue.append(reg_lines(path, name, c["old"]))
                values = s.key(path)
                del values[name.lower()]
                if c["old"] is not None:
                    values[name.lower()] = c["old"]
                print("removed   " if c["old"] is None else "put back  ", path, name)
            made += c["made"]
        elif c["kind"] == "key" and s.key(path) is not None:
            forget(path)
            print("removed   ", path)
        elif c["kind"] == "script":
            target = os.path.join(path, c["file"])
            folder = os.path.dirname(target)
            code, text = helper(name, path, "--restore") if os.path.isfile(target) else (0, "")
            if code:
                left += 1
                print("left alone", target, "(replaced by an update since)")
            else:
                print("put back  ", target)
            for f in os.listdir(folder) if os.path.isdir(folder) else []:
                if f.startswith(os.path.basename(target)) and f.endswith(".orig") and f not in c["had"]:
                    os.unlink(os.path.join(folder, f))
    for key in sorted(set(made), key=len, reverse=True):  # keys this script made, if nothing is in them now
        if not s.key(key) and not any(k.startswith(key.lower()[5:] + "\\") for k in s.registry[key[:4]]):
            forget(key)
    if s.queue:
        s.change_registry()
    shutil.rmtree(s.dir)
    print("\nDone. " + ("The files marked \"left alone\" were not touched." if left else "Everything is as it was."))
    if s.new_wine and os.path.isfile(os.path.join(s.new_wine, MARK)):
        print("Now choose your earlier Wine for Settlers United again. If no other prefix uses the changed copy of Wine,\n"
              f"you can delete it: {s.new_wine}")
    return 0


def main():
    names = [f[0] for f in fixes(None)]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                usage=argparse.SUPPRESS)
    p.add_argument("parts", nargs="*", metavar="PART")
    p.add_argument("--prefix")
    p.add_argument("--wine")
    p.add_argument("--new-wine")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--restore", action="store_true")
    p.add_argument("--stop", action="store_true")
    p.add_argument("--s4-folder", help="where The Settlers IV is, if it is not found or not in the prefix")
    p.add_argument("--files", help="use your own files: the folder out from build.sh")
    p.add_argument("--only", action="append", choices=names, help="only this fix, can be repeated")
    p.add_argument("--skip", action="append", choices=names, default=[], help="everything but this fix, can be repeated")
    a = p.parse_args()
    if not a.prefix:
        p.error("say where your Wine prefix is: --prefix FOLDER. In Lutris: right-click Settlers United, Configure, Game options")
    if a.apply + a.restore + a.stop > 1:
        p.error("choose one of --apply, --restore and --stop")
    if unknown := [x for x in a.parts if x not in INCLUDES]:
        p.error(f"unknown part {unknown[0]}, choose from: {', '.join(INCLUDES)}")
    try:
        s = Setup(a)
        return stop(s) if a.stop else restore(s) if a.restore else check_or_apply(s, a)
    except (Problem, OSError, ValueError, subprocess.TimeoutExpired) as e:
        print(f"PROBLEM: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
