# Licensing and provenance

Audit date: 2026-12-21. The root MIT license applies to original project software and documentation only, to the extent the contributors own the rights. Imported audio, metadata, dependencies and model files retain their upstream terms. No blanket relicensing is intended.

| Collection | Audio files | Evidence | Status |
|---|---:|---|---|
| Wyzowl | 320 | https://github.com/wyzowl/sfx-kit and https://wyzowl.com/sfx-kit/; bundled CC0 text | Publisher declaration checked |
| DAEDAL | 100 | https://daedal.art/resources/whoosh-library/; bundled CC0 notice | Publisher declaration checked |
| Kenney Digital | 62 | https://kenney.nl/assets/digital-audio; bundled CC0 notice | Bundled notice checked |
| Kenney Impact | 128 | https://kenney.nl/assets/impact-sounds; bundled CC0 notice | Bundled notice checked |
| Kenney UI | 51 | https://kenney.nl/assets/ui-audio; bundled CC0 notice | Bundled notice checked |
| Owlish | 161 | https://opengameart.org/content/sound-effects-pack; SOURCE.txt | Upstream access blocked; verification pending |
| 800 Game SFX | 178 | https://untamedpixels.itch.io/gamesoundeffects; LICENSES.txt with source IDs | Publisher page and bundled declaration checked; individual sources pending |
| Freesound excerpts | 6 | phase2/sounds.json with creator, URL and hash | Upstream CC0 confirmed for IDs 145774 and 125521; remaining four pending |
| Project demo sounds | 4 | scripts/generate_demo.py | Original synthetic demos as documented |

Total: 1,010 audio paths (not a new uniqueness or acoustic-quality test). See [original notices](assets/sfx_library/licenses/), [manifest](assets/sfx_library/manifest.json), [source registry](assets/sfx_library/sources.json), and [Freesound provenance](assets/sfx_library/phase2/sounds.json). CC0 legal text: https://creativecommons.org/publicdomain/zero/1.0/legalcode.

Publisher declarations do not establish file-by-file identity or clear all third-party rights. Do not rely on pending entries for redistribution until original source, license, and file identity are checked. Preserve all notices. Report discrepancies through GitHub issues without uploading disputed assets.

External Python packages, FFmpeg and downloaded CLIP model/tokenizer are not relicensed by this project. Check their upstream licenses and the actual Docker distribution before redistribution. Model source: https://huggingface.co/Xenova/clip-vit-base-patch32. Dependency and container license inventory remains pending.
