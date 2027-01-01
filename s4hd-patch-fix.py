#!/usr/bin/env python3
"""Settlers IV HD patch under Wine: makes units and buildings visible (8 bytes in Plugins/S4HD-Patch.asi).

  s4hd-patch-fix.py "/path/to/thesettlers4"            only checks
  s4hd-patch-fix.py "/path/to/thesettlers4" --apply    changes the file, keeps S4HD-Patch.asi.orig
  s4hd-patch-fix.py "/path/to/thesettlers4" --restore  puts the original back

Settlers United puts its own file back when Settlers IV is started for the first time after the HD patch
was switched off and on, and probably after updates of the HD patch. Then run this again.

Why: S4HD-Manager.dll reads the result of LoadDDS() as 64 bits, but the function returns 32. The upper half (EDX)
is left over from earlier code and isn't 0 under Wine, so success looks like an error. The fix adds "cdq"
before the return, which fills EDX correctly. It uses a free padding byte.

Exit codes: 0 = fixed (or restored), 1 = fix needed, 2 = problem, nothing changed"""
import os, shutil, sys
HEAD, OLD, NEW = bytes.fromhex("ff7510ff750ce8"), bytes.fromhex("83c42c5dc21400cc"), bytes.fromhex("83c42c995dc21400")
def find(data, tail):
    """places where HEAD, 4 address bytes and tail follow each other"""
    hits, i = [], data.find(HEAD)
    while i != -1:
        j = i + len(HEAD) + 4
        if data[j:j + len(tail)] == tail: hits.append(j)
        i = data.find(HEAD, i + 1)
    return hits
def fix(data):
    """the fixed file, or None if this isn't a known original"""
    old = find(data, OLD)
    if len(old) != 1 or find(data, NEW): return None
    return data[:old[0]] + NEW + data[old[0] + len(OLD):]
def read(path):
    with open(path, "rb") as f: return f.read()
def write(path, data):
    with open(path + ".new", "wb") as f: f.write(data)
    shutil.copystat(path, path + ".new"); os.replace(path + ".new", path)
def stop(text): print(text, file=sys.stderr); sys.exit(2)
def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("-") or args[1:] not in ([], ["--apply"], ["--restore"]): stop(__doc__)
    path = os.path.join(args[0], "Plugins", "S4HD-Patch.asi"); backup = path + ".orig"
    if not os.path.isfile(path): stop("not found: " + path + "\nIs the HD patch switched on, and was Settlers IV started once since?")
    data = read(path); fixed = len(find(data, NEW)) == 1 and not find(data, OLD)
    if args[1:] == ["--restore"]:
        if fix(data): print("this is the original already"); return
        if not fixed or not os.path.isfile(backup) or fix(read(backup)) != data: stop("no matching original at " + backup + ", nothing was changed")
        shutil.copy2(backup, path); print("original restored"); return
    if fixed: print("already fixed"); return
    new = fix(data)
    if not new: stop("this version of the HD patch is unknown, nothing was changed")
    if args[1:] != ["--apply"]: print("not fixed yet, run again with --apply"); sys.exit(1)
    shutil.copy2(path, backup); write(path, new); print("fixed. Backup: " + backup)
try: main()
except OSError as e: stop(str(e))
