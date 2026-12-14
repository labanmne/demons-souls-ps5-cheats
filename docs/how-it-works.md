# How the cheats work

Notes for anyone porting this table to another version or region, or adding cheats. All addresses are
virtual addresses in `eboot.bin` of **PPSA01341 1.07** (`01.007.000`). The text segment starts at vaddr 0,
so the `offset` in the cheat file is the vaddr (KytyPS5 logs `matched eboot.bin with source base 0x0`).
The eboot is a fake-signed SELF: `tools/unself.py` turns it into a plain ELF (file offset = vaddr + 0x4000
for text and rodata). An x86-64 disassembler such as `objdump -D -b binary -m i386:x86-64` does the rest.

## The developer switches

Bluepoint left its debug tweakables in the retail build. They are registered at startup by name, with a
byte or float in `.data` as storage, for example:

| Name | Storage | Read by gameplay at |
|---|---|---|
| `cp11_characters_playerNoDamage` | `0x27cbd50` | `0x32d689` (damage apply) |
| `cp11_characters_playerNoDead` | `0x27cbc60` | `0x32d7af` (damage apply), and 3 more |
| `cp11_characters_playerExterminate` | `0x27cbb70` | `0x32d588` (damage calc) |
| `cp11_characters_playerNoStaminaConsume` | `0x27cbf30` | `0x331a68` (stamina consume) |
| `cp11_characters_allNoUpdate` | `0x27cc890` | `0x34c855` (character update) |
| `cp11_gameRules_maxItemBurdenBase` (70.0) | `0x2724718` | `0x300f9a`, `0x301049` |
| `cp11_gameRules_maxItemBurdenCoefficient` (2.0) | `0x272471c` | same functions |
| `cp11_gameRules_maxEquipBurdenBase` (29.0) | `0x2724710` | `0x301109`, `0x3011b9` |

Others exist but are not read by gameplay code in 1.07 (only by the debug menu): `playerNoHit`,
`playerNoManaConsume`, `allNoManaConsume`, `allNoArrowConsume`, `allNoAttack`, `allNoMove`, `allNoHit`.
The registration code is at `0x355700`–`0x356360` and `0x305400`–`0x305a40`; each call passes the name
string, the tweakable object (`rdi`) and the storage (`rdx`).

Every gameplay check has the same shape: `lea rax,[flag]; cmp byte [rax],1; jne skip; call [vtbl+0x120]`
(`+0x120` is "is this character the local player"). Turning the `jne` into two NOPs makes the check behave
as if the switch were on, and only for the player, which is how most of the table works.

## Character data

The character instance (`ChrIns`) used by the damage and stamina code:

| Offset | Field |
|---|---|
| `+0x710` | HP |
| `+0x718` | max HP |
| `+0x71c` | MP |
| `+0x720` | max MP |
| `+0x724` | stamina |
| `+0x728` | max stamina |
| `+0x7d8` | debug flags (dword): bit 5 No Dead, bit 6 No Damage, bit 7 No Hit, bit 8 No Attack, bit 9 No Move, bit 10 No Stamina Consume, bit 11 No MP Consume, bit 15 No Update |

`SetHP` is `0x325890`, `SetMP` is `0x3259e0`. The player's game data is `[[0x27e6948]+0x10]`: souls at
`+0x80` (capped at 999,999,999), total souls earned at `+0x88`.

## Each cheat

Addresses below are the patched instruction itself; the cheat file starts each patch a few bytes earlier
so its original bytes are unique.

| Cheat | Where | Original | Patch |
|---|---|---|---|
| God mode | `0x32d693`, damage apply `0x32d630` | `jne` past the playerNoDamage check | NOP |
| No death | `0x32d7a4`, `0x32d7b9` | `je` (debug gate from `0x8469c0`) and `jne` past the playerNoDead check | NOP both; a lethal hit then calls `SetHP(1)` |
| One-hit kill | `0x32d592`, damage calc `0x32d090` | `jne` past the playerExterminate check | NOP; damage becomes the constant 999999.0 when the attacker is the player |
| Infinite stamina | `0x331a72`, stamina consume | `jne` past the playerNoStaminaConsume check | NOP |
| Infinite MP | `0x3349b4`, cast function `0x3348b0`, local-player branch | `mov qword [rbp-0x98],0` (a dead store: `0x6e5560` at `0x3349e3` rewrites it) | `mov qword [rbp-0xa8],0`: clears the spell's BehaviorParam row pointer, so both cost getters (`0x334a70`, `0x334a80`) return 0 and the behaviour executor `0x31fa70` calls `SetMP(MP + 0)` |
| | `0x31640b`, per-bullet MP charge `0x316360` (only Magic rows with refType 4: one channelled spell, row 1017) | `sub esi,eax` (MP − cost) | `test esi,esi`: MP stays, the `jge` is still taken. Up to 1.2.1 this was the only Infinite MP patch, so every other spell still cost MP |
| Infinite items and ammo | `0x43df6b`, inventory quantity change `0x43deb0` | `mov [rdx+8],r13d` (new quantity) | `mov [rdx+8],eax` (`eax` = max stack from `0x43e0f0`: 99, ammo 999) |
| Infinite durability | `0x44471f`, `0x4446cc` | `mov [rdx],edi` / `mov [rsi],ecx` (durability − 1) | NOP |
| No soul loss on death | `0x203593` | `mov [r13+0x80],ecx` (souls = 0) | NOP |
| Souls x2/x5/x10 | `0x3dda40`, soul-rate getter (one caller, the kill reward at `0x37a8b0`) | `vmovss xmm0,[1.0]` | load 2.0 / 5.0 / 10.0 from the game's own read-only constants |
| Item burden | `0x300f9a`, `0x301049` | `vmovss xmm, [maxItemBurdenBase]` | load the read-only 10000.0 at `0x237f008` |
| Equip burden | `0x301109`, `0x3011b9` | `vmovss xmm0, [maxEquipBurdenBase]` | load 10000.0 |
| Freeze enemies | `0x34c85c`, character update | `jne` past the allNoUpdate check | NOP: every non-player character skips its update |

The burden functions also contain Bluepoint's own `GameRule.IsDbgMaxBaseItemWeight` /
`GameRule.IsDbgMaxBaseEquipWeight` switches, which set the base to 1e8. The two unused debug routines at
`0x42f440` and `0x438ca0` set `maxItemBurdenBase` to 10000.

## Weapon buffs last 5 minutes

Timed effects come from `SpEffectParam` (in `param/gameparam/gameparamna.parambnd`; the field names are in
`paramdef/paramdef.paramdefbnd`). The fields used here are `+0x4` stateInfo, `+0x18` effectEndurance (seconds)
and `+0x12e` category. Category 4 holds exactly six rows, all weapon buffs:

| Row | Buff | Seconds |
|---|---|---|
| 1000 | Enchant Weapon | 60 |
| 1001 | Light Weapon | 60 |
| 1002 | Curse Weapon (attack x1.5, 0.8% HP per second, scaled by the caster's magic) | 60 |
| 3011 | Pine Resin | 60 |
| 3012 | Black Pine Resin | 30 |
| 3013 | Sticky White Slime | 60 |

When an effect starts (`0x3dac00`), the game multiplies the duration bonus in `xmm0` by effectEndurance:
`vmulss xmm0, xmm0, [rax+0x18]` at `0x3dadf5`, with the row in `rax`. The cheat turns that into a call to a
24-byte routine that uses the read-only 300.0 at `0x237ed48` for category 4 and effectEndurance for everything
else. The routine sits at `0x3ded90`, a leftover out-of-line copy of the same code that nothing calls or points
to. It isn't limited to the player: any character using one of these buffs gets the longer timer.

A character's active effects are a linked list at `[[ChrIns+0x560]+8]`: seconds left at `+0x0`, row id at
`+0x18`, row pointer at `+0x20`, next at `+0x28`. The player's `ChrIns` is `[[0x27cf378]+0x258]`.

## Respawn at the boss fog

The game logic of the remake still runs FromSoftware's original Lua event scripts (Lua 5.0.2), as plain text.
The game loads them from each world's archive, `cp11demonssouls/dvdroot/script/m%02d.luabnd` (a BND3 with
uncompressed entries; the path is a UTF-16 string in the eboot). Every archive has its own copy of
`global_event.lua` and `event_define.lua`. The loose `.lua` files next to them are not what the game reads;
the tool edits both so they stay the same. Area numbers: m01 Nexus, m02 Boletaria (World 1), m03 Shrine of
Storms (World 4), m04 Tower of Latria (World 3), m05 Valley of Defilement (World 5), m06 Stonefang (World 2),
m08 tutorial. The scripts decide where you respawn:
`global_event.lua` `SoloPlayDeath_2` calls `SetDefaultMapUid(999 - ArchstoneHomeIndex)` and
`WarpNextStageKick()`, and the map then reloads with you at the archstone's player start (entity 999–995 in
the map's MSB).

Every boss fog is a `OnPlayerActionInRegion(…, 289x, "OnEvent_…", HELPID_GO_TO_IN, …)` prompt, registered only
while that boss is alive. The prompt region (2892–2895, one per block) sits 0.3–1.1 m in front of the fog
wall, on the approach side, for all 16 bosses (checked against each fog wall object and the walk-in target
point in the MSB).

`tools/fog_checkpoint.py` adds:

- one line at the start of each boss fog handler: `BPX_FogUsed(proxy, param, block, region, bossFlag)` stores
  the checkpoint with `BP_IntSetGameStateCacheValue` (Bluepoint's key/value store, which survives loads);
- in `SoloPlayDeath_2`, before the archstone is chosen: if a checkpoint is armed, the boss is still alive
  (`IsCompleteEvent(bossFlag) == false`) and `GetBlockId()` is the fog's block, a move is marked as pending;
- at the end of `g_second_Initialize` (runs after every load): a pending move is readied; any other load
  disarms the checkpoint;
- in `AliveMotion_End` (the game has finished respawning you: the get-up animation is done, and it has sent
  `DS_LocalPlayerSpawned`): the readied move becomes `Warp(LOCAL_PLAYER, region)` plus `CamReset` 0.3 s later.
  A 6-second timer from the load does the same if that hook never runs. Afterwards `DS_LocalPlayerSpawned` is
  broadcast once more from the fog. The first version moved you 0.1 s into the load, in the middle of the
  get-up animation; the room loaded, but the world sound stayed off.

All three hook lines go through `pcall`, so an error in the new code can't stop the game's own events.

**Level streaming.** Bluepoint streams each level by zone (`levels/<world>/_cmn/<world>zones.cxml`). Zones
come from zone-map textures (`*_arealoader.ctxr`) and from trigger volumes you walk through. A teleport skips
the triggers. In Stonefang this matters: it has three zone maps (topside, spiderrails, underside), and
`stonefang.cgpr` switches between them on the events `CP11Loading_2_1_SetGroup` (topside),
`_2_2_SetGroup` (spiderrails), `_2_3_SetGroup` and `_2_4_SetGroup` (underside). The mapping comes from the
FNV-1a hash of each upper-case event name, which sits just before the layer name in the file. Dying to
Flamelurker reloads you at the 2-2 archstone on spiderrails, which doesn't include his room, so after the move
it stayed dark and silent. The tool now broadcasts `CP11Loading_2_3_SetGroup` (`BP_BroadcastEvent(-1, …)`,
the same mechanism Latria's `CP11_FallenHeart` uses) 0.1 s and 1 s after moving you to Flamelurker's or Dragon
God's fog. Other worlds have no such layer events (Boletaria and Valley use one zone map; Latria's two switch on
the fallen heart; Shrine of Storms uses only trigger zones). They haven't been checked in game yet.

**Old King Allant's lift.** His fog prompt (region 2892, at y 207) is on the lift platform at the top of a
70 m shaft (region 2650, a cylinder from y 137 up 72 m; region 2651, the box at the top). Every load puts the
lift back at the bottom (`m02_03_00_00.lua`: the host sets flag 1630 to false and plays loop animation 0 on
object 1620), so a plain move to the prompt dropped you down the empty shaft, and the 8-second check below
missed it, which made a death loop. For Allant the tool now puts the lift at the top first, the way the script
does for a co-op guest who joins while it is up (`SetEventFlag(1630, true)`, `EndAnimation(1620, 1)`), and
0.5 s later places you on it by its lever with `BP_WarpDmyEx(LOCAL_PLAYER, 1620, 4, true)` (the call the
script itself uses when you pull the lever), about 4 m from the fog. If you are not in region 2651 0.6 s after
that, the lift stayed at the bottom with you on it, so it is sent up the game's own way (`BP_DoOnEvent_1635`).

**No death loop.** Moving you marks `BPX_Moved`; going through any boss fog clears it. A death while it is
still set (you were moved, then died before going through the fog again) disarms the checkpoint, so a bad
spot costs one death, then you respawn at the archstone as usual. Dying within 8 seconds of a move also
disarms it, but that check alone misses a long fall: the death handler runs only after the YOU DIED screen.

The switch is `cp11_characters_playerNoHit` (storage `0x27cbe40`, debug menu only; it has the same
switch type as `cp11_prototypeArchstoneMenu`, which the scripts already read with `BP_CheckConVarBool`).
Its registration copies the startup value with `movzx eax, byte [0x27cbe40]` at `0x355a76`; the cheat makes
that `mov byte [0x27cbe40], 1` (same length, same displacement). KytyPS5 applies cheats before the game's
startup code runs, so the switch is on from the start.

Boss flags (set when the boss dies): Phalanx 4096, Tower Knight 4224, Penetrator 4360, Old King Allant 4480
(m02); Adjudicator 4756, Old Hero 4895, Storm King 4992 (m03); Fool's Idol 5123, Maneater 5251, Old Monk 5380
(m04); Leechmonger 5650, Dirty Colossus 5770, Maiden Astraea 5889 (m05); Armor Spider 6174, Flamelurker 6272,
Dragon God 6400 (m06).

## World tendency: Pure White / Pure Black per world

The game calls tendency QWC. The tendency object is `[[0x27e6948]+0x48]`: character tendency at `+0x10`, each
world's current value at `+0x18 + 8*(m-1)` and its pending value at `+0x50 + 8*(m-1)` (float pairs, clamped to
±200; m02 Boletaria, m03 Shrine of Storms, m04 Latria, m05 Valley, m06 Stonefang). Events change only the pending
value (`AddQWC`); `RecvGlobalQwc` (`0x461fa0`) copies pending into current, clamps it, and writes it back. The
scripts run it on every Nexus load and in each world block's Initialize after archstone travel
(`BP_ApplyPendingQwc`), before that block's tendency checks.

In its offline branch each world has its own clamp: `vmovss xmm1,[200.0]` (`0x237ea60`), compare, `ja` to the
store. **Pure White** makes that `ja` a `jmp`, so 200.0 is always stored. **Pure Black** loads -200.0
(`0x237e140`) instead, so anything above -200 is stored as -200. Sites (load / `ja`): m02 `0x462045`/`0x46205f`,
m03 `0x46209d`/`0x4620b7`, m04 `0x4620f5`/`0x46210f`, m05 `0x46214d`/`0x462167`, m06 `0x4621a5`/`0x4621bf`. The
value is written back to the pending slot, so it is saved and stays when the cheat is off. The online branch
(taken only when an online flag is set, `je 0x462225`) has the same pattern if it's ever needed.

## Give all weapons and armour at the Nexus

`proxy:AddInventoryItem(id, category, count)` (`0x2178e0`) calls `0x431e20`, which calls the inventory add
function `0x432be0(inventory, &out, category, id, count, ...)`, the same one FromSoftware's debug "Add All" menu
uses (`0x438460`: category in `edx`, row id in `ecx`). It refuses items that would go over the max item burden.
The Lua wrapper passes arguments in order (`GetRateItem(category, id, count)` at `0x216980` compares its first
argument with `TYPE_GOODS`), and `0x2178e0` swaps the first two, so the Lua order is id, then category.
Categories: `TYPE_WEAPON` 0, `TYPE_PROTECTER` 0x10000000 (`event_define.lua`).

`tools/fog_checkpoint.py` adds `BPX_ItemsOnLoad` (called first thing in `BPX_OnLoad`): when the debug switch
`cp11_characters_allNoArrowConsume` is on (registered like `playerNoHit`, read by nothing else; the cheat turns it
on at its startup copy, `0x3560ee`), the player is the host and `BP_GetAreaId()` is 1 (the Nexus), a 3-second
timer (id 4092) runs `BPX_GiveItems`, which adds each listed item that `IsInventoryEquip(category, id)` doesn't
find. The list (96 weapons at +0, including the Digital Deluxe Reaper Scythe, Ritual Blade and Hoplite Shield,
and 102 armour pieces) comes from the EquipParam rows; arrows, bolts, hair and dummy rows are left out.

## Porting to another version

1. Unpack the new eboot with `tools/unself.py`.
2. Find each spot again by its surroundings rather than its address: the tweakable names above are plain
   strings, so find the code that references their storage; the burden functions reference the 70.0 / 2.0
   / 29.0 globals; the inventory function has `add r13d,r12d` right after reading the quantity at `+8`;
   the durability store follows `cmp esi,2; cmovge edi,esi; neg ecx; dec edi`.
3. Edit the addresses in `tools/build_table.py` and run it: it reads every `off` value from the eboot
   itself, and widens each patch with unchanged neighbouring bytes until it is at least 8 bytes long and
   occurs only once in the eboot (KytyPS5 anchors on the first enabled cheat's `off` bytes).
4. Check the result with `tools/verify_eboot.py`.

hejran7's cheat file for 1.04 (in the etaHEN PS5_Cheats repository) patched the same inventory and
durability instructions, which helped confirm those two.
