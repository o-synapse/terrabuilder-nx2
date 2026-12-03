#!/usr/bin/env python3
import shutil
import sys
from pathlib import Path

copy, patches = Path(sys.argv[1]), Path(sys.argv[2])
STEAM = "3b859a75165565703835b5fd34a0a05e289d4df4807ff8f15f5fd1ccc9a473bd"


def edit(rel: str, old: str, new: str) -> None:
    path = copy / rel
    text = path.read_text()
    if text.count(old) != 1:
        raise SystemExit(f"apply_steam_support: {rel}: expected text found {text.count(old)} times:\n{old}")
    path.write_text(text.replace(old, new))


shutil.copy2(patches / "SteamPatch.cs", copy / "scripts/patch_vanilla/SteamPatch.cs")

edit("scripts/patch_vanilla/Program.cs",
     'Require(Sha(terrariaBytes).StartsWith(CleanTerrariaPrefix), "Terraria.exe is not clean GOG 1.4.5.8");',
     'var steamInput = Sha(terrariaBytes) == SteamPatch.SteamTerrariaSha256; '
     'Require(steamInput || Sha(terrariaBytes).StartsWith(CleanTerrariaPrefix), '
     '"Terraria.exe is neither clean GOG 1.4.5.8 nor Steam Linux 1.4.5.8");')
edit("scripts/patch_vanilla/Program.cs",
     "TerrariaPatches.Apply(gameAsm, nxCrypto);",
     "if (steamInput) SteamPatch.Apply(gameAsm.MainModule); TerrariaPatches.Apply(gameAsm, nxCrypto);")

edit("terrabuilder_pkg/cli.py",
     '    if terraria_sha != GOG_1458["Terraria.exe"] or fna_sha != GOG_1458["FNA.dll"]:',
     f'    if terraria_sha not in (GOG_1458["Terraria.exe"], "{STEAM}") or fna_sha != GOG_1458["FNA.dll"]:')
print("Steam Linux 1.4.5.8 support applied")
