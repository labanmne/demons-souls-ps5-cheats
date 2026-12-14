"""Build the etaHEN/KytyPS5 cheat JSON for Demon's Souls (PPSA01341 1.07) from the unpacked eboot.
Each patch's "off" bytes are read from the game binary itself, so they are exact.
Usage:
    python unself.py eboot.bin eboot.elf
    python build_table.py eboot.elf ../cheats/PPSA01341_01.007.000.json
See docs/how-it-works.md for what each patch does."""
import json, struct, sys

elf = open(sys.argv[1], 'rb').read()
FILE_DELTA = 0x4000          # file offset = vaddr + 0x4000 for the text and rodata segments


def orig(va, n):
    return elf[va + FILE_DELTA: va + FILE_DELTA + n]


def nop_patch(va, n):
    return (va, orig(va, n), b'\x90' * n)


def bytes_patch(va, new):
    return (va, orig(va, len(new)), bytes(new))


def repoint_load(va, target):
    """An 8-byte 'vmovss xmmN, [rip+disp32]' at va: make it load from target instead."""
    o = orig(va, 8)
    assert o[:3] == b'\xc5\xfa\x10' and (o[3] & 0xC7) == 0x05, (hex(va), o.hex())
    disp = target - (va + 8)
    return (va, o, o[:4] + struct.pack('<i', disp))


def f32(va):
    return struct.unpack('<f', elf[va + FILE_DELTA: va + FILE_DELTA + 4])[0]


# read-only float constants already in the game's literal pool (.rodata)
C10000, C2, C5, C10 = 0x237f008, 0x237e6ac, 0x237ead8, 0x237e12c
assert (f32(C10000), f32(C2), f32(C5), f32(C10)) == (10000.0, 2.0, 5.0, 10.0)


def weapon_buffs_5min():
    """When an effect starts, the game multiplies its duration (SpEffectParam +0x18) into xmm0. Call a small
    routine there instead: category 4 (+0x12e), the six weapon buffs, uses 300.0; everything else is unchanged.
    The routine goes into 0x3ded90, a leftover out-of-line copy of the same code that nothing calls."""
    site, cave, c300 = 0x3DADF5, 0x3DED90, 0x237ED48
    assert orig(site, 5) == orig(0x3DEDB5, 5) == bytes.fromhex('c5fa594018') and f32(c300) == 300.0
    code = bytes.fromhex('80b82e01000004 7509')     # cmp byte [rax+0x12e],4 / jne normal
    code += bytes.fromhex('c5fa5905') + struct.pack('<i', c300 - (cave + len(code) + 8))  # vmulss xmm0,xmm0,[300.0]
    code += bytes.fromhex('c3 c5fa594018 c3')       # ret / normal: vmulss xmm0,xmm0,[rax+0x18] / ret
    call = bytes.fromhex('e8') + struct.pack('<i', cave - (site + 5))
    return [bytes_patch(site, call), bytes_patch(cave, code)]


MODS = [
    ("God mode (no damage)",
     "You take no damage from anything that goes through the damage code (hits, spells, falls that hurt). "
     "Forces the game's own debug switch cp11_characters_playerNoDamage on. Instant-death events (falling into "
     "a pit, being grabbed off a ledge) still kill you.",
     [nop_patch(0x32D693, 2)]),
    ("No death (HP never drops below 1)",
     "You still take damage, but a hit that would kill you leaves you at 1 HP. Forces the game's own "
     "cp11_characters_playerNoDead switch (and the debug gate in front of it) on. Pits still kill.",
     [nop_patch(0x32D7A4, 2), nop_patch(0x32D7B9, 2)]),
    ("One-hit kill",
     "Every hit you land deals 999,999 damage (bosses included). Forces the game's own "
     "cp11_characters_playerExterminate switch on.",
     [nop_patch(0x32D592, 2)]),
    ("Infinite stamina",
     "Attacks, rolls, sprinting and other actions cost no stamina. Forces the game's own "
     "cp11_characters_playerNoStaminaConsume switch on. Blocking a hit still drains stamina.",
     [nop_patch(0x331A72, 2)]),
    ("Infinite MP",
     "Your spells and miracles cost no MP. Casting reads the spell's MP cost as 0 for the player; the one "
     "channelled spell that pays per tick keeps your MP too.",
     # 1.2.1 and earlier only had the second patch, which covers a single refType-4 spell (paid per bullet), so
     # MP still went down for everything else (Nexus report, 2026-12-09). The cast function 0x3348b0 takes the
     # cost through the BehaviorParam row pointer at [rbp-0xa8]; in its local-player branch, the dead store
     # `mov qword [rbp-0x98],0` (overwritten at 0x3349e3) becomes `mov qword [rbp-0xa8],0`, so both cost getters
     # (0x334a70, 0x334a80) return 0 and SetMP gets MP + 0. Enemies and NPCs are unaffected.
     [bytes_patch(0x3349B4, b'\x58'),                # [rbp-0x98] -> [rbp-0xa8]
      bytes_patch(0x31640B, b'\x85\xf6')]),          # sub esi,eax -> test esi,esi
    ("Infinite items and ammo (stacks refill to max when used)",
     "Whenever a stack in your inventory changes (you use, pick up, drop or move an item, or fire an arrow "
     "or bolt), it is set to its maximum (99, ammo 999). Same idea as hejran7's 'Max Items' cheat for 1.04.",
     [bytes_patch(0x43DF6B, b'\x89\x42\x08\x90')]),  # mov [rdx+8],r13d -> mov [rdx+8],eax (eax = max stack)
    ("Infinite durability",
     "Weapons and armour never lose durability.",
     [nop_patch(0x44471F, 2), nop_patch(0x4446CC, 2)]),
    ("No soul loss on death",
     "You keep your souls when you die. Your bloodstain still appears, so picking it up adds those souls "
     "again.",
     [nop_patch(0x203593, 7)]),
    ("Souls x2",
     "Souls from kills are doubled (stacks with the Ring of Avarice and similar effects). Enable only one "
     "souls multiplier.",
     [repoint_load(0x3DDA40, C2)]),
    ("Souls x5",
     "Souls from kills x5. Enable only one souls multiplier.",
     [repoint_load(0x3DDA40, C5)]),
    ("Souls x10",
     "Souls from kills x10. Enable only one souls multiplier.",
     [repoint_load(0x3DDA40, C10)]),
    ("Near-infinite item burden",
     "Max item burden becomes 10000 + 2 x Vitality instead of 70 + 2 x Vitality, so you can pick up "
     "everything. Item weights are unchanged.",
     [repoint_load(0x300F9A, C10000), repoint_load(0x301049, C10000)]),
    ("No equipment weight limit",
     "Max equip burden becomes 10000 + Endurance instead of 29 + Endurance: you always fast-roll, whatever "
     "you wear. Equipment weights are unchanged.",
     [repoint_load(0x301109, C10000), repoint_load(0x3011B9, C10000)]),
    ("Freeze enemies",
     "Every character except you stops updating: enemies, bosses and NPCs freeze in place. Forces the "
     "game's own cp11_characters_allNoUpdate switch on, minus the player. Turn it off to talk to NPCs or "
     "progress scripted events.",
     [nop_patch(0x34C85C, 2)]),
    ("Respawn at the boss fog",
     "Like a Stake of Marika: after you go through a boss's fog and die in that fight, you come back at the "
     "fog instead of the archstone (the level still reloads, so the boss and enemies reset). Needs the event "
     "script edit from tools/fog_checkpoint.py; without it this cheat does nothing. Archstone travel or quitting "
     "and continuing clears the checkpoint, and so does dying after being put back, before going through the fog. "
     "Turns on the unused debug switch cp11_characters_playerNoHit, which the edited scripts read.",
     [bytes_patch(0x355A76, b'\xc6\x05\xc3\x63\x47\x02\x01')]),  # movzx eax,[playerNoHit] -> mov byte [playerNoHit],1
    ("Give all weapons and armour at the Nexus",
     "Each time you load into the Nexus, you get every weapon (+0, the Digital Deluxe ones too) and armour piece "
     "you don't carry. Turn on "
     "Near-infinite item burden too, or the game refuses items over the weight limit. Needs the event script "
     "edit from tools/fog_checkpoint.py; turn it off once you have them. Turns on the unused debug switch "
     "cp11_characters_allNoArrowConsume, which the edited scripts read.",
     [bytes_patch(0x3560EE, b'\xc6\x05\xcb\x64\x47\x02\x01')]),  # movzx eax,[allNoArrowConsume] -> mov byte [..],1
    ("Weapon buffs last 5 minutes",
     "Curse, Light and Enchant Weapon, the pine resins and Sticky White Slime. Curse Weapon drains HP throughout.",
     weapon_buffs_5min()),
]

# World tendency (the game calls it QWC). RecvGlobalQwc (0x461fa0) copies each world's pending value into its
# current one and clamps it to +-200; the scripts run it on every Nexus load and in each world block's Initialize
# after archstone travel (BP_ApplyPendingQwc), before that block's tendency checks. Per world, the clamp is
# `vmovss xmm1,[200.0]` ... `ja store` (value > 200: store xmm1). Pure White: `ja` -> `jmp`, so 200.0 is always
# stored. Pure Black: load -200.0 instead of 200.0, so any value above -200 is stored as -200. The result is copied
# back into the pending value too, so it is saved and stays after the cheat is turned off.
QWC_PLUS_200, QWC_MINUS_200 = 0x237EA60, 0x237E140
QWC_SITES = [   # (world number, name, the vmovss before its compare, its ja)
    (1, "Boletarian Palace", 0x462045, 0x46205F),   # m02
    (2, "Stonefang Tunnel", 0x4621A5, 0x4621BF),    # m06
    (3, "Tower of Latria", 0x4620F5, 0x46210F),     # m04
    (4, "Shrine of Storms", 0x46209D, 0x4620B7),    # m03
    (5, "Valley of Defilement", 0x46214D, 0x462167),  # m05
]
assert f32(QWC_PLUS_200) == 200.0 and f32(QWC_MINUS_200) == -200.0
for n, world, load, ja in QWC_SITES:
    assert orig(ja, 2) == b'\x77\x0e', hex(ja)
    for tone, patch in (("Pure White", bytes_patch(ja, b'\xeb')), ("Pure Black", repoint_load(load, QWC_MINUS_200))):
        MODS.append((f"World {n} ({world}): {tone}",
                     f"Sets World {n}'s tendency to {tone} whenever the game applies it: when you load into the Nexus "
                     f"and after archstone travel, so go through the Nexus once after turning it on. It stays "
                     f"{tone} after you turn the cheat off. Character tendency is not changed. Don't turn on Pure "
                     f"White and Pure Black for the same world.",
                     [patch]))

out = {
    "name": "Demon's Souls",
    "id": "PPSA01341",
    "version": "01.007.000",
    "process": "eboot.bin",
    "mods": [],
    "credits": ["labanmne", "Claude (Anthropic)"],
}
def unique_window(va, off, on):
    """Widen a patch with unchanged neighbouring bytes until its "off" bytes occur only once in the whole
    eboot. KytyPS5 finds the game by searching for the first enabled cheat's "off" bytes, so a short
    pattern such as 75 14 could otherwise match (and patch) the wrong place when one cheat is used alone."""
    for pre in range(max(0, 8 - len(off)), 49):          # at least 8 bytes, and unique
        start = va - pre
        window = elf[start + FILE_DELTA: start + FILE_DELTA + pre + len(off)]
        first = elf.find(window)
        if elf.find(window, first + 1) == -1:
            return start, window, window[:pre] + on
    raise SystemExit(f'no unique window for {va:#x}')


for name, desc, patches in MODS:
    mem = []
    for va, off, on in patches:
        assert off != on and len(off) == len(on), (name, hex(va))
        start, woff, won = unique_window(va, off, on)
        mem.append({"offset": f"{start:X}", "on": won.hex().upper(), "off": woff.hex().upper()})
    out["mods"].append({"name": name, "description": desc, "type": "checkbox", "enabled": False, "memory": mem})

json.dump(out, open(sys.argv[2], 'w', encoding='utf-8', newline='\n'), indent=2, ensure_ascii=False)
open(sys.argv[2], 'a', newline='\n').write('\n')
for m in out["mods"]:
    print(f'{m["name"]}: ' + '; '.join(f'{x["offset"]} {x["off"]}->{x["on"]}' for x in m["memory"]))
