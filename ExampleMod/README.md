# Example / Template Mod — New Classes and New Items

This is the **example / template mod** for Knight of Lodis Mod Studio, built for the stock **Knight of Lodis Recomp 1.5.0** and *Tactics Ogre: The Knight of Lodis* (USA ROM, SHA-1 `85a46320a31f16f5c6dda27fc094edd078dbe43d`).

It adds **4 new playable classes** (slots `60–63`) and **8 new items** (slots `192–199`) without replacing vanilla content. Every change is **data-only**—no game code is modified—and comes from [`projects/ExampleMod.json`](../projects/ExampleMod.json). Open that project in the studio, edit anything you like, and press **Build patch** to generate your own `.ips`/`.bps`; rebuilding untouched reproduces `NewClassesAndItems.ips` byte for byte.

## Files

| File | Description |
|---|---|
| `NewClassesAndItems.ips` | Main patch (70,659 bytes, SHA-1 `286b834fc985dfb7a7e06a150241bad29ebf91eb`; patched ROM SHA-1 `1144ee0a0f196f5959d1281751791dd02cdb0536`) |
| `NewClassesAndItems.bps` | BPS twin (72,905 bytes, SHA-1 `d1a337698ab19432a9418e394f30d47b678dca10`) |
| `screenshots/` | 24 in-game verification captures |
| `technical/` | Reverse-engineering notes, ROM offsets, and build reports (`REV7.md`, `BUILD.md`, `REPORT.md`, `final_report.txt`) |

## Install

1. Copy `NewClassesAndItems.ips` (or `.bps`) into your game's `mod\` folder (or use the studio's **Install into game** button):
   - **Windows:** `%APPDATA%\KnightOfLodisRecomp\mod\`
   - **macOS:** `~/Library/Application Support/KnightOfLodisRecomp/mod/`
   - **Linux:** `~/.local/share/KnightOfLodisRecomp/mod/`
2. Start the game (or select the patch under **Mod** on the setup screen / **Options > Enhancements > Mod**).
3. Modded runs use separate save files (`totkol-1144ee0a.sav` and `states-1144ee0a/`), leaving vanilla saves untouched. Save states are bound to the ROM hash and do not transfer between vanilla and modded. Remove the patch from `mod\` to return to the vanilla game.

## What is new

### 4 new classes — slots 60–63

| ID | Name | Template | HP (base + growth) | MP | STR | INT | AGI | Requirements |
|---|---|---|---|---|---|---|---|---|
| 60 | **Spellblade** | Swordmaster | 118 + 6 | 16 + 5 | 18 + 4 | 20 + 5 | 20 + 5 | STR 95, AGI 111, *Book of Initiation* |
| 61 | **Templar** | Knight | 138 + 8 | 12 + 3 | 22 + 6 | 14 + 4 | 18 + 5 | STR 51, AGI 53, *Knight's Certificate* |
| 62 | **Berserker** | Valkyrie | 140 + 8 | 4 + 1 | 28 + 6 | 8 + 2 | 18 + 4 | None beyond class tree (like Soldier) |
| 63 | **Archmage** | Witch | 120 + 5 | 20 + 7 | 20 + 4 | 24 + 7 | 16 + 4 | MP 78, STR 90, INT 76, *The Pen and the Sword* |

- **Where to find them:** **Organize** → select unit → `R` → **Class**. The 4 new classes appear in the last two columns of the 18-cell class-change grid.
- **Class tree:** all 4 default to the **Male tree** (`+0x08 = 01`). To let any unit change into a new class regardless of current tree, set **Class tree** to **Both trees** in the studio.

### 8 new items — slots 192–199

| ID | Name | Template | Stats | Price | Shop tab |
|---|---|---|---|---|---|
| 192 | **Dawnblade** | Oracion | Sword, power 71, INT +8, Bane RES +5, Banish | 4,400 G | Weapons |
| 193 | **Thunderpike** | Zephyrus | 2H piercing, power 70, Earth RES +5, Wind element | 3,500 G | Weapons |
| 194 | **Astral Robe** | Spell Robe | Robe, PHYS DEF 12, Spell DEF 15, spell PWR +5, INT +5, PHYS RES +4 | 2,800 G | Armor |
| 195 | **Sage's Ring** | Amulet | Accessory, Spell DEF 20, INT +7 | 3,200 G | Accessories |
| 196 | **Earthshaker** | Sanscion | 2H hammer, power 76, Confusion, Earth element | 3,200 G | Weapons |
| 197 | **Frost Orb** | Dragon Gem | Accessory, weight 1, Spell DEF 12, INT +4 | 2,800 G | Accessories |
| 198 | **Storm Crest** | Cassowary Feather | Accessory, weight 1, Spell DEF 8, AGI +5 | 3,000 G | Accessories |
| 199 | **Ember Crest** | Firecrest | Accessory, weight 1, Spell DEF 8, STR +5 | 3,000 G | Accessories |

- **Where to find them:** all 8 are in **tier 0** shop stock, so the first shop sells them immediately (scroll down in Weapons for Earthshaker and in Accessories for Frost Orb, Storm Crest, and Ember Crest).

## Make it yours with Mod Studio

1. Start the studio (`Knight of Lodis Mod Studio.cmd` or `python studio.py` in the repository root).
2. Choose **Open → ExampleMod**.
3. Edit names, stats, requirements, prices, in-game descriptions, or shop tiers—or rename vanilla classes and items.
4. Click **Build patch** and **Install into game** to test your changes in Knight of Lodis Recomp.

## Verification & Technical Details

- In-game QA on stock 1.5.0 is documented in [`../QA-1.5.0-stock-game.md`](../QA-1.5.0-stock-game.md) (40 headless runs covering class grid/change, shop tabs, description boxes, and purchase flow; 24 captures in `screenshots/`).
- ROM layout, relocated tables (description bank, shop stock, character-name string pool for extended name IDs `489–1318`), and pointer-pool retargeting are documented in [`technical/REV7.md`](technical/REV7.md), [`technical/BUILD.md`](technical/BUILD.md), and [`technical/REPORT.md`](technical/REPORT.md).

## Limits and notes

- **Stock 1.5.0 limits:** max 4 new classes (`60–63`) and 8 new items (`192–199`); USA ROM only (`85a46320…`).
- **Graphics:** new classes reuse the Beast Tamer (class 22) mini-sprite on the class-change grid (their actual battle sprite and portrait still come from the template class you pick in **Appearance**); new items use their own slot icons (`192–199`).
- **Second-screen overlay name limit:** the last 3 new item slots (`197–199`) show a blank name in Recomp's optional second-screen item box (`screenshots/19-recomp-item-box-frost-orb-name-blank.png`). The game's own shop, menus, and description boxes show all names normally.
- **Description box truncation:** the game's in-shop description box shows the first two lines; the full description appears in Recomp's second-screen description card.
- **Not tested in QA:** equipping/battle effects for the new items, selling them, higher shop tiers (beyond starting shops), female class-change tree access, or Android.

## License

Licensed under the **PolyForm Noncommercial License 1.0.0** ([`../LICENSE`](../LICENSE)). Fan-made mod, not affiliated with or endorsed by Nintendo, Quest, Square Enix, or the Knight of Lodis Recomp authors; no ROM data is distributed.
