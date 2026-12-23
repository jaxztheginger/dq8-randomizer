# Dragon Quest VIII Randomizer

Makes a randomized copy of **Dragon Quest VIII: Journey of the Cursed King** for PlayStation 2 (US version, SLUS-21207). New gear, loot, shops, monsters, drops, and bosses, with a simple window and no setup beyond the installer. Your original game is only read, never changed.

![The randomizer window](packaging/images/window.png)

> **No game files are included.** You need your own US copy of the game as a plain `.iso` file. Please do not ask for one here.

## Install

Download the installer for your system from the [latest release](../../releases/latest).

**Windows**
1. Run `DQ8-Randomizer-Setup-Windows.exe`.
2. Windows may say "Windows protected your PC", because the installer is not signed. Click **More info**, then **Run anyway**.
3. Pick a folder and click **Install**. You get Start menu and desktop shortcuts.

**Linux** (64-bit Intel or AMD)
1. Allow the file to run: right-click it, then Properties > Permissions, and allow it to run as a program.
2. Double-click it, or run `sh DQ8-Randomizer-Setup-Linux.run` in a terminal.
3. Pick a folder and click **Install**. You get a shortcut in your applications menu.

Each randomized game takes about 4.5 GB, so pick a drive with room.

## Use

1. Click **Choose...** and select your Dragon Quest VIII `.iso`.
2. Pick a style:
   - **Full Balance**: everything is swapped for something of similar worth.
   - **Peak Randomization**: anything can be anywhere, with enemies scaled to where you meet them.
   - **Utter Chaos**: brand new loot, shops that sell anything, and wild monster strength.
3. Fine-tune it in the tabs, if you like.
4. Click **Randomize!**
5. Open the new `.iso` in [PCSX2](https://pcsx2.net) like any other PS2 game, and start a **New Game** to get your new starting gear.

Games are saved in `Randomized Games` in the install folder, unless you choose another place. A list of everything that moved is saved in `Spoiler Lists`.

**Freeing up space:** tick **Delete my older randomized games when the new one is ready** to keep only the newest, or use **Delete all randomized games...** to remove them all. Both look only in the default folder and your chosen save folder, and only delete games this program made. Your original and all other files are left alone. To keep a favorite, rename it or move it somewhere else.

To play the same game as a friend, use the same seed, the same settings, and the same version of the randomizer.

## What gets randomized

| Part | What happens |
|---|---|
| Starting gear | Weapons, armor, shields, and helmets for all four characters. Cursed gear and a resale limit are optional. |
| Loot | Chests, pots, and field items. Keys, orbs, and story items stay put. |
| Shops | What is for sale. Each shelf keeps its original price. |
| Monsters | Which monsters live where, scaled to the area. Metal slimes and mimics are optional. |
| Drops | What wild monsters drop. |
| Bosses | Bosses trade places and are scaled to that point in the story. Key items still drop. |

Some fights always stay as they were, because changing them could break the game: the tutorial, one cutscene fight, the final battles, the dragon trials, the monster arena, and a few special monster teams. Areas and load zones are not randomized.

## How it works

The program copies your `.iso` and changes only the game's data tables in the copy: gear, treasure, shops, monsters, encounters, and boss fights. It also makes two small changes to the game's code, so that shop prices belong to the shelf and the victory message names the boss you really beat. Afterwards it reads every change back to check it. Boss fights keep their place in the story, so winning one always moves the story on, whoever you fought.

## Known limits

This is an early version. Every randomized story fight has been started and won in testing, but nobody has played a randomized game from start to finish yet.

- Scenes before a boss fight still show the original boss.
- Not checked in play yet: sea battles, metal slimes and mimics in the wild, and picking up randomized loot.
- Games have been tested in PCSX2, not on a real PlayStation 2.
- The Windows version was tested through a compatibility layer on Linux, not yet on a Windows PC.

**Found a problem?** [Open an issue](../../issues) with your seed, the style or settings you used, where you were, and what happened. The first line of the spoiler list has the seed and settings.

## Uninstall

Use Windows' installed apps list, or `Uninstall.sh` in the install folder on Linux. Your randomized games and spoiler lists are kept.

## For developers

It is plain Python with no extra packages: `dq8rando.py` is the randomizer, `dq8rando_gui.py` is the window. Run `python3 dq8rando.py --help` for the command line. [packaging/BUILDING.txt](packaging/BUILDING.txt) covers building the installers.

## Credits

This is a fan project, not affiliated with Square Enix or Level-5. Dragon Quest is a trademark of Square Enix. Built with [Python](https://www.python.org), [PyInstaller](https://pyinstaller.org), and [NSIS](https://nsis.sourceforge.io).
