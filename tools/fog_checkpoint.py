#!/usr/bin/env python3
"""Install (or undo) the event-script half of the "Respawn at the boss fog" cheat.

Demon's Souls (PS5) runs the original game's Lua event scripts as plain text. The game loads
them from each world's archive, cp11demonssouls/dvdroot/script/mXX.luabnd (BND3, uncompressed),
not from the loose .lua copies next to them. This edits both, so they stay the same:
global_event.lua (one copy in every archive) gets the checkpoint functions and two one-line
hooks, in the solo death handler and after every load. Each world's script gets one line at
the start of its boss fog's "go inside" handler. Nothing else changes, and the edit does
nothing unless the "Respawn at the boss fog" cheat is on (see docs/how-it-works.md).

Usage:
    python fog_checkpoint.py "<game folder>"          # the folder with eboot.bin
    python fog_checkpoint.py "<game folder>" --undo   # put the original files back

The originals are kept next to them as <name>.orig. Close the game first. Made for PPSA01341
1.07: each insertion point must match exactly once and every archive must rebuild byte for byte
before anything is written.
"""
import os, re, shutil, struct, sys

TAG = b'--BPX boss fog checkpoint'

# map script, block, boss fog prompt region, fog handler, boss-dead event flag
FOGS = [
    ('m02_00_00_00', 0, 2895, 'OnEvent_110', 4096),   # Phalanx (World 1 is m02)
    ('m02_01_00_00', 1, 2894, 'OnEvent_582', 4224),   # Tower Knight
    ('m02_02_00_00', 2, 2893, 'OnEvent_1034', 4360),  # Penetrator
    ('m02_03_00_00', 3, 2892, 'OnEvent_1570', 4480),  # Old King Allant
    ('m03_01_00_00', 1, 2894, 'OnEvent_594', 4756),   # Adjudicator (World 4 is m03)
    ('m03_02_00_00', 2, 2893, 'OnEvent_1190', 4895),  # Old Hero
    ('m03_03_00_00', 3, 2892, 'OnEvent_1542', 4992),  # Storm King
    ('m04_00_00_00', 0, 2895, 'OnEvent_380', 5123),   # Fool's Idol (World 3 is m04)
    ('m04_01_00_00', 1, 2894, 'OnEvent_523', 5251),   # Maneater
    ('m04_02_00_00', 2, 2893, 'OnEvent_1031', 5380),  # Old Monk
    ('m05_00_00_00', 0, 2895, 'OnEvent_160', 5650),   # Leechmonger (World 5 is m05)
    ('m05_01_00_00', 1, 2894, 'OnEvent_533', 5770),   # Dirty Colossus
    ('m05_02_00_00', 2, 2893, 'OnEvent_1031', 5889),  # Maiden Astraea
    ('m06_00_00_00', 0, 2895, 'OnEvent_111', 6174),   # Armor Spider (World 2, Stonefang, is m06)
    ('m06_01_00_00', 1, 2894, 'OnEvent_520', 6272),   # Flamelurker
    ('m06_02_00_00', 2, 2893, 'OnEvent_1050', 6400),  # Dragon God
]

# Level-streaming event to broadcast after the move, by boss-dead flag. Stonefang streams with three
# zone maps (topside, spiderrails, underside: levels/m06_stonefang_tunnel/_cmn/stonefangzones.cxml),
# and stonefang.cgpr switches between them on CP11Loading_2_1_SetGroup (topside), _2_2_ (spiderrails),
# _2_3_ and _2_4_ (underside). Dying to Flamelurker respawns you at the 2-2 archstone on spiderrails,
# where his room isn't part of the layer (it came up dark and silent, 2026-11-30).
AFTER_WARP = {
    6272: 'CP11Loading_2_3_SetGroup',   # Flamelurker: underside
    6400: 'CP11Loading_2_3_SetGroup',   # Dragon God: underside
}

BPX_BLOCK = r'''
--------------------------------------------------------------------------------------
--BPX boss fog checkpoint (added for the labanmne Demon's Souls cheat table).
--Does nothing unless the cheat "Respawn at the boss fog" is on. That cheat turns on the
--unused debug switch cp11_characters_playerNoHit, which nothing else in the game reads.
--Pressing "go inside" at a boss fog arms a checkpoint there. Dying in the same block while
--that boss is alive reloads at the archstone as usual (the boss and enemies reset), then
--moves you to the fog. Any other load (archstone travel, quit and continue) disarms it,
--and so does dying after being moved there without going through the fog again.
--------------------------------------------------------------------------------------
BPX_GRACE = false;
BPX_WARP_READY = false;
BPX_WARP_FLAG = -1;
--BPX_AFTER_WARP_TABLE

function BPX_Enabled(proxy)
	return proxy:BP_CheckConVarBool("cp11_characters_playerNoHit") == true;
end

function BPX_Clear(proxy, key)
	if proxy:BP_IntGetGameStateCacheValue(key, 0) ~= 0 then
		proxy:BP_IntSetGameStateCacheValue(key, 0);
	end
end

--Each hook line calls these through pcall, so an error here can't break the game's own events.
--Called first thing in each boss fog's "go inside" handler.
function BPX_FogUsed(proxy, param, block, region, bossFlag)
	if BPX_Enabled(proxy) == false then
		return;
	end
	if param:IsNetMessage() == true or proxy:IsClient() == true then
		return;
	end
	proxy:BP_IntSetGameStateCacheValue("BPX_FogRegion", region);
	proxy:BP_IntSetGameStateCacheValue("BPX_FogBlock", block);
	proxy:BP_IntSetGameStateCacheValue("BPX_FogBossFlag", bossFlag);
	proxy:BP_IntSetGameStateCacheValue("BPX_FogArmed", 1);
	BPX_Clear(proxy, "BPX_Moved");
	print("BPX fog checkpoint armed: block " .. block .. ", region " .. region);
end

--Called from SoloPlayDeath_2, just before the death reload.
function BPX_OnSoloDeath(proxy)
	BPX_Clear(proxy, "BPX_FogPending");
	if proxy:BP_IntGetGameStateCacheValue("BPX_FogArmed", 0) ~= 1 then
		return;
	end
	local ok = BPX_Enabled(proxy);
	if BPX_GRACE == true then
		ok = false;	--died right after being moved there: stop
	end
	if proxy:BP_IntGetGameStateCacheValue("BPX_Moved", 0) == 1 then
		ok = false;	--moved to the fog, then died before going through it (a bad spot, or a fall): stop.
					--The 8-second check above misses a long fall, since this runs after YOU DIED.
	end
	local flag = proxy:BP_IntGetGameStateCacheValue("BPX_FogBossFlag", -1);
	if flag > 0 and proxy:IsCompleteEvent(flag) == true then
		ok = false;	--that boss is dead
	end
	local block = proxy:BP_IntGetGameStateCacheValue("BPX_FogBlock", -1);
	local here = proxy:GetBlockId();
	if here ~= nil and here >= 0 and block >= 0 and here ~= block then
		ok = false;	--died somewhere else
	end
	if ok == true then
		proxy:BP_IntSetGameStateCacheValue("BPX_FogPending", 1);
		print("BPX fog checkpoint: will move the player after the reload");
	else
		BPX_Clear(proxy, "BPX_FogArmed");
	end
end

--Called from g_second_Initialize, after every load. The move itself waits until the game has
--finished respawning you (the get-up animation, then AliveMotion_End): moving you in the
--middle of it left the world's sound muted (2026-11-30). A 6-second timer is the fallback.
function BPX_OnLoad(proxy, param)
	BPX_GRACE = false;
	BPX_WARP_READY = false;
	if proxy:BP_IntGetGameStateCacheValue("BPX_FogPending", 0) == 1 then
		BPX_Clear(proxy, "BPX_FogPending");
		if BPX_Enabled(proxy) == true then
			BPX_WARP_READY = true;
			proxy:NotNetMessage_begin();
				proxy:OnKeyTime2( 4090, "BPX_WarpWhenReady", 6.0, 0, 0, once );
			proxy:NotNetMessage_end();
			return;
		end
	end
	BPX_Clear(proxy, "BPX_FogArmed");
end

--Called from AliveMotion_End (the game has finished respawning you), and by the fallback timer.
function BPX_OnSpawned(proxy)
	if BPX_WARP_READY == true then
		proxy:NotNetMessage_begin();
			proxy:OnKeyTime2( 4086, "BPX_WarpWhenReady", 0.3, 0, 0, once );
		proxy:NotNetMessage_end();
	end
end

function BPX_WarpWhenReady(proxy, param)
	if BPX_WARP_READY == true then
		BPX_WARP_READY = false;
		BPX_DoWarp(proxy, param);
	end
end

function BPX_DoWarp(proxy, param)
	local region = proxy:BP_IntGetGameStateCacheValue("BPX_FogRegion", -1);
	local flag = proxy:BP_IntGetGameStateCacheValue("BPX_FogBossFlag", -1);
	if region <= 0 or (proxy:IsLivePlayer() == false and proxy:IsGreyGhost() == false) then
		return;
	end
	if flag > 0 and proxy:IsCompleteEvent(flag) == true then
		return;
	end
	proxy:BP_IntSetGameStateCacheValue("BPX_Moved", 1);
	local spawnedDelay = 0.5;
	if flag == 4480 then
		BPX_AllantLiftUp(proxy);
		spawnedDelay = 1.5;
	else
		print("BPX fog checkpoint: moving the player to region " .. region);
		proxy:Warp( LOCAL_PLAYER, region );
		proxy:CamReset( LOCAL_PLAYER, true );
	end
	BPX_GRACE = true;
	BPX_WARP_FLAG = flag;
	proxy:NotNetMessage_begin();
		proxy:OnKeyTime2( 4087, "BPX_EndGrace", 8.0, 0, 0, once );
		if BPX_AFTER_WARP[flag] ~= nil then
			proxy:OnKeyTime2( 4088, "BPX_AfterWarp", 0.1, 0, 0, once );
			proxy:OnKeyTime2( 4089, "BPX_AfterWarp", 1.0, 0, 0, once );
		end
		proxy:OnKeyTime2( 4091, "BPX_SpawnedHere", spawnedDelay, 0, 0, once );
	proxy:NotNetMessage_end();
end

--Old King Allant (1-4): his fog's prompt (region 2892) is on the lift platform at the top of a
--70 m shaft, and every load puts the lift back at the bottom, so a plain move to the prompt
--dropped you down the empty shaft (2026-12-12). So: put the lift at the top first, the way the
--game does for a co-op guest who joins while it is up (flag 1630 = up, 1631 = moving, object
--1620, animation 1 = going up), then place you on it by its lever (dummy 4, where the game puts
--you when you pull the lever), about 4 m from the fog.
function BPX_AllantLiftUp(proxy)
	print("BPX fog checkpoint: Old King Allant, lift to the top");
	proxy:SetEventFlag( 1631, false );
	proxy:SetEventFlag( 1630, true );
	proxy:EndAnimation( 1620, 1 );
	proxy:NotNetMessage_begin();
		proxy:OnKeyTime2( 4084, "BPX_AllantOnLift", 0.5, 0, 0, once );
	proxy:NotNetMessage_end();
end

function BPX_AllantOnLift(proxy, param)
	print("BPX fog checkpoint: Old King Allant, onto the lift");
	proxy:BP_WarpDmyEx( LOCAL_PLAYER, 1620, 4, true );
	proxy:CamReset( LOCAL_PLAYER, true );
	proxy:NotNetMessage_begin();
		proxy:OnKeyTime2( 4083, "BPX_AllantCheck", 0.6, 0, 0, once );
	proxy:NotNetMessage_end();
end

--Region 2651 is the box at the top of the shaft. Not in it: the lift stayed at the bottom and you
--stand on it down there, so send it up the game's own way, as pulling its lever does.
function BPX_AllantCheck(proxy, param)
	if proxy:IsRegionIn( LOCAL_PLAYER, 2651 ) == true then
		return;
	end
	print("BPX fog checkpoint: Old King Allant, the lift is at the bottom: riding it up");
	proxy:SetEventFlag( 1630, false );
	if BP_DoOnEvent_1635 ~= nil then
		BP_DoOnEvent_1635( proxy, param );
	end
end

--The game's own "local player spawned" notice (AliveMotion_End sends it after every respawn),
--sent again once you stand at the fog, so whatever listens for it picks up the new spot.
function BPX_SpawnedHere(proxy, param)
	proxy:BP_BroadcastEvent(-1, "DS_LocalPlayerSpawned");
end

--Level streaming: some fogs are on a different streaming layer than the archstone you
--respawn at (Stonefang has topside, spiderrails and underside zone maps). A teleport skips
--the triggers that switch layers, so the fog's room would stay unloaded (dark, no sound).
--Broadcast the level's own layer event, the one it uses when you load at the archstone
--after that boss.
function BPX_AfterWarp(proxy, param)
	local evt = BPX_AFTER_WARP[BPX_WARP_FLAG];
	if evt ~= nil then
		print("BPX fog checkpoint: streaming layer event " .. evt);
		proxy:BP_BroadcastEvent(-1, evt);
	end
end

function BPX_EndGrace(proxy, param)
	BPX_GRACE = false;
end
'''


def insert_once(data, pattern, line, where, name):
    hits = list(re.finditer(pattern, data, re.M))
    assert len(hits) == 1, f'{name}: anchor {pattern!r} matched {len(hits)} times'
    m = hits[0]
    at = m.end() if where == 'after' else m.start()
    return data[:at] + line + data[at:]


def patch_global(data, name='global_event.lua'):
    assert TAG not in data, f'{name} is already patched'
    # 1) solo death: right before the archstone respawn point is chosen
    data = insert_once(data, rb'^\tarchstoneHomeIndex = proxy:BP_IntGetGameStateCacheValue\("ArchstoneHomeIndex", 0\);\r\n',
                       b'\tpcall(BPX_OnSoloDeath, proxy);' + TAG + b'\r\n', 'before', name)
    # 2) every load: at the end of g_second_Initialize
    data = insert_once(data, rb'^print\("g_second_Initialize end"\);\r\n',
                       b'\tpcall(BPX_OnLoad, proxy, param);' + TAG + b'\r\n', 'before', name)
    # 3) respawn finished (AliveMotion_End, solo branch): the move happens after this
    data = insert_once(data, rb'^\t\tBP_SetArchstoneAsHomeBySpawn\(proxy\);\r\n',
                       b'\t\tpcall(BPX_OnSpawned, proxy);' + TAG + b'\r\n', 'after', name)
    # 4) the functions, appended
    table = 'BPX_AFTER_WARP = {' + ', '.join(f'[{k}] = "{v}"' for k, v in sorted(AFTER_WARP.items())) + '};'
    block = BPX_BLOCK.replace('--BPX_AFTER_WARP_TABLE', table)
    block = block.replace('\r\n', '\n').replace('\n', '\r\n').encode('ascii')
    if not data.endswith(b'\r\n'):
        data += b'\r\n'
    return data + block


def patch_map(data, name, block, region, handler, flag):
    assert TAG not in data, f'{name} is already patched'
    pat = rb'^function ' + handler.encode() + rb'\(\s*proxy\s*,\s*param\s*\)[^\r\n]*\r\n'
    line = f'\tpcall(BPX_FogUsed, proxy, param, {block}, {region}, {flag});'.encode() + TAG + b'\r\n'
    return insert_once(data, pat, line, 'after', name)


def patch_script(name, data):
    """Patched contents for a script name like 'global_event.lua' or 'm06_01_00_00.lua', or None."""
    if name == 'global_event.lua':
        return patch_global(data)
    for spec in FOGS:
        if name == spec[0] + '.lua':
            return patch_map(data, *spec)
    return None


# ---- BND3 (the .luabnd archives the game actually loads the scripts from) ----

def bnd3_read(d):
    assert d[:4] == b'BND3' and d[12] == 0x74, 'not a BND3 archive of the expected kind'
    count, hdr_end = struct.unpack_from('<ii', d, 0x10)
    entries = []
    for i in range(count):
        o = 0x20 + i * 0x18
        flags, size, off, eid, noff, usize = struct.unpack_from('<Iiiiii', d, o)
        assert size == usize, 'compressed entries are not supported'
        name = d[noff:d.index(b'\x00', noff)].decode('ascii')
        entries.append({'name': name, 'off': off, 'size': size, 'data': d[off:off + size]})
    return hdr_end, entries


def bnd3_write(d, hdr_end, entries):
    """Same header, names and entry order; data re-laid out in the original order, 16-byte aligned."""
    out = bytearray(d[:hdr_end])
    order = sorted(range(len(entries)), key=lambda i: entries[i]['off'])
    pos = {}
    for i in order:
        while len(out) % 16:
            out.append(0)
        pos[i] = len(out)
        out += entries[i]['data']
    for i, e in enumerate(entries):
        struct.pack_into('<ii', out, 0x20 + i * 0x18 + 4, len(e['data']), pos[i])
        struct.pack_into('<i', out, 0x20 + i * 0x18 + 0x14, len(e['data']))
    return bytes(out)


ARCHIVES = ['m01.luabnd', 'm02.luabnd', 'm03.luabnd', 'm04.luabnd', 'm05.luabnd', 'm06.luabnd', 'm08.luabnd']


def original(path):
    """The untouched file: the .orig copy if one was kept, else the file itself."""
    src = path + '.orig' if os.path.isfile(path + '.orig') else path
    return open(src, 'rb').read()


def build_all(script):
    """{path: new bytes} for every loose script and archive, all built in memory first."""
    outs = {}
    for n in ['global_event.lua'] + [f[0] + '.lua' for f in FOGS]:
        p = os.path.join(script, n)
        outs[p] = patch_script(n, original(p))
    done = set()
    for a in ARCHIVES:
        p = os.path.join(script, a)
        d = original(p)
        assert d == bnd3_write(d, *bnd3_read(d)), f'{a}: archive layout not understood'
        hdr_end, entries = bnd3_read(d)
        for e in entries:
            new = patch_script(os.path.basename(e['name'].replace('\\', '/')), e['data'])
            if new is not None:
                e['data'] = new
                done.add(os.path.basename(e['name'].replace('\\', '/')))
        outs[p] = bnd3_write(d, hdr_end, entries)
    missing = {f[0] + '.lua' for f in FOGS} - done
    assert not missing, f'not found in any archive: {sorted(missing)}'
    return outs


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    game = sys.argv[1]
    script = os.path.join(game, 'cp11demonssouls', 'dvdroot', 'script')
    if not os.path.isdir(script):
        script = game                      # the script folder itself was given
    paths = [os.path.join(script, n) for n in ['global_event.lua'] + [f[0] + '.lua' for f in FOGS] + ARCHIVES]
    for p in paths:
        if not os.path.isfile(p):
            sys.exit(f'not found: {p}')
    if '--undo' in sys.argv[2:]:
        for p in paths:
            if os.path.isfile(p + '.orig'):
                shutil.copyfile(p + '.orig', p)
                print('restored', os.path.basename(p))
        return
    outs = build_all(script)                   # everything is built before anything is written
    for p, data in outs.items():
        if not os.path.isfile(p + '.orig'):
            shutil.copyfile(p, p + '.orig')
        if open(p, 'rb').read() == data:
            print('already patched', os.path.basename(p))
            continue
        tmp = p + '.tmp'
        open(tmp, 'wb').write(data)
        os.replace(tmp, p)
        print('patched', os.path.basename(p))


if __name__ == '__main__':
    main()
