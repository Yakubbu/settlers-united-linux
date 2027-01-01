# The Settlers III and IV on Linux with Settlers United

How to play The Settlers III and IV: History Edition in single player on Linux, through the launcher [Settlers United](https://settlers-united.com). You download ready-made files, and one script puts them in place.

Short names used here:

- **S3**, **S4**: The Settlers III and IV, History Edition (the versions sold by Ubisoft)
- **SU**: Settlers United
- **HD patch**: optional sharper graphics for S4, switched on in SU
- **Wine**: runs Windows programs on Linux
- **Lutris**: manages games and Wine versions
- **Wine prefix**: the folder that holds the Windows programs and games. Here it is `~/Games/settlers-united`

Every step is for everyone, unless it is marked **[S3]** or **[S4]**. **⚠ update** marks steps that a future update may break. Button names are the English ones.

## What you can expect

| | Works? | Tested in single player |
|---|---|---|
| S3 | yes, but without zooming | about 10 minutes, saving, loading, sound |
| S4 with the HD patch | yes | about half an hour, saving, loading, sound |
| S4 without the HD patch | yes | a few minutes by me, 10 minutes with saving, loading and sound in an automatic test |
| Multiplayer | **not tested** | - |

Tested on 31 December 2026 and 1 January 2027, on **one** computer with two monitors: CachyOS with KDE Plasma, Ryzen 7 9800X3D, Radeon RX 9070 XT, Wine-Staging 11.2, SU 0.9.273, S3 build 454, S4 2.50.1516, HD patch 0.16.1. Other graphics cards and distributions may work too, but nobody has checked.

The fixes and this guide were made with the help of AI. Use them at your own risk. I don't promise updates. How each fix works and how to build everything yourself is in [FILES.md](FILES.md).

## What you need

- S3 and/or S4 History Edition in your Ubisoft account
- a Discord account, because SU logs in with it
- about 16 GB of free space for both games
- about an hour, mostly waiting for downloads

**Tried before?** Close the games and Ubisoft Connect of that attempt first. This guide uses a new folder, `~/Games/settlers-united`. If you already have a folder with that name, rename it. You download the games again.

## 1. Install Lutris

Maybe you have it already: on CachyOS it comes with the gaming packages. Run this command in a terminal anyway, on CachyOS or Arch. It skips what is already there and adds only what is missing.

```
sudo pacman -S --needed lutris vulkan-icd-loader lib32-vulkan-icd-loader unzip python
```

You also need the Vulkan driver of your graphics card. It is usually there already. Check it with the command for your card. Only if it says "was not found", install it.

| Card | Check | Install, if it is missing |
|---|---|---|
| AMD | `pacman -Q vulkan-radeon` | `sudo pacman -S vulkan-radeon` |
| Intel | `pacman -Q vulkan-intel` | `sudo pacman -S vulkan-intel` |
| NVIDIA | `pacman -Q nvidia-utils` | follow your distribution's guide for NVIDIA drivers, because the right package depends on the card |

Plain Arch only: if `lib32-vulkan-icd-loader` is not found, switch on the [multilib repository](https://wiki.archlinux.org/title/Official_repositories#multilib) first.

Other distributions: install Lutris 0.5.23 or newer as a normal package (not as a Flatpak), `unzip`, Python 3.8 or newer, your card's Vulkan driver, and the Vulkan loader, both its 64-bit and its 32-bit package.

Start Lutris once, wait until the downloads shown on the left are finished, and close it.

## 2. Download four files

1. **The files of this guide:** at the top of this page, click the button **Code**, then **Download ZIP**.
2. **Wine-Staging 11.2:** [wine-11.2-staging-amd64-wow64.tar.xz](https://github.com/Kron4ek/Wine-Builds/releases/download/11.2/wine-11.2-staging-amd64-wow64.tar.xz). Take exactly this one, because the fixes are built for it. I also tried the newer 11.23: S4 with the HD patch doesn't start there. The "amd64" in the name means any normal 64-bit PC, Intel processors and NVIDIA cards included.
3. **Ubisoft Connect:** [UbisoftConnectInstaller.exe](https://static3.cdn.ubi.com/orbit/launcher_installer/UbisoftConnectInstaller.exe)
4. **Settlers United:** [Settlers-United.exe](https://files.settlers-united.com/Settlers-United.exe)

These commands make two folders and unpack files 1 and 2. If your download folder isn't `~/Downloads`, change that name in the commands.

```
mkdir -p ~/Games ~/.local/share/lutris/runners/wine
tar -xf ~/Downloads/wine-11.2-staging-amd64-wow64.tar.xz -C ~/.local/share/lutris/runners/wine
unzip ~/Downloads/settlers-united-linux-main.zip -d ~/Games
```

You now have `~/Games/settlers-united-linux-main`, the files of this guide. The games will go into another folder, `~/Games/settlers-united`.

## 3. Make an entry in Lutris

1. Start Lutris. Click **+** at the top left, then **Add locally installed game**.
2. Tab **Game info**: as name type `Settlers United`, as **Runner** choose **Wine**.
3. Tab **Game options**. Type these two. Lutris warns that the file doesn't exist. That is right for now.
   - Executable: `~/Games/settlers-united/drive_c/Program Files/Settlers United/Settlers United.exe`
   - Wine prefix: `~/Games/settlers-united`
4. Tab **Runner options**, Wine version: choose **wine-11.2-staging-amd64-wow64**. Don't skip this. If it isn't in the list, click **Save**, restart Lutris, right-click the entry, **Configure**, and choose it now.
5. If you use **MangoHud**: you can leave it on, but it covers a corner of SU. To switch it off for this entry only: tab **System options**, **FPS counter (MangoHud)**.
6. **Save**.

## 4. Install Ubisoft Connect and the games

1. In Lutris, click the entry **Settlers United** once. At the bottom, open the small menu beside the **Wine** symbol and choose **Run EXE inside Wine prefix**. Go to your download folder and pick `UbisoftConnectInstaller.exe`.
2. If a window offers to install **Wine Mono**, click **Install**. It may be hidden behind Lutris. If no such window appears, that is fine too.
3. Go through the installer: **OK**, **I Accept**, **Install**, **Next**, **Finish**. Don't change the folder.
4. Ubisoft Connect opens by itself. Log in and keep **Keep me logged in** ticked.
5. Install S3 and/or S4 from your library, into the folder it suggests. Wait until it says **Download completed**.
6. Click **Play** once for each game. Ubisoft Connect then finishes the installation ("Installing ... Config"). Both games first show a window with settings. Choose your language there and confirm.

   This is only to finish the installation. **The game may flash and close by itself. That is fine.** If it opens, close it again. From step 7 on you start the games through SU.

## 5. Put the fixes in place ⚠ update

1. The next command closes Ubisoft Connect and the games at once, **without saving**. It is needed because Ubisoft Connect keeps running after you close its window.

   ```
   python3 ~/Games/settlers-united-linux-main/install.py --prefix ~/Games/settlers-united --stop
   ```

   It ends with "Done." Lutris stays open.

2. This one puts the fixes in place. It finds out by itself which games you have.

   ```
   python3 ~/Games/settlers-united-linux-main/install.py --prefix ~/Games/settlers-united --apply
   ```

   It must say **Everything is in place.** If not, it names what is missing. Lines that start with "note" are only for your information.

3. The script has made a second Wine named **wine-11.2-settlers**. Close Lutris and start it again. Right-click **Settlers United**, **Configure**, tab **Runner options**, Wine version: **wine-11.2-settlers**, **Save**. Keep this one, even if Lutris offers a newer Wine.

If you install the other game later, do steps 5.1 and 5.2 again.

## 6. Install Settlers United

1. **Run EXE inside Wine prefix** again, as in step 4.1, this time with `Settlers-United.exe`. The installer asks nothing and takes one to two minutes. Near the end it seems to stand still for about a minute.
2. SU opens by itself. Click **LOGIN WITH DISCORD** in the middle. Your browser opens. Allow the login there and go back to SU. Without this login no game starts.

From now on: start Lutris, **Settlers United**, **Play**.

**The list in SU shows other people's online games. A click on one joins it.** To play alone, there are two ways, and both work:

- The small **arrow beside NEW GAME** starts the game with its own menu. Steps 7 and 8 use this one.
- **NEW GAME** opens a window where you choose the game and the mode. **Multiplayer** is already selected there, so choose **Singleplayer**.

## 7. Play S3 [S3]

In SU, click the small **arrow beside NEW GAME**, then **Launch Settlers III**. The game's own menu opens, and from there everything is as usual: tutorial, campaigns, single maps.

The mouse wheel doesn't zoom. That is on purpose, see [Known problems](#known-problems).

## 8. Play S4 [S4] ⚠ update

**You don't want the HD patch?** Before the first launch, click the **gear** at the top right of SU, then **Settlers IV**, tab **GRAPHICS**, untick **HD-Patch (Open Beta)**, **OK**. Then launch S4 as in step 8.1 and play. Skip steps 8.2 and 8.3.

**With the HD patch:** SU switches it on by itself. It needs a few more fixes, and they can only go in once the patch is there. So the first launch is only for installing it.

1. Click the small **arrow beside NEW GAME**, then **Launch Settlers IV**. A small window named *The Settlers HD* shows how the patch is installed. Wait until it is gone. S4 may then look wrong, stand still or close by itself. That is fine this time.
2. Leave Lutris open and run the two commands from steps 5.1 and 5.2 again. The first one closes S4, SU and Ubisoft Connect at once, without saving. The second one puts the remaining fixes in place.

   ```
   python3 ~/Games/settlers-united-linux-main/install.py --prefix ~/Games/settlers-united --stop
   python3 ~/Games/settlers-united-linux-main/install.py --prefix ~/Games/settlers-united --apply
   ```

   It must say **Everything is in place.** If a note says that the HD patch is not there, launch S4 once more and repeat this step.
3. Click **Play** in Lutris and launch S4 again. From the game's own menu on, everything is as usual.

**Are units and buildings invisible?** SU has put its own file back. That happens when you switch the HD patch off and on, and may happen after an update of it. Do step 8.2 again.

## After an update

- **SU** updates itself. That shouldn't undo the fixes for SU, because no file of the launcher is changed. An update of S4 or the HD patch may undo others.
- If something stops working, do steps 5.1 and 5.2 again. The script says what it repaired.
- If Ubisoft updates S4 to another version than 2.50.1516, the script refuses it, because the fixes were made for this version.

## If something goes wrong

| What you see | What helps |
|---|---|
| "A timeout occurred, please try again" | In Lutris, choose **wine-11.2-settlers** (step 5.3) |
| S3 flickers once and is gone | Do steps 5.1 and 5.2 again. This happens with more than one monitor when the fixes are missing |
| SU has no title bar of its own, clicks land too low | Do steps 5.1 and 5.2 again. The folder after `--prefix` must be the *Wine prefix* of the entry in Lutris |
| The script says that a program still runs | Run it with `--stop` (step 5.1). If it still says so, restart the computer and run only the command from step 5.2 |
| "The update of the user data failed, please log in (again)" | Click **LOGIN WITH DISCORD** in SU (step 6.2) |
| Ubisoft Connect asks for your login again | Log in again. A copy of the folder needs its own login, and using two copies can log you out in both |

**Undo the fixes:** run `--stop` (step 5.1), then this. It works at once, without `--apply`. Afterwards choose **wine-11.2-staging-amd64-wow64** in Lutris again.

```
python3 ~/Games/settlers-united-linux-main/install.py --prefix ~/Games/settlers-united --restore
```

**Remove everything:** if you want to keep your saved games, first copy these two folders from `~/Games/settlers-united` to another place:

- S3: `drive_c/Program Files (x86)/Ubisoft/Ubisoft Game Launcher/games/thesettlers3/Save`
- S4: `drive_c/users/YOUR NAME/Documents/TheSettlers4/Save`

Then remove the entry in Lutris and delete these folders:

- `~/Games/settlers-united`, with the games **and your saved games**
- `~/Games/settlers-united-linux-main`
- `wine-11.2-settlers` and `wine-11.2-staging-amd64-wow64` in `~/.local/share/lutris/runners/wine`, if no other entry in Lutris uses them

## Known problems

**S3**
- **You can't zoom.** This is a workaround, not a repair: zooming in freezes the map, so the script switches zooming off. If you want it back, add `--skip s3-zoom` to the `--apply` command and switch on **Zoom** in SU's settings for S3. When the map freezes, zoom out completely and it moves again.
- The map doesn't scroll at the bottom edge of the screen. Use the **Down arrow key**.
- When you drag a frame around units over the black, unexplored area, its lines stay there until you scroll.
- The splash of jumping fish is very loud. Windows players report that too.
- The spoken mission briefings are in German, even if you play in English or French. The cause is in SU's version of the game, not in Linux: it always opens the German files, although Ubisoft's game also brings English and French ones.

**S4**
- After a fight, the battle music goes on for two to three seconds. That is part of the game.
- Without the HD patch, a few labels in the menus are cut off.
- With the HD patch, the small camera window in the side panel can draw part of the map below its frame.
- With the HD patch, building names are in English, whatever language you play in, and the picture sometimes stands still for about a second, mostly after zooming in.

**SU and Ubisoft Connect**
- After you close a game, SU's window can stay black. Click in its top bar once.
- Ubisoft Connect stays open after a game. Rarely its window is black and can't be closed. The `--stop` command from step 5.1 ends it.

## Not covered

- Multiplayer and everything else online
- Whole campaigns and long sessions
- Other distributions, graphics cards and tools such as Heroic, Bottles or the Steam Deck
- Lutris as a Flatpak: the script may not notice programs that run inside it
- SU's old launcher from before 14 December 2026
- Macs: see [settlers-united-mac](https://github.com/enra64/settlers-united-mac), a separate project for S3

## Thanks

To the makers of Settlers United and the HD patch, to the Wine developers, to Kron4ek for the Wine builds, to Locus, whose comparison of AMD and NVIDIA cards helped to find the cause of the broken terrain in S4, and to barninator, whose Mac guide had the tip to switch off zooming in S3.

This repository holds no files of Ubisoft, Settlers United or the HD patch, and is not connected to any of them.
