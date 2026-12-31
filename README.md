# Dragon Quest VIII Randomizer

Makes a randomized copy of **Dragon Quest VIII: Journey of the Cursed King** for PlayStation 2 (US version, SLUS-21207). New gear, loot, shops, monsters, bosses, skills, and more, all the way to towns full of the wrong people, with a simple window and no setup beyond the installer. Your original game is only read, never changed.

![The randomizer window](packaging/images/window.png)

> **No game files are included.** You need your own US copy of the game as a plain `.iso` file. Please do not ask for one here.

## What it looks like

### Utter Chaos: who are these people?

| | |
|---|---|
| ![The Pope behind the bar of the monster arena, with a pigeon on the floor](packaging/images/shot-pope.jpg) | ![A huge winged dragon standing in the street of Argonia](packaging/images/shot-dragon.jpg) |
| **The Pope tends bar** at the monster arena. The pigeon on the right is one of Morrie's girls, and yes, she still talks. | **An ordinary citizen of Argonia**, out for a walk. |
| ![A big horned sheep standing guard at a door](packaging/images/shot-sheep.jpg) | ![A big green blob in a town square](packaging/images/shot-blob.jpg) |
| **The night guard** at the manor in Alexandria is a sheep. | **A local**, minding its own business. |

### The final battle, with a surprise guest

| | |
|---|---|
| ![Captain Crow fighting the party on the back of the great bird](packaging/images/shot-crow.jpg) | ![Empyrea fighting the party on the back of the great bird](packaging/images/shot-empyrea.jpg) |
| **Captain Crow** came all this way for the finale... | ...and here it is **Empyrea**. The game insists that this is Rhapthorne. |

### Everything else

All from one game (Peak Randomization, seed 20261222, made with an early version, so the same seed gives something else today):

| | |
|---|---|
| ![Item screen showing a level 1 Hero with a Liquid Metal Sword](packaging/images/shot-gear.jpg) | ![Hero doing 62 damage to a slime](packaging/images/shot-damage.jpg) |
| **Random starting gear.** A level 1 Hero with a Liquid Metal Sword... | ...so the first slime in the game takes 62 damage. It had about 6 HP. |
| ![The first weapon shop selling a Dragon Slayer for 270 gold](packaging/images/shot-shop.jpg) | ![Candy cats, sileni and hawk men facing the party](packaging/images/shot-wild.jpg) |
| **Random shops.** The first weapon shop has a Dragon Slayer for 270 gold, and it is a downgrade. | **Random monsters**, scaled to where you meet them. These replace the slimes, candy cats and bunicorns around the first town. |
| ![A sea dragon attacking Yangus](packaging/images/shot-boss1.jpg) | ![Marcello facing a level 1 party](packaging/images/shot-boss2.jpg) |
| **Random bosses.** A sea dragon takes the hammerhood's early boss fight... | ...and Marcello stands in for Geyzer. |

The monster, boss, and final battle pictures were set up with test tools that jump straight to a fight, so the background and party level are not what you would see in a normal playthrough. The sharper graphics come from [PCSX2](https://pcsx2.net) upscaling and a fan-made HD texture pack by HuffleScuf and 1vierock, which are not part of the randomizer.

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
   - **Utter Chaos**: brand new loot, shops that sell anything, wild monster strength, and a world that makes no sense: doors lead to other towns, dragons stand in for villagers, and the music is all over the place.
   - **Good Luck**: Utter Chaos with the brakes cut. No gear, no scaling, and roads that lead anywhere. [Read this first](#good-luck).
3. Fine-tune it in the tabs, if you like. Everything can be switched off on its own. Tick **Skip the opening cutscene** to [start in the clearing](#skipping-the-opening-cutscene).
4. Click **Randomize!**
5. Open the new `.iso` in [PCSX2](https://pcsx2.net) like any other PS2 game, and start a **New Game** to get your new starting gear.

Games are saved in `Randomized Games` in the install folder, unless you choose another place. They add up quickly, so see [Deleting old randomized games](#deleting-old-randomized-games). A list of everything that moved is saved in `Spoiler Lists`.

To play the same game as a friend, use the same seed, the same settings, and the same version of the randomizer.

## Good Luck

The challenge style. Everything from Utter Chaos, plus:

- **No starting gear.** Everyone shows up with empty hands.
- **No scaling.** Monsters and bosses are as strong as they were born, wherever they turn up. Run away. A lot.
- **Every way leads somewhere else.** Town gates, cave mouths, and roads between regions are shuffled. You may have to cross a dungeon to reach the next town, come out in a town whose story has not started yet, and then walk all the way back. Every way works in both directions.
- **Key items are hidden in treasure chests** all over the world: the Templar's Ring, the Venus' Tear, the Magic Mirror, the Stone Sword, and the Magic Key. The characters don't know that, and still talk as if they had just handed you the original.
- **Heroes trade weapon types.** Each hero can use three kinds of weapons, and has the skill trees for exactly those three. What armor, shields, and helmets they can wear is random too.
- **Heroes trade how their stats grow.** Yangus may turn out to be the wise one.
- **Random prices** for shops and inns, and next to nothing is guaranteed to be on sale. Not even healing.
- **Random experience and gold**, from a quarter to four times the usual.

What keeps it possible to finish: every key can be reached before you need it, and every place the story sends you to can be reached with what you have by then. Three mercies make sure that it can start: about half of the monster kinds around the first town are weak enough to beat, the first two bosses are never stronger than Dhoulmagus, and the two outdoor shops in Farebury always have at least one weapon for your Hero and one for Yangus. Whether you can afford them is another matter. After that, you are on your own. The final battle is still about as hard as the original one.

Stuck? The spoiler list shows where every road leads and where the keys are.

## Skipping the opening cutscene

Tick **Skip the opening cutscene** (off by default) and a new game goes straight from naming your Hero to the clearing, with you in control. The story picks up as usual from there: talk to Yangus, fight the slimes, and ride into Farebury. The screen may stay black for several seconds while the clearing loads, which is normal.

It does not change what a seed gives you, so you and a friend can play the same seed whether or not you both skip it. These games have `(no intro)` in their file name. On the command line, add `--skip-intro`.

## Deleting old randomized games

Each randomized game takes about 4.2 GB, so they add up quickly. There are two ways to clear them out, both just above the **Randomize!** button:

- **Delete my older randomized games when the new one is ready** (checkbox, off by default). Each time you make a game, the older ones are deleted, but only after the new one is finished. If you cancel or something goes wrong, nothing is deleted. You need room for the new game before the old ones go.
- **Delete all randomized games...** (button). Shows a list of what it found and how much space you will get back, and asks before deleting anything.

Deleted games do not go to the trash or Recycle Bin. You can make the same game again with its seed and settings, which are on the first line of its spoiler list. Spoiler lists are never deleted.

### Where it looks

Only in these two folders, and not in any folders inside them:

1. The default folder: `Randomized Games`, in the folder where you installed the randomizer.
2. The folder currently shown next to **Save games in**.

### What it looks for

A file is only deleted if **both** of these are true:

1. **It still has the name the randomizer gave it**, such as `Dragon Quest VIII - Peak Randomization 123456.iso`. The style can be Full Balance, Peak Randomization, Utter Chaos, Good Luck, or Custom, followed by the seed.
2. **Its contents are a changed copy of Dragon Quest VIII.** The program checks inside the file, not just the name.

Your original game, your other games, and all other files are left alone.

### Keeping a game you like

**Rename it or move it to another folder**, and the delete options will not touch it. Adding a word to the name is enough: `Dragon Quest VIII - Peak Randomization 123456 KEEP.iso`.

### Games it will miss

The same rule works the other way around: **the randomizer cannot find games you have renamed or moved, so they keep taking up space until you delete them yourself.** This includes:

- Games you renamed, even slightly.
- Games you moved to another folder or drive, or into a folder inside your save folder.
- Games in a folder you used before. If you change **Save games in**, the old folder is no longer checked. To clear it out, choose that folder again and click **Delete all randomized games...**

If you are low on space, look for leftover `.iso` files of about 4.2 GB in those places. Be careful not to delete your original game, which is the same size.

## What gets randomized

| Part | What happens |
|---|---|
| Starting gear | Weapons, armor, shields, and helmets for all four characters. A resale limit is optional, and so is cursed gear, which only Utter Chaos and Good Luck switch on. Good Luck takes all of it away instead. |
| Loot | Chests, pots, and field items. Empty pots, barrels, cabinets, and bags trade places with full ones, so there are as many as before, just not the same ones. Orbs and story items stay put. Five key items can be hidden in chests, always within reach before you need them. |
| Shops | What is for sale. Each shelf keeps its original price, or gets a random one. Healing items and other basics can stay in stock. |
| Prizes | Casino prizes and mini medal rewards. |
| Alchemy | What comes out of the alchemy pot. |
| Inns | What a night costs. |
| Skills and spells | Which skill trees hold which abilities, and who learns which spell at which level. |
| Weapon types | Which three kinds of weapons each hero can use, with the skill trees to match, and what armor they can wear. |
| Growth | Heroes trade how their stats grow. |
| Monsters | Which monsters live where, scaled to the area. Metal slimes, mimics, and rare "danger monsters" are optional. |
| Infamous monsters | The named monsters you see walking around on the map trade places. |
| Monster moves | Monsters learn each other's spells, breaths, dances, and special moves, as far as their bodies can act them out. |
| Drops | What wild monsters drop. |
| Experience and gold | What each kind of monster gives you. |
| Bosses | Bosses trade places and are scaled to that point in the story. Key items still drop. Optionally, some bring a twin, each about half as strong. |
| The final battle | Someone else fights both rounds of the finale, with the final boss's strength. In Peak Randomization it is another boss, in Utter Chaos and Good Luck it can be anyone, even a slime. The game still introduces them as Rhapthorne, and there is no shield: don't pray to the sceptre, just hit them. |
| Monster arena | The rival teams get new members. Each rank stays as hard as it was. |
| Townsfolk | What people look like: other people, or anyone at all, monsters included. They keep their words and their shops. |
| Doors | What is behind the doors of houses, shops, inns, and wells. The people inside come along with the room, so an inn is still an inn, and every door leads back to where you came from. |
| Roads | Where town gates, dungeon entrances, and roads between regions lead. |
| Giants and dwarves | How big people and monsters are drawn. |
| Colours | Monsters get new colours. Off in every style, because recoloured monsters lose HD textures. |
| Music | Songs trade places. |

Townsfolk, doors, sizes, and music are only switched on in Utter Chaos and Good Luck, along with the inns, skills, spells, and monster moves. Roads, key items, weapon types, growth, shop prices, and random experience are only switched on in Good Luck. The new colours have to be switched on by hand. If you play with an HD texture pack, recoloured monsters show their original, less sharp textures.

Some fights always stay as they were, because changing them could break the game: the tutorial, one cutscene fight, the dragon trials, and a few special monster teams. Rooms that the story needs stay behind their own doors, and so do churches, castles, towers, and dungeons.

### Difficulty

Random gear can make you far too strong or far too weak for the monsters you meet. The **difficulty** slider answers that: monsters and bosses are adjusted to the gear, shops, and loot of your seed, at every stage of the story.

- **5** (Full Balance and Peak Randomization) aims to feel like the original game. It was tuned by simulating a very large number of battles with both.
- **6** (Utter Chaos) is a bit harder. Higher numbers get mean, and lower ones are relaxed.
- **0** (Good Luck) switches the adjustment off, so you get whatever the dice give you.

**The start can feel a little off.** Depending on the gear you roll, regular monsters may seem too easy at first, with the odd critical hit that really hurts. That is normal, and it catches up as you play. Bosses and infamous monsters are where the real challenge is, so don't let the easy fights fool you.

## How it works

The program copies your `.iso` and changes only the game's data tables in the copy: gear, treasure, shops, monsters, encounters, and boss fights, and more, depending on what you switch on. If you skip the opening cutscene, it shortens that scene's script. It also makes a few small changes to the game's code: shop prices belong to the shelf, the victory message names the boss you really beat, and people behind a door from another town bring their own lines along. Afterwards it reads every change back to check it. Boss fights keep their place in the story, so winning one always moves the story on, whoever you fought.

## Known limits

This is an early version. Every randomized story fight has been started and won in testing, but nobody has played a randomized game from start to finish yet.

- Good Luck is brand new. Its roads and keys are checked by a program for every game it makes, but nobody has played it to the end.
- Scenes before a boss fight still show the original boss.
- Sea battles, the monster arena, and the final battle were tried in a number of games, but not with every possible monster.
- Difficulty is mostly based on simulated battles. If a fight feels unfair or far too easy, please say so.
- Games have been tested in PCSX2, not on a real PlayStation 2.
- The Windows version was tested through a compatibility layer on Linux, not yet on a Windows PC.

**Found a problem?** [Open an issue](../../issues) with your seed, the style or settings you used, where you were, and what happened. The first line of the spoiler list has the seed and settings.

## Uninstall

Use Windows' installed apps list, or `Uninstall.sh` in the install folder on Linux. Your randomized games and spoiler lists are kept. To free that space too, [delete the games](#deleting-old-randomized-games) before you uninstall.

## For developers

It is plain Python with no extra packages: `dq8rando.py` is the randomizer, `dq8rando_gui.py` is the window. Run `python3 dq8rando.py --help` for the command line. [packaging/BUILDING.txt](packaging/BUILDING.txt) covers building the installers.

## Credits

This is a fan project, not affiliated with Square Enix or Level-5. Dragon Quest is a trademark of Square Enix. Built with [Python](https://www.python.org), [PyInstaller](https://pyinstaller.org), and [NSIS](https://nsis.sourceforge.io).
