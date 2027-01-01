# What is in this repository

S3, S4 = The Settlers III, The Settlers IV (History Edition). SU = the launcher Settlers United. HD patch = SU's optional sharper graphics for S4.

| File or folder | What it is |
|---|---|
| `install.py` | puts the fixes in place, checks them, or takes them out again |
| `s4hd-patch-fix.py` | changes one file of the HD patch, on your own copy. `install.py` runs it, it also works alone |
| `dlls/` | ready-made parts of Wine with our changes |
| `plugins/` | two small plugins for S4, with their source beside them |
| `patches/` | our changes to Wine, as source |
| `build.sh` | builds everything in `dlls/` and `plugins/` from source |
| `SHA256SUMS` | checksums. Check with `sha256sum -c SHA256SUMS` |
| `LICENSE` | the license of everything here, the same as Wine's: LGPL 2.1 or later |
| `NOTICE` | notices of the libraries inside the DLLs |

These fixes were written with the help of AI. They come as they are: no updates are promised. Please don't send the patches to the Wine project, which does not accept AI-written code.

There is no file from Ubisoft, Settlers United or the author of the HD patch here. Where such a file has to change, a script does it on your copy.

## The one Wine these files are made for

Wine-Staging 11.2, the portable build by Kron4ek: [wine-11.2-staging-amd64-wow64.tar.xz](https://github.com/Kron4ek/Wine-Builds/releases/download/11.2/wine-11.2-staging-amd64-wow64.tar.xz)

SHA-256 `edd598a710b3738bd0183bbb393b26d91179a0d0d421b51dd9df001aa7b1eeb9`

The DLLs are parts of this Wine, and parts of different Wine versions are not made to work together. Whether they would work in another build or version was not tried, so `install.py` refuses any other one. If you want another version, build the DLLs from its source with our patches.

If you use Lutris, unpack it into `~/.local/share/lutris/runners/wine/` and restart Lutris. Start any program once with it before you run `install.py`, so that the prefix exists.

## install.py

It needs Python 3.8 or newer and nothing else.

`PREFIX` in the commands is the folder with `drive_c` in it. Lutris shows it: right-click SU, *Configure*, *Game options*, *Wine prefix*. If there are spaces in it, put quotes around it.

Save your game first. This command closes all programs of this prefix without saving, and only of this one. It is needed because Ubisoft Connect keeps running after its window is closed.

```
python3 install.py --prefix PREFIX --stop
```

Then put the fixes in place:

```
python3 install.py --prefix PREFIX --apply
```

It finds out by itself whether S4 and the HD patch are there. To choose yourself, name one or more parts before `--apply`: `s3`, `s4`, `s4hd` (includes `s4`) or `common` (only SU).

The script makes a changed copy of Wine 11.2, named `wine-11.2-settlers`, and puts it into Lutris' folder. The Wine you have is not changed. **Then choose `wine-11.2-settlers` for SU** (*Configure*, *Runner options*, *Wine version*), or the games don't start.

Good to know:

- Without `--apply` it only looks and says what it would do.
- SU switches the HD patch on by itself and installs it at the first launch of S4. Only then are the files there that the script works on, so run it again after that launch.
- Run it again when you have installed another game.
- **Run it again after switching the HD patch off and on.** SU then puts its own `S4HD-Patch.asi` back without a message, and units and buildings are invisible again. The script says what it repaired.
- An update of SU does not undo the fix for the launcher, because no file of SU is changed.
- `python3 install.py --prefix PREFIX --restore` undoes everything in your prefix. Then choose your earlier Wine again. The copy of Wine stays, because another prefix may use it. You can delete it yourself.
- Backups and notes are in the folder `settlers-united-linux` in your prefix. Don't delete it, or `--restore` has nothing to work with.
- Without Lutris, add `--wine FOLDER` (the unpacked Wine) and `--new-wine FOLDER` (where to put the copy, about 700 MB). The script remembers both.
- `--skip NAME` leaves one fix out, `--only NAME` takes only that one. The names are in the table below.
- It works only on the folders named above, and it refuses files it doesn't know.

## The fixes

"May break": SU = an SU update can undo it or make it useless. Wine = made for the Wine named above, not tried with others.

| Name | Part | Cures | How | May break |
|---|---|---|---|---|
| `su-launcher` | all | "A timeout occurred, please try again" when a game starts | `kernelbase.dll`, 32 and 64 bit, in the copy of Wine (patch 12) | Wine |
| `su-titlebar` | all | mouse clicks in SU land about 20 pixels too low | registry: `Decorated`=`N` for `Settlers United.exe` | no longer needed on Wine 11.23 |
| `s3-screens` | `s3` | S3 flickers once and is gone, with more than one monitor | registry, only for `s3_united.exe`: `EmulateModeset`=`Y`. Wine then only imitates the change of resolution that S3 asks for. Without it, Wine 11.2 makes a request that the X server refuses (`BadMatch`, `RRSetScreenSize`), which ends the game | seen on KDE Plasma with Wayland, not tried elsewhere |
| `s3-zoom` | `s3` | S3's map freezes when you zoom in | a workaround, the cause is not repaired: registry, switches off SU's setting `Zoom` for S3, so you can't zoom any more. To keep zooming, add `--skip s3-zoom` | SU |
| `s4-scroll` | `s4`, `s4hd` | S4 without HD: wrong or broken terrain when you scroll with the arrow keys | `wined3d.dll` in the S4 folder (patch 01); registry, only for `S4_Main.exe`: `wined3d`=`native` | Wine |
| `s4-music` | `s4`, `s4hd` | two music tracks at once, or the wrong one | `S4MusicFix.asi` in the S4 folder | S4 version |
| `hd-libraries` | `s4hd` | S4 ends right after the start: a library is not found | copies eight `SharpDX*.dll` from your `Plugins/HDPatch/lib` into the S4 folder | SU |
| `hd-units` | `s4hd` | units and buildings are invisible | `s4hd-patch-fix.py` changes 8 bytes in `Plugins/S4HD-Patch.asi` | SU |
| `hd-drawing` | `s4hd` | S4 ends at the start, when the minimap is made; missing highlights and team icons | `d2d1.dll` in the S4 folder (patches 02 to 05); registry: `d2d1`=`native` for `S4_Main.exe` | Wine |
| `hd-text` | `s4hd` | crashes at the start and at the statistics button; labels too high; ragged text in briefings | `dwrite.dll` in the copy of Wine (patches 07, 08, 09 and 11) | Wine |
| `hd-masks` | `s4hd` | S4 hangs when you choose a map, with endless errors in the log | `windowscodecs.dll` in the copy of Wine (patch 06), registered once in the prefix | Wine |
| `hd-terrain` | `s4hd` | black ground for some seconds in the first map after each start | `S4TerrainRefresh.asi` in the S4 folder | S4 version |

**How they were checked:** each fix was left out once as a whole, with SU 0.9.273 and Wine 11.2, and its main fault came back. The smaller faults in the rows `hd-drawing` and `hd-text` (highlights, team icons, statistics button, label position, ragged text) were seen and cured in November 2026 and not provoked again one by one. The two `s3` fixes were checked on 1 January 2027: `s3-screens` with one and two screens, `s3-zoom` by measuring whether the map still moves after turning the mouse wheel. The exception is `s4-music`: this fault can't be provoked at will. It stays in because the fault was gone with it in longer play in November 2026. The two to three seconds of battle music after a fight are part of the game, and the plugin leaves them as they are.

What `su-launcher` does: SU asks Windows for a security label called "Untrusted" for the channel between launcher and game, Wine 11.2 does not know this label, and our `kernelbase.dll` adds it.

Our plugins lie in the S4 folder and not in `Plugins/`, because SU deletes plugins it doesn't know from there. Both check that S4 is version 2.50.1516 and otherwise do nothing. `S4MusicFix.asi` writes what it does to `S4MusicFix.log` in the S4 folder.

`wined3d.dll` and `d2d1.dll` lack the mark that Wine puts into its own DLLs. With it, Wine would ignore them in a game folder. The other DLLs belong to Wine itself, so they go into a copy of Wine.

## Build it yourself

```
./build.sh /path/to/a/new/folder
```

The script names the programs it needs and stops if one is missing. The path must not contain spaces. It takes a minute or a few, downloads about 45 MB and uses about 1 GB. It checks the downloads, applies the patches, builds only the DLLs in `dlls/` and the plugins, and compares the result with `SHA256SUMS`. It installs nothing.

With the same versions of the compiler and flex as in `dlls/COMPILER`, the files come out identical. With other versions they differ, but come from the same source. To use your own:

```
python3 install.py --prefix PREFIX --files /path/to/a/new/folder/out s4 --apply
```

To leave a patch out, move it out of `patches/` before building. Any single one can be left out, except that 09 needs 07 and 08. There is no patch 10: it turned out not to be needed.

## Source and license

- The DLLs are built from [Wine 11.2](https://dl.winehq.org/wine/source/11.x/wine-11.2.tar.xz) with all changes of [Wine-Staging 11.2](https://github.com/wine-staging/wine-staging/releases/tag/v11.2) and the patches here. `build.sh` has the exact addresses and checksums. Both source archives are also attached to the release on this page's **Releases**. Wine and Wine-Staging are under the LGPL 2.1 or later.
- Everything of ours has the same license: the patches, the DLLs, the two plugins, `install.py`, `s4hd-patch-fix.py` and `build.sh`. The changes were made between October 2026 and January 2027 by Yakubbu, with the help of AI.
- `windowscodecs.dll` contains libjpeg, libtiff, libpng and zlib, and `wined3d.dll` contains vkd3d, all from the Wine source. This software is based in part on the work of the Independent JPEG Group. Their notices are in [NOTICE](NOTICE).
- Wine-Staging matters for `wined3d.dll`, `windowscodecs.dll` and `kernelbase.dll`: it changes them, and the Wine above contains these changes. It changes nothing in `d2d1.dll` and `dwrite.dll`.

## Not included, and why

| What | Why |
|---|---|
| A replacement for `sc.exe` against the "VPN module" error of the old launcher | not needed: with SU 0.9.273 on Wine 11.2 the error did not come back without it |
| Switching off `winegstreamer`, an override for `ddraw` | not needed on Wine 11.2, no fault came back without them |
| The font Selawik as a replacement for Segoe UI in the HD patch | only changes the look, everything is readable without it |
| A script that changes `Settlers United.exe` | replaced by `su-launcher`, which survives updates of SU |
| A bigger terrain buffer for the HD patch | tried, did not help |
| Changed files of SU, Ubisoft or the HD patch | not ours to share |

