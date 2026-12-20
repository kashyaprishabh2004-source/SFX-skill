# 1,000 sound acquisition plan — not a completed library
Publisher-declared CC0: Wyzowl (320) and DAEDAL whoosh (100). Kenney packs (410 total) have secondary evidence; verify official archive notices before import. Gross candidate count 830, not deduplicated. Remaining target 170: 70 food recordings, 25 fire, 35 water/ice, 20 footsteps and 20 ambience. Find individual CC0 recordings at Freesound or BigSoundBank and retain original license evidence. Replace duplicates and rejected sounds until 1,000 unique approved sounds exist. No external audio is included in this update. Four existing synthetic demo sounds remain.

Download and extract each pack manually. Inspect its license and listen to sounds. Import with:

    python scripts/import_library.py /path/to/extracted --source https://example.org/pack --license-file /path/to/LICENSE.txt --confirm-cc0

Use the actual source URL. For individual recordings, import separately with their own license notice. The importer checks audio metadata and exact byte duplicates; it does not establish legal ownership, perceptual uniqueness or audio quality. Imported files can be referenced by relative path in manual cue JSON; automatic selection of imported files is not implemented. Do not upload restricted sounds. CC0 reference: https://creativecommons.org/publicdomain/zero/1.0/

## 1,000 imported SFX update
1,000 SHA-256-distinct imported WAV/OGG files plus four demo sounds. Includes 161 Owlish and 178 selected 800 Game Sound Effects files. Game pack bundled CC0 declaration and source IDs retained; upstream licenses not independently rechecked. Exact file hash deduplication is not acoustic deduplication. Food-specific coverage and listening review remain incomplete. Local mode detects cuts/motion; semantic selection requires configured vision mode.
