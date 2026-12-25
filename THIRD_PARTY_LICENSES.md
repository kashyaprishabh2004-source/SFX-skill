# Licensing and provenance

Audit date: 2026-12-26. The root MIT license applies to original project software and documentation only, to the extent the contributors own the rights. Imported audio, metadata, dependencies and model files retain their upstream terms. No blanket relicensing is intended.

| Collection | Audio files | Evidence | Status |
|---|---:|---|---|
| Wyzowl | 320 | https://github.com/wyzowl/sfx-kit and https://wyzowl.com/sfx-kit/; bundled CC0 text | Publisher declaration checked |
| DAEDAL | 100 | https://daedal.art/resources/whoosh-library/; bundled CC0 notice | Publisher declaration checked |
| Kenney Digital | 62 | https://kenney.nl/assets/digital-audio; bundled CC0 notice | Bundled notice checked |
| Kenney Impact | 128 | https://kenney.nl/assets/impact-sounds; bundled CC0 notice | Bundled notice checked |
| Kenney UI | 51 | https://kenney.nl/assets/ui-audio; bundled CC0 notice | Bundled notice checked |
| Owlish | 161 | https://opengameart.org/content/sound-effects-pack; SOURCE.txt | OwlishMedia page lists CC0. Exact archive mapping pending |
| 800 Game SFX | 178 | https://untamedpixels.itch.io/gamesoundeffects; LICENSES.txt with source IDs | Publisher page and bundled declaration checked; individual sources pending |
| Freesound excerpts | 6 | phase2/sounds.json with creator, URL and hash | All six source-page CC0 declarations confirmed (see evidence below) |
| Project demo sounds | 4 | scripts/generate_demo.py | Original synthetic demos as documented |

Total: 1,010 audio paths (not a new uniqueness or acoustic-quality test). See [original notices](assets/sfx_library/licenses/), [manifest](assets/sfx_library/manifest.json), [source registry](assets/sfx_library/sources.json), and [Freesound provenance](assets/sfx_library/phase2/sounds.json). CC0 legal text: https://creativecommons.org/publicdomain/zero/1.0/legalcode.

Publisher declarations do not establish file-by-file identity or clear all third-party rights. Do not rely on pending entries for redistribution until original source, license, and file identity are checked. Preserve all notices. Report discrepancies through GitHub issues without uploading disputed assets.

External Python packages, FFmpeg and downloaded CLIP model/tokenizer are not relicensed by this project. Check their upstream licenses and the actual Docker distribution before redistribution. Model source: https://huggingface.co/Xenova/clip-vit-base-patch32. Dependency and container license inventory remains pending.

## Follow-up evidence — 2026-12-21

The four previously pending Freesound source pages explicitly display Creative Commons 0:
- RoofDog, Apple Biting and Chewing: https://freesound.org/people/RoofDog/sounds/79243/
- Antwash, Drink Pouring: https://freesound.org/people/Antwash/sounds/118559/
- freemaster2, Sizzling in a wok: https://freesound.org/people/freemaster2/sounds/402380/
- Iman.Media, Chopping Carrots: https://freesound.org/people/Iman.Media/sounds/850287/

Owlish secondary evidence: https://getassetpack.com/creator/OwlishMedia lists Sound Effects Pack as CC0; https://uncommonear.com/creators/owlishmedia lists 154 CC0 tracks. Neither establishes identity of all 161 bundled files. Primary page checked on 2026-12-26. Game800 individual source mapping and binary provenance remain pending. No assets were removed or relicensed. Do not represent this audit as complete legal clearance.

## Automated checks

See [source audit](assets/sfx_library/source_audit.json) for all 32 Game800 source groups and Owlish category counts. Run `python scripts/verify_assets.py` to compare indexed files with recorded SHA-256 hashes and check declared licenses. `--strict` fails while the 339 pending files remain. This is not a legal clearance tool. See [replacement plan](REPLACEMENT_PLAN.md). The four demo hashes are excluded. CI execution results must be checked separately.

## Source checks on 2026-12-26

[OwlishMedia](https://opengameart.org/content/sound-effects-pack) lists CC0 for Owlish Media Sound Effects.zip. Five linked Game800 pages also list CC0, covering 19 manifest mappings.

- [Group 05](https://opengameart.org/content/4-atmospheric-ghostly-loops) (4 entries)
- [Group 08](https://opengameart.org/content/loopable-dungeon-ambience) (1 entries)
- [Group 30](https://opengameart.org/content/512-sound-effects-8-bit-style) (10 entries)
- [Group 51](https://opengameart.org/content/25-cc0-mud-sfx) (3 entries)
- [Group 71](https://opengameart.org/content/rain-loopable) (1 entries)

The remaining 27 Game800 groups lack confirmation in this pass. No archive-to-file identity comparison was completed for either pack. All 339 entries stay pending.

## Optional local subset

From the repository root run `python scripts/subset.py output-subset`, then `sfx-skill edit input.mp4 --library output-subset`. Choose a fresh destination with an existing parent. This copies 661 base files plus six excerpts, checks SHA-256 and preserves licence notices. The copied audit describes the full repository. Source links in that document are relative to the original checkout. The subset excludes both pending collections and demo files. It does not change the default library or grant legal clearance.
