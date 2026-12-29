# v23 — pending normal development

Based on green v22 build 2059 (c48ea4ee529a07f2cfeb8a387ede77b55ccbba3d). Animation experiments remain entirely separate.

Pending: `features/v179/apply-v179-v23-wand-supply-connections.py` after the v22 overlays. Offhand selects material, normal inventory and backpacks are debited first, offhand last. Resolve actual neighboring glass pane/bar/fence/wall/stair connections at placement while retaining claim checks and transactional material conservation. Before the regular v23 build, wire the new overlay into the normal 1.7.9 build path, add loaded-world regressions (one offhand selector + inventory/backpack, connected glass endpoints, undo and conservation), and validate against actual generated sources. No v23 build requested yet.

## Additional requests (pending implementation)

- Actions Wheel: add configurable `OPEN ARMOR UPGRADES` action opening an upgrade management inventory for the actual equipped power armor, without requiring an Armor Station. Reuse the existing upgrade admission rules, tier limits, installation/removal logic and server-side ownership checks. Never copy or duplicate armor/upgrades. Verify removal, inventory-full handling, multiplayer and all MK tiers before delivery.
- Actions Wheel: reduce label font size and fit long labels within each sector, preserving legibility and all existing actions/preferences. Test different GUI scales and action counts.

Do not start a regular v23 build until user approves the animation experiment. These additions are requirements, not yet implemented.

## Potion Cell (pending implementation)

- English display name `Potion Cell`; capacity 256,000 individual potion items (256k), not a limit of 256,000 types. Dedicated potion-only admission: vanilla Potion, Splash Potion, and Lingering Potion, including custom effects and compatible modded variants where identifiable as potion items. No ordinary bottles, enchanted books, equipment, or unrelated items.
- Dedicated cell must receive eligible potion insertions first in a mixed Drive or across a connected storage network, independent of physical slot/attachment order. Normal storage may receive overflow only according to its existing eligibility rules. Keep Enchanting Cell priority for books unchanged. Ensure preview and committed insertion agree, including importer, terminal, cables and automation.
- Preserve exact potion item identity and all data components (effects, strength, duration, splash/lingering distinction, names, custom effects); support persistence, removal/reinsertion, extraction, and full capacity without data loss. Do not reduce potion identity to the base item ID. Use existing exact descriptor/storage indexing, with per-cell capacity and admission; avoid global scans/sorting per tick, preserve existing cell save compatibility and performance.
- Add distinctive potion-themed cell texture matching the other specialized cells, English name/tooltip, recipe and creative/JEI visibility. Test mixed normal/equipment/enchanting/potion drive in both insertion orders, 256,000 capacity boundary, exact effect roundtrip, full/absent dedicated cell, reload and conservation.

This feature belongs exclusively to regular v23. No implementation build or merge into animation experiments until requested.
