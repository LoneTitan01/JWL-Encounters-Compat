"""Generate the JWL Soul Smithing upgrades for Encounters Overhaul and Act Two Expansion weapons.

Any weapon that is not listed in a mod's clones or skipped tables is treated as a new weapon
and gets its own upgrades up to +3.

Usage: python generate.py
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import subprocess
import tempfile
from uuid import UUID, uuid5
import xml.etree.ElementTree as ET

from config import JWL_PUBLIC, MODULE, SOURCE, setting

NAMESPACE = UUID('4c5a0b86-5f0c-4b7e-9a55-6d1f2f7c8e31')  # Never change: saves store the template ids.
EXAMPLES = setting('mod_examples')
DIVINE = setting('divine')
STATS = Path('Stats/Generated')
RARITIES = ('Common', 'Uncommon', 'Rare', 'VeryRare', 'Legendary')
# Resulting enchantment -> (rarity, hammer, soul coins), matching JWL's own tiers.
TIERS = {
    1: ('Rare', 'UNI_Smithing_Hammer_UC', 1),
    2: ('VeryRare', 'UNI_Smithing_Hammer_RR', 2),
    3: ('Legendary', 'UNI_Smithing_Hammer_VR', 3),
}
MAX_ENCHANTMENT = 3
VANILLA = [EXAMPLES / p / STATS / 'Data/Weapon.txt' for p in (
    'BG3 Reference/Public/Shared', 'BG3 Reference/Public/SharedDev',
    'BG3 Gustav Reference/Public/Gustav', 'BG3 Gustav Reference/Public/GustavDev',
)]


@dataclass(frozen=True)
class Mod:
    tag: str
    public: Path
    clones: dict[str, str]    # weapon -> vanilla weapon whose JWL upgrade it receives
    skipped: dict[str, str]   # weapon -> reason


MODS = (
    Mod('EO', EXAMPLES / 'Encounters Overhaul/Public/EncountersOverhaul', clones={
        'EO_Ambusher_Shortsword': 'MAG_Ambusher_Shortsword',
        'EO_BlightBringer_Shortbow': 'MAG_BG_BlightBringer_Shortbow',
        'EO_Blindside_Shortsword': 'MAG_Blindside_Shortsword',
        'EO_Bonded_Shocking_Warhammer': 'MAG_Bonded_Shocking_Warhammer',
        'EO_Fire_HeatOnWeaponDamage_Battleaxe': 'MAG_Fire_HeatOnWeaponDamage_Battleaxe',
        'EO_Harpers_Harmonizing_Rapier': 'MAG_Harpers_Harmonizing_Rapier',
        'EO_Infernal_Hellbeard_Halberd': 'MAG_Infernal_Hellbeard_Halberd',
        'EO_Shadow_Shortsword': 'MAG_Shadow_Shortsword',
        'EO_Slicing_Shortsword': 'MAG_Slicing_Shortsword',
        'EO_StrongString_Longbow': 'MAG_StrongString_Longbow',
    }, skipped={
        **dict.fromkeys(('EO_WPN_Light_Warhammer_2', 'EO_WPN_Light_Greataxe_1', 'EO_WPN_Light_Shortbow_1',
                         'EO_WPN_Scimitar_2', 'EO_WPN_Artificer_Crossbow'), 'plain enchanted enemy gear'),
        **dict.fromkeys(('AE_MAG_SkullLords_Quarterstaff', 'AE_WPN_Warhammer_2', 'AE_WPN_Greataxe_1',
                         'AE_WPN_Shortbow_1', 'AE_WPN_Scimitar_2', 'AE_WPN_Trident_Allip',
                         'AE_WPN_Artificer_Crossbow'), 'legacy duplicate nothing places any more'),
    }),
    Mod('ATE', EXAMPLES / 'Act Two Expansion/Public/ActTwoExpansion_41ec643a-e2ad-e69d-52c2-920a6f4a98ad',
        clones={}, skipped={
            'CHI_MAG_WPN_Longsword_Sun': 'already Legendary +3',
            'CHI_WPN_Minotaur_Greatclub_1': 'non-magical NPC weapon',
        }),
)

Entries = dict[str, tuple[str, dict[str, str]]]


def parse(path: Path) -> Entries:
    entries: Entries = {}
    text = path.read_text(encoding='utf-8-sig')
    for name, body in re.findall(r'^new entry "([^"]+)"\s*\n(.*?)(?=^new entry |\Z)', text, re.M | re.S):
        parent = re.search(r'^using "([^"]+)"', body, re.M)
        fields = dict(re.findall(r'^data "([^"]+)" "(.*)"', body, re.M))
        merge(entries, {name: (parent[1] if parent else '', fields)})
    return entries


def merge(base: Entries, extra: Entries) -> None:
    for name, (parent, fields) in extra.items():
        if parent == name and name in base:  # an entry that patches itself
            base[name] = (base[name][0], {**base[name][1], **fields})
        else:
            base[name] = (parent, fields)


def resolve(name: str, entries: Entries) -> dict[str, str]:
    if name not in entries:
        raise SystemExit(f'ERROR: unknown weapon stat {name}')
    parent, fields = entries[name]
    return {**(resolve(parent, entries) if parent else {}), **fields}


def jwl_recipes() -> dict[str, tuple[list[str], str]]:
    """Base weapon -> (ingredients, upgraded stat)."""
    recipes = {}
    text = (JWL_PUBLIC / STATS / 'ItemCombos.txt').read_text(encoding='utf-8-sig')
    for block in re.split(r'^new ItemCombination "', text, flags=re.M)[1:]:
        objects = re.findall(r'^data "Object \d" "([^"]+)"', block, re.M)
        recipes[objects[1]] = (objects, re.search(r'^data "Result 1" "([^"]+)"', block, re.M)[1])
    return recipes


def recipe(name: str, hammer: str, weapon: str, coins: int, result: str) -> str:
    lines = [f'new ItemCombination "{name}"',
             'data "Type 1" "Object"', f'data "Object 1" "{hammer}"', 'data "Combine 1" "Base"',
             'data "Transform 1" "None"',
             'data "Type 2" "Object"', f'data "Object 2" "{weapon}"', 'data "Transform 2" "Consume"']
    for slot in range(3, 3 + coins):
        lines += [f'data "Type {slot}" "Object"', f'data "Object {slot}" "GLO_SoulCoin"',
                  f'data "Transform {slot}" "Consume"']
    lines += ['', f'new ItemCombinationResult "{name}_1"', 'data "ResultAmount 1" "1"',
              f'data "Result 1" "{result}"', f'data "PreviewStatsID" "{result}"', f'data "PreviewIcon" "{result}"']
    return '\n'.join(lines) + '\n'


def load_template(mod: Mod, guid: str) -> ET.ElementTree:
    folder = mod.public / 'RootTemplates'
    for path in folder.rglob(f'{guid}.lsx'):
        return ET.parse(path)
    for path in folder.rglob(f'{guid}.lsf'):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / 'template.lsx'
            result = subprocess.run([str(DIVINE), '-g', 'bg3', '-a', 'convert-resource', '-s', str(path),
                                     '-d', str(out)], capture_output=True, text=True)
            if not out.is_file():
                raise SystemExit(f'ERROR: could not convert {path}:\n{result.stdout}{result.stderr}')
            return ET.parse(out)
    raise SystemExit(f'ERROR: no root template {guid} in {folder}')


def retarget(tree: ET.ElementTree, guid: str, stat: str) -> ET.Element:
    """The source item's template under a new id, as JWL does, so name, icon and visuals carry over."""
    objects = tree.findall('.//node[@id="GameObjects"]')
    if len(objects) != 1:
        raise SystemExit(f'ERROR: expected one template for {stat}, found {len(objects)}')
    node = objects[0]
    for key, value in (('MapKey', guid), ('Name', stat), ('Stats', stat)):
        node.find(f'attribute[@id="{key}"]').set('value', value)
    comment = node.find('attribute[@id="DevComment"]')
    if comment is not None:
        node.remove(comment)
    return node


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def main() -> None:
    vanilla: Entries = {}
    for path in VANILLA:
        merge(vanilla, parse(path))
    jwl = parse(JWL_PUBLIC / STATS / 'Data/Weapon.txt')
    recipes = jwl_recipes()
    public = SOURCE / 'Public' / MODULE
    weapons, combos = [], []

    for mod in MODS:
        own = parse(mod.public / STATS / 'Data/Weapon.txt')
        missing = (set(mod.clones) | set(mod.skipped)) - set(own)
        if missing:
            raise SystemExit(f'ERROR: {mod.tag} no longer defines {sorted(missing)}')
        entries = {**vanilla, **own}
        tree = None
        for name in own:
            if name in mod.skipped:
                print(f'{mod.tag:4}{name:40}skipped: {mod.skipped[name]}')
                continue
            if name in mod.clones:
                objects, result = recipes[mod.clones[name]]
                if result not in jwl:
                    raise SystemExit(f'ERROR: JWL does not define {result}')
                combos.append(recipe(f'JWLEC_{name}_to_JWL', objects[0], name, objects.count('GLO_SoulCoin'), result))
                print(f'{mod.tag:4}{name:40}existing JWL upgrade: {result}')
                continue

            fields = resolve(name, entries)
            boosts, rarity = fields['DefaultBoosts'], fields['Rarity']
            match = re.search(r'WeaponEnchantment\((\d+)\)', boosts)
            enchantment = int(match[1]) if match else 0
            if enchantment >= MAX_ENCHANTMENT:
                raise SystemExit(f'ERROR: {name} is already +{enchantment}; list it as skipped')
            previous, summary = name, []
            for step, level in enumerate(range(enchantment + 1, MAX_ENCHANTMENT + 1), 1):
                tier_rarity, hammer, coins = TIERS[level]
                rarity = max(rarity, tier_rarity, key=RARITIES.index)
                stat = f'JWLEC_{name}_UP{step}'
                guid = str(uuid5(NAMESPACE, stat))
                upgraded = (boosts.replace(match[0], f'WeaponEnchantment({level})') if match
                            else f'WeaponEnchantment({level});{boosts}')
                weapons.append(f'new entry "{stat}"\ntype "Weapon"\nusing "{name}"\n'
                               f'data "RootTemplate" "{guid}"\ndata "Rarity" "{rarity}"\n'
                               f'data "DefaultBoosts" "{upgraded}"\n')
                combos.append(recipe(f'JWLEC_{name}_to_UP{step}', hammer, previous, coins, stat))
                source = load_template(mod, fields['RootTemplate'])
                node = retarget(source, guid, stat)
                if tree is None:
                    tree = source
                else:
                    tree.find('.//node[@id="Templates"]/children').append(node)
                previous = stat
                summary.append(f'+{level} {rarity}')
            print(f'{mod.tag:4}{name:40}' + ' -> '.join(summary))
        ET.indent(tree, '\t')
        write(public / 'RootTemplates' / f'{mod.tag}_upgrades.lsx',
              '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(tree.getroot(), encoding='unicode') + '\n')

    write(public / STATS / 'Data/Weapon.txt', '\n'.join(weapons))
    write(public / STATS / 'ItemCombos.txt', '\n'.join(combos))
    print(f'{len(weapons)} upgraded weapons, {len(combos)} recipes')


if __name__ == '__main__':
    main()
