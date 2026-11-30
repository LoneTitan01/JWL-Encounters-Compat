# JWL-Encounters-Compat
A compatability patch between the weapons added by Encounters Overhaul, Act Two Expansion, and JWL Soul Crafting.

Requires JWL Crafting Framework, JWL Soul Smithing, Encounters Overhaul and Act Two Expansion. Load it after all four.

## What it adds

| Weapons | Upgrade |
| --- | --- |
| 10 Encounters Overhaul copies of vanilla weapons that JWL already upgrades | The existing JWL upgrade, at JWL's own cost. JWL's later tiers then apply as normal. |
| 6 other Encounters Overhaul weapons and 25 Act Two Expansion weapons | A copy of the weapon with +1 enchantment per upgrade, up to +3 |

Encounters Overhaul's Sickle of BOOOAL, Revitalizing Warpick and Thorn Blade copy vanilla weapons too, but JWL has no
upgrade for them, so they are treated as new weapons.

Upgrade costs for new weapons follow the resulting enchantment, as JWL's tiers do:

| Result | Rarity | Hammer | Soul Coins |
| --- | --- | --- | --- |
| +1 | Rare | `UNI_Smithing_Hammer_UC` | 1 |
| +2 | VeryRare | `UNI_Smithing_Hammer_RR` | 2 |
| +3 | Legendary | `UNI_Smithing_Hammer_VR` | 3 |

Not upgraded: plain enchanted enemy gear, Encounters Overhaul's legacy `AE_` duplicates, the Act Two Expansion sun
longsword (already Legendary +3) and its non-magical minotaur greatclub.

## Building

Set the paths in `build.yaml` and extract JWL Soul Smithing to `examples/JWL Soul Smithing` (git-ignored), then:

```powershell
python generate.py   # rewrites the stats, recipes and root templates in JWL_Encounters_Compat/
python build.py      # packs Packages/JWL_Encounters_Compat.pak and .zip
```

Upgraded items are identified by their stat names and template ids, so do not rename them or change the namespace in
`generate.py` once the mod is in use.
