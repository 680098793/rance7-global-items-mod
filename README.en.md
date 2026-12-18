# Sengoku Rance (Rance7) Global Item Effects Mod

[简体中文](README.md) | **English**

Item IDs listed in `items_config.txt` apply directly to every player-side general. No equipment is required and no item slot is used; enemy units are unaffected. The mod covers battle and duel damage, battle-start barriers, per-turn troop and affection gains, extra actions, and reductions to national power requirements such as those from items 56 and 57.

> ⚠️ This is a **game bytecode modifier** and only works with the exact `rance7.ain` builds listed under [Version requirements](#version-requirements).
> Back up `SaveData` before making changes. This repository contains no game files.

## Contents

- [What it does](#what-it-does)
- [Version requirements](#version-requirements)
- [Usage](#usage)
- [Item reference](#item-reference)
- [Restoring the original game](#restoring-the-original-game)
- [How it works](#how-it-works)
- [Known limitations and caveats](#known-limitations-and-caveats)
- [Building and self-checks](#building-and-self-checks)
- [License and disclaimer](#license-and-disclaimer)

## What it does

With the default `items_config.txt` shipped in this version, the effects enabled are:

| Category | Items | Effect (all player-side characters) |
|---|---|---|
| Battle damage | 31, 58, 59/60/61/63, etc. | Damage multipliers and flat bonuses (for example 58: ×1.2, 61: +50, 63: +100) |
| Battle damage reduction | 65, 66, 67, 69 | Reduced damage taken: −50, −100, −50%, etc. |
| Stats | 34 (shared by 33/34/35) | ATK, DEF, INT, technique count, search, negotiation, and construction +1 each |
| Stats | 36–45 | ATK/DEF/INT/SPD +2, technique count +2, search/negotiation +2/+4, construction +4 |
| Affinity bonuses | 46/47/48 | ATK/DEF/INT/SPD affinity +50%, rewritten to work in every battle context |
| Battle start | 70 | Every participating player-side unit starts with a defense barrier (enemies do not receive it) |
| Battle start | 68 (commented out by default) | Battle time +5 (applied only once) |
| Other battle-start effect | 49 | All player-side units survive even a total wipeout |
| National power cost | 56/57 | Required national power per general −2 / −4 |
| Per turn | 51/52/53/54 | Each player-side general gains +1/+2 affection or receives 50/+20 troop reinforcements per turn |
| Per turn | 85 (Beckoning Cat) | Every player-side unit gains +1 soldier per turn; the original “cannot act” side effect is removed |
| Per turn | 50 | Every player-side general can **act one extra time each turn** |
| Duels | 58/61/63 (attack), 65/66/67 (defense) | These item effects also modify final physical (`F992`) and magical (`F993`) duel damage |

## Version requirements

Two original `rance7.ain` builds are supported. Both are the Chinese-localized AIN with GB18030 text:

| Build | Size (bytes) | SHA-256 |
|---|---|---|
| Legacy Chinese-localized build (before 2026-12) | 8,634,981 | `E52E8905B324CBE03E3175107F6F6BED95009761F43A94645BC792677BE963E5` |
| Steam-updated build (from 2026-12-17) | 7,486,780 | `5BD5F175B3C6BB9B06AC7833143107E311F5ABC11BC7254185563E597F4C8DC6` |

Both builds use the same function numbering, but their bytecode labels are offset. Every patch site is found by instruction pattern, and labels are captured dynamically from the disassembly instead of hard-coded addresses, so both builds are supported (see `version.json`).

Other builds (for example, another fan translation or the Japanese original) fail the SHA-256 check and are **rejected without overwriting anything**.
If you are unsure which build you have, check the SHA-256 of `rance7.ain` first. You can also restore the original through `Steam → Verify integrity of game files` before building.

## Usage

1. Place this folder inside the game installation directory, alongside `Rance7.exe` (for example, `<Steam>\steamapps\common\Sengoku Rance\rance7-mod\`).
2. Obtain `alice.exe` from alice-tools 0.13.0 (see `tools/README.md`, currently in Chinese) and put it in this folder.
3. Confirm that the game's `rance7.ain` is an original build with one of the hashes in the table above.
4. Edit `items_config.txt`: one item ID per line; text after `#` is a comment. The file may be saved as UTF-8 or ANSI/GBK.
5. Double-click `build_config.bat` (Python 3.8+ is required, with `py -3` or `python` available on `PATH`). Success is reported as `VERIFY OK` and `Build OK`.
   - The first run copies your original `rance7.ain` to `rance7.orig.ain` and generates `rance7.jam` by disassembling it.
   - Later builds start from `rance7.orig.ain`, regenerate the patched game file from your configuration, and install it into the game directory.
6. Start the game. After reaching the map, **open the Generals list once** to trigger stat recalculation.
7. To change the configuration: close the game, edit `items_config.txt`, run `build_config.bat` again, then restart the game.

If you do not want to place this folder inside the game directory, point `RANCE7_GAME` at the game directory or pass `--game=<game-directory>` to `build_config.bat`.

## Item reference

### Battle (`F991 合戦／戦闘計算`)

The whitelist at the entry of `F930 アイテム確認` reports the configured IDs as “owned”. It only applies to records carrying the player-side marker (field 72 = 2359). That marker is written by `F1014` (player deployment registration) and `F1068` (stat calculation), so **enemy units do not receive these effects**.

- Items 31, 58 (×1.2), 59, 60, 61 (+50), 63 (+100), 65 (−50), 69 (−50% against monsters), and the related entries keep their original values.
- Item 68 (battle time): the original grants +5 per equipped character; this mod applies it once for the whole player side. It is commented out in the default configuration.

### Stats (`F1068 状態計算`)

- The original check against equipment slot 53 is changed to a check for the player side. Any listed item ID grants its effect to every player-side character.
- The technique-count cap is raised from 6 to 9; otherwise the +2 from item 40 would be clipped.
- Items 33/34/35 share one OR-chain. Enabling any one of them grants all player-side characters +1 in each of the listed stats.

### Battle start and global effects

- Item 70: during player deployment registration (`F1014`), every player-side participant receives barrier field `[73]=1`. Enemy records are not touched.
- Item 49 (undying): the original equipment-slot check is rewritten to apply to every player-side character.
- Items 56/57: the equipment-slot checks in `F892 必要国力取得` are rewritten for all player-side generals (required national power per general −2 / −4).
- Items 46/47/48: `F988` originally also required battle type `== 1/3/7`. That gate is neutralised to always true, so the +50% affinity bonus works in any battle.

### Per turn (`F801` turn-start processing)

- Items 51/52/53/54: originally `アイテム保有者番号(n)` granted these effects only to the holder. The patch iterates over the entire player roster instead.
- Item 85 (Beckoning Cat): the holder requirement and the `[8]=1` “cannot act” write are removed; the `+1 soldier per unit per turn` effect remains.
- Item 50: originally only the equipped character could act again. The patch scans all player-side characters each turn and clears `[8]` for every unit that has already acted, giving everyone one extra action per turn.

### Duels (`F992 物理計算` / `F993 魔法計算`)

The duel formula uses level difference, affinity, and multipliers; it does not read the ATK/DEF fields. Before the final damage value `aa3` is returned, this mod adds:

- When the attacker is player-side and item 58 is configured: ×1.2; item 61: +50; item 63: +100.
- When the defender is player-side and item 65 is configured: −50; item 66: −100; item 67: ×50%.

## Restoring the original game

- Easiest: with the game closed, copy `rance7.orig.ain` over the game directory's `rance7.ain`.
- Alternatively, use the first-install backup `rance7.ain.bak` the same way.
- To disable a single item, remove its line from `items_config.txt` and run `build_config.bat` again.

## How it works

- [alice-tools](https://github.com/nunuhara/alice-tools) `alice.exe ain dump` and `ain edit` convert between `.ain` binaries and textual `.jam` disassembly.
- `build_config.py` uses the `rance7.jam` dumped from `rance7.orig.ain` as its base, selects patches according to `items_config.txt`, rewrites the bytecode with pattern matching, and assembles the result as `rance7.cfg.ain`.
- Key design points:
  - **Whitelist plus marker**: at the entry of `F930`, an item returns 1 only when `it` is configured and the record has `[72]==2359`. Entry guards for `iic==0`, `iic>=38`, and `ii>=17` protect special callers from out-of-range indexing (otherwise the VM raises a `REF` error).
  - **Enemy isolation**: player-side deployment copies receive `[72]=2359` and `[73]=1` only from `F1014` (which walks the player roster). `F1068` only tags records where `ii2` is the player faction.
  - **Stack VM balance**: branch rewrites use complete `IFZ/IFNZ + PUSH 1 + JUMP` sequences so both paths leave the stack balanced; otherwise the game shows a Sys42VM error.
  - **Stat refresh**: a `CALLFUNC フラグ調整` hook is inserted at the start of `F3764` (Generals list); without it, cached stats in existing saves would not be recalculated.
- See [`docs/技术说明.md`](docs/技术说明.md) for detailed technical notes (currently written in Chinese).

## Known limitations and caveats

- **Only the two AIN builds listed above are supported.** A later Steam update or a different localization is detected as unknown and rejected without overwriting the game file.
- **Restarting the game may be required.** Stats cached in existing saves are recalculated when you open the Generals list. Back up `SaveData` first.
- Some changes affect action or turn processing (item 50, per-turn items 51–54 and 85) and carry more risk. Remove the corresponding lines if you do not want them. The default configuration enables item 50; review the risky entries before your first build.
- Backups and intermediate build products (`rance7.jam`, `*.ain`, `rance7.cfg.jam`, and so on) must **not** be committed to GitHub (they are listed in `.gitignore`).
- Other Chinese localizations, the Japanese original, and English releases are not guaranteed to work.
- **Validation status**: both supported AIN builds have passed clean builds and post-build self-checks. The updated (Steam) build was confirmed to launch to the title screen in the real game; individual in-game effects still need confirmation in your own save.

## Building and self-checks

- After each successful build, `build_config.py` dumps the output with alice-tools for verification (`VERIFY OK`). It checks for the F930 guards, F1014 marker/barrier writes, F1068 rewrites, the F3764 hook, and F801 per-turn loops. Verification runs **before installation**, so a failure does not overwrite the game file.
- The script records the output hash in `last_build.sha256`. If the game directory's AIN is neither an original build nor the previous output of this tool, the build refuses to continue, protecting against overwriting a changed game file after a Steam update.
- Individual patches can be disabled with environment variables for troubleshooting: `R7_BARRIER=0`, `R7_REFRESH=0`, `R7_TURN=0`, `R7_CAT=0`, `R7_REGA=0`, `R7_DOG=0`, `R7_DUEL=0`, `R7_ALLBATTLE=0`, and `R7_BATTLE_ITEMS=0`.
- The temporary file `rance7.cfg.jam` is about 17 MB and can be deleted.

## License and disclaimer

- The original scripts and documentation in this repository are released under the MIT License (see `LICENSE`).
- No game data (`.ain`, `.jam`, `.ald`, saves) or `alice.exe` is included. `Sengoku Rance` and its game data are the property of AliceSoft; you must own a legitimate copy of the game.
- Modifying bytecode carries risk (corrupted saves, crashes, or breakage after game updates). Back up your saves before use; the authors accept no liability for any loss.
