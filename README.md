# Demon's Souls (PS5) cheat table for KytyPS5 and etaHEN

A cheat table for **Demon's Souls** (the 2020 PS5 remake), **PPSA01341 version 1.07** (`01.007.000`), in the
etaHEN JSON format that the [KytyPS5](https://github.com/chenxiao07/KytyPS5) emulator loads.

Most cheats switch on Bluepoint's own developer switches, which are still in the retail game (no damage,
no death, one-hit kill, no stamina use, freeze everything), only for the player. The rest are small edits
to the code that spends MP, items, durability and souls, or to the burden limits, weapon buff timers and
world tendency. Two cheats also use a small edit to the game's event scripts (KytyPS5 only, see below).

## Cheats

| Cheat | What it does |
|---|---|
| God mode (no damage) | You take no damage. Instant-death events (pits, ledge grabs) still kill you. |
| No death (HP never drops below 1) | You take damage, but a lethal hit leaves you at 1 HP. |
| One-hit kill | Your hits deal 999,999 damage, bosses included. |
| Infinite stamina | Attacks, rolls and sprinting cost no stamina. Blocking a hit still does. |
| Infinite MP | Spells and miracles cost no MP. |
| Infinite items and ammo | A stack you use (or pick up, drop or move) refills to its maximum: 99, arrows and bolts 999. |
| Infinite durability | Weapons and armour never wear down. |
| No soul loss on death | You keep your souls when you die. Your bloodstain still appears. |
| Souls x2 / x5 / x10 | More souls per kill. Stacks with the Ring of Avarice. **Turn on only one.** |
| Near-infinite item burden | Max item burden 10000 + 2 × Vitality: pick up everything. Weights are unchanged. |
| No equipment weight limit | Max equip burden 10000 + Endurance: always a fast roll. |
| Freeze enemies | Every character except you stops moving, NPCs and bosses too. Turn it off to talk to NPCs or trigger events. |
| Respawn at the boss fog | Like a Stake of Marika: die in a boss fight and you come back at that boss's fog instead of the archstone. **Needs the script edit below.** |
| Weapon buffs last 5 minutes | Curse Weapon, Light Weapon, Enchant Weapon, Pine Resin, Black Pine Resin and Sticky White Slime last 300 seconds (normally 60, Black Pine Resin 30). Curse Weapon drains your HP the whole time. |
| Give all weapons and armour at the Nexus | Each time you load into the Nexus, you get every weapon (at +0) and every armour piece you don't already carry, the Digital Deluxe Reaper Scythe, Ritual Blade and Hoplite Shield included. Turn on Near-infinite item burden too. **Needs the script edit below.** |
| World 1–5: Pure White / Pure Black | One pair for each world. That world's tendency goes to pure white or pure black the next time you load into the Nexus or travel by archstone, and stays that way after you turn the cheat off. Your character tendency doesn't change. **Only one of the pair per world.** |

### Respawn at the boss fog

Once you go through a boss's fog, dying in that fight brings you back right in front of the fog instead of at
the archstone. The level still reloads as normal, so the boss and the enemies reset: you get up at the
archstone, and a moment later you're moved to the fog. It covers all 16 boss fogs in the five worlds. For Old
King Allant, whose fog is at the top of a long lift, the lift is brought up first and you're put on it.
Travelling by archstone, or quitting and continuing, clears the checkpoint. So does dying after being put back
but before going through the fog again, so a bad spot can never trap you in a loop.

**KytyPS5 (PC) only.** This one (and the item giver below) needs two parts:

1. **The cheat** turns on an unused developer switch (`cp11_characters_playerNoHit`; nothing in the game
   reads it).
2. **A small edit to the game's event scripts**, which are plain-text Lua packed in each world's
   `.luabnd` archive in the game folder. The edit reads that switch and does nothing while the cheat is off.
   You need [Python 3](https://www.python.org/downloads/). Close the game, then run
   `python tools/fog_checkpoint.py "C:\path\to\the\game folder"` (the folder with `eboot.bin`). Remove it
   again with `--undo`. It adds one line to each of the 16 boss areas' scripts and the checkpoint code to
   `global_event.lua`, in the 7 archives and their loose copies, and keeps the originals as `.orig`. It checks
   every insertion point first and writes nothing if your files don't match 1.07. If you ran an older
   version, close the game and run the new one the same way: it rebuilds everything from the `.orig` copies.

### Give all weapons and armour at the Nexus

Uses the same script edit as the boss fog respawn (run `tools/fog_checkpoint.py` 1.3.0 or newer once), and the
cheat turns on a second unused switch (`cp11_characters_allNoArrowConsume`). Turn on **Near-infinite item
burden** as well, because the game refuses any item that would take you over the item burden limit. Then load
into the Nexus (travel there by archstone, or quit and continue while you're there): about 3 seconds later
every weapon at +0 and every armour piece you don't carry is added, 96 weapons and 102 armour pieces in all.
Arrows, bolts and the hair and test rows are left out. It only checks what you carry, so items you keep with
Stockpile Thomas can come a second time. Turn the cheat off once you have everything.

### World tendency

Ten cheats, a Pure White and a Pure Black one for each of the five worlds, so each world can be set on its own.
The game applies world tendency when you load into the Nexus and after archstone travel, so go through the
Nexus once after turning one on. The new value is saved and stays after you turn the cheat off. Offline only,
like the rest of the table (online, the server sets world tendency).

**Status:** all 27 cheats match the 1.07 eboot (`tools/verify_eboot.py`). KytyPS5 applies the 14 original
ones all together, and each one also lands in the right place when it's the only cheat on. **New in 1.3.0 and
not tried in game yet:** the Infinite MP fix, the world tendency cheats and the item giver. They're worked out
from the game's own code (see `docs/how-it-works.md`); if one doesn't work for you, please say so on Nexus or
open an issue. **Respawn at the boss fog**
was played in game on 2026-12-03 at Flamelurker (World 2-2): you come back at the fog, and the room and its sound
load. Old King Allant (World 1-4) was played on 2026-12-12 with 1.2.1: you come back on his lift, by the fog
(1.1.0 and 1.2.0 dropped you down the lift shaft there, again after every death). The other 14 bosses run the
same code but haven't each been tried. Stonefang's level streaming is handled
(see `docs/how-it-works.md`); other worlds stream their areas differently. If a boss room comes up dark or silent
after you're put back, please open an issue and say which boss.

**Weapon buffs last 5 minutes** was tested in game on KytyPS5 on 2026-12-09: Curse Weapon and Pine Resin both
start at 300 seconds, and Curse Weapon's effect and HP drain ran for the full 5 minutes and then stopped. The other
four buffs go through the same code but haven't each been tried. As in the normal game, you can't put another buff on
your weapon until the current one runs out.

Every patch carries enough unchanged neighbouring bytes (8 or more) to occur only once in the eboot.
KytyPS5 finds the game by searching for the first enabled cheat's original bytes, so a bare two-byte
patch such as `75 14` could otherwise land somewhere else when it's used alone.

## Using it with KytyPS5

Also on [Nexus Mods](https://www.nexusmods.com/demonssouls/mods/198), and discussed in
[KytyPS5 discussion #359](https://github.com/chenxiao07/KytyPS5/discussions/359).

1. Download [`cheats/PPSA01341_01.007.000.json`](cheats/PPSA01341_01.007.000.json).
2. Save it as `_Patches\PPSA01341.json` in the KytyPS5 folder (the one with `KytyLauncher.exe`); create
   the `_Patches` folder if it isn't there.
3. In the launcher's **Game** page, tick **Cheats**, click **Select...** and tick the cheats you want.
   All of them start off. You can also set `"enabled": true` in the file yourself.
4. Start the game. The log (`logs\*.out.log`) has a `Successfully applied cheat: <name>` line for each one.
5. For **Respawn at the boss fog** and **Give all weapons and armour at the Nexus**, also run
   `tools/fog_checkpoint.py` once (see above).

Cheats are applied when the game starts, so restart it after changing them. KytyPS5 checks every cheat's
original bytes first: on a different game version it stops with
`cheat file does not match the loaded game` instead of patching the wrong place.

## With Regaliant (the native PC port)

[Regaliant](https://github.com/SulphurS16/Regaliant) runs the same 1.07 executable natively. Official
Regaliant releases can't load cheat files yet. I've written the support and posted it on
[Regaliant issue #9](https://github.com/SulphurS16/Regaliant/issues/9) (branch
[labanmne/Regaliant `cheat-files`](https://github.com/labanmne/Regaliant/tree/cheat-files)).

With a Regaliant build that includes it, save the file as `PPSA01341.json` in Regaliant's settings folder,
in a `cheats` folder: `%APPDATA%\Regaliant\cheats` (or `user\cheats` in a portable copy). Set the cheats you
want to `"enabled": true` in a text editor. Regaliant has no cheat picker. In a test with every cheat of the
1.0.0 table on, 13 applied, and Souls x5 / x10 were left out as they should be (only one multiplier at a time). The script
edit for "Respawn at the boss fog" and the item giver changes the game folder, which Regaliant reads too (not a `.zar` archive),
but it hasn't been tried there.

## On a PS5 (etaHEN)

The file is in the same format as the [etaHEN PS5_Cheats](https://github.com/etaHEN/PS5_Cheats) files, so it
should work there like any other JSON cheat, but it hasn't been tried on a console yet. Only use it with
version 1.07 of PPSA01341. "Respawn at the boss fog" and "Give all weapons and armour at the Nexus" do nothing
on a console, because they need the edited event scripts.

## Check that it matches your game

```
python tools/verify_eboot.py "C:\path\to\the\game\eboot.bin"
```

It reads your `eboot.bin` and compares each cheat's original bytes. "All cheats match" means the table
was made for your exact build. Nothing is written.

## Other versions and regions

Only the EU release (PPSA01341) 1.07 has been checked. The US release (PPSA01342) may well use the same
eboot, but nobody has compared them yet: run `verify_eboot.py` on it first. To port the table to another
version, see [docs/how-it-works.md](docs/how-it-works.md): it lists every function, switch and offset, and
`tools/build_table.py` regenerates the file from an eboot. Pull requests welcome.

## Other Demon's Souls cheats

As of 2026-11-19, these exist for the remake (worth a look if this table doesn't have what you want):

- **Yharnam**: a 9-cheat table for 1.07 in etaHEN's `.mc4` format, for PPSA01340, PPSA01341 and PPSA01342
  (in the [HEN-Cheats-Collection](https://github.com/TeeKay87/HEN-Cheats-Collection)). Its durability, MP and
  souls patches sit in the same functions as this table's, which is a useful cross-check. Two of its
  cheats need its "Master Code" first, which KytyPS5's loader doesn't support as-is.
- **[JShipps/Demons-Souls-PPSA01341-Cheats](https://github.com/JShipps/Demons-Souls-PPSA01341-Cheats)**: a
  2-cheat KytyPS5 file for 1.07 (Untouchable, Infinite Stamina).
- **KytyPS5 discussion [#171](https://github.com/chenxiao07/KytyPS5/discussions/171)**: a 9-cheat KytyPS5 file
  for EU 1.07 ported from 1.05, mostly untested according to its author.
- **Cissa90's Cheat Engine table** for KytyPS5 on
  [FearLess Revolution](https://fearlessrevolution.com/viewtopic.php?t=41223): live memory editing (HP,
  stamina, world tendency, item burden).
- **[sekhnat/des-save-editor](https://github.com/sekhnat/des-save-editor)**: edits save files (souls, stats,
  items, world tendency), so it works with any game version.
- hejran7, Celogamez and Super Death made tables for 1.00 and 1.04; Yharnam's 1.05 table has KytyPS5 ports.

## Notes

- Use cheats offline only.
- No game files are included: the table only holds offsets and a few bytes of original code for checking,
  and `fog_checkpoint.py` edits your own copy of the scripts (it holds only the lines it adds and a few
  short anchor patterns).

## Changes

- **1.3.0 (2026-12-14):** **Infinite MP** fixed: the old patch only covered the per-shot cost of one spell, so
  most spells still used MP; now no spell or miracle costs MP. New cheats, asked for on Nexus: **World 1–5 Pure
  White / Pure Black** (10 cheats) and **Give all weapons and armour at the Nexus**. Replace your
  `PPSA01341.json`, and run the new `tools/fog_checkpoint.py` once more for the item giver.
- **1.2.1 (2026-12-12):** "Respawn at the boss fog" fixed for Old King Allant (his fog is at the top of a lift
  that the game puts back at the bottom on every reload), and a bad spot can no longer cause a death loop.
  Run the new `tools/fog_checkpoint.py` once more. The cheat file is unchanged.
- **1.2.0 (2026-12-09):** new cheat "Weapon buffs last 5 minutes".
- **1.1.0 (2026-12-03):** new cheat "Respawn at the boss fog", with `tools/fog_checkpoint.py` for its script
  edit (KytyPS5).
- **1.0.0 (2026-11-19):** first release, 14 cheats.

## Credits

- Reverse engineering and table: labanmne, with Claude (Anthropic).
- hejran7's 1.04 cheat file (etaHEN PS5_Cheats) patched the same inventory and durability code, which
  helped confirm those two.
- [KytyPS5](https://github.com/chenxiao07/KytyPS5) by chenxiao07.

Not affiliated with Sony Interactive Entertainment, Bluepoint Games or FromSoftware.

## License

MIT, see [LICENSE](LICENSE).
