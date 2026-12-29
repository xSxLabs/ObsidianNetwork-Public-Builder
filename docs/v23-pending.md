# v23 — pending normal development

Based on green v22 build 2059 (c48ea4ee529a07f2cfeb8a387ede77b55ccbba3d). Animation experiments remain entirely separate.

Pending: `features/v179/apply-v179-v23-wand-supply-connections.py` after the v22 overlays. Offhand selects material, normal inventory and backpacks are debited first, offhand last. Resolve actual neighboring glass pane/bar/fence/wall/stair connections at placement while retaining claim checks and transactional material conservation. Before the regular v23 build, wire the new overlay into the normal 1.7.9 build path, add loaded-world regressions (one offhand selector + inventory/backpack, connected glass endpoints, undo and conservation), and validate against actual generated sources. No v23 build requested yet.

## Additional requests (pending implementation)

- Actions Wheel: add configurable `OPEN ARMOR UPGRADES` action opening an upgrade management inventory for the actual equipped power armor, without requiring an Armor Station. Reuse the existing upgrade admission rules, tier limits, installation/removal logic and server-side ownership checks. Never copy or duplicate armor/upgrades. Verify removal, inventory-full handling, multiplayer and all MK tiers before delivery.
- Actions Wheel: reduce label font size and fit long labels within each sector, preserving legibility and all existing actions/preferences. Test different GUI scales and action counts.

Do not start a regular v23 build until user approves the animation experiment. These additions are requirements, not yet implemented.
