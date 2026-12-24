# Voice-over (VO_*) · ElevenLabs text-to-speech

The first 75 recordings in `Content/Aegis/Audio/VO/<Speaker>/VO_<Speaker>_<nn>` (sources: `Tools/Content/Audio/VO/*.mp3`)
were generated on 20.12.2026 with ElevenLabs text-to-speech (model eleven_v4) on the account owner's paid Starter plan.
Paid plans grant a commercial licence for the generated audio; the voices are ElevenLabs library voices.
The line texts, speaker and voice per file are in `Tools/Content/vo_lines.json`.

| Character | ElevenLabs voice | Files |
|---|---|---|
| Valkyrie (suit AI) | Ayse | VO_Valkyrie_01..10 |
| Emre | Efe | VO_Emre_01..46 |
| Vural (radio) | Seyfullah Kartal | VO_Vural_01..08 |
| Kaelen | Yavuz Türkmen | VO_Kaelen_01..04 |
| Malik | Arif Yaşaroğlu | VO_Malik_01..03 (processed by `make_dying_vo.py`, breaths from VO_Kaelen_LowBreath_01) |
| Guard (log entries) | HAKAN | VO_Guard_01..02 |
| Terminal | Busra | VO_Terminal_01..02 |

## Chapters 3 and 4 (23.12.2026)

140 more lines (Chapter 3 "Red Temple", Chapter 4 "Neon Abattoir", Emre's fight chatter), generated the same way (ElevenLabs flow
"AEGIS VO Chapter 3 and 4", eleven_v4, about 4,200 credits). Vural's lines 15..19 are spoken face to face, so they have `"radio": false` in
`vo_lines.json` and no radio effect. Steps: `decode_mp3.ps1`, `master_vo_py.py`, `import_new_vo.py`, `make_radio_fx.py`, `make_voice_table.py`.

| Character | ElevenLabs voice | Files |
|---|---|---|
| Emre | Efe | VO_Emre_47..144 |
| Kaelen | Yavuz Türkmen | VO_Kaelen_05..16 |
| Vural | Seyfullah Kartal | VO_Vural_09..19 |
| Valkyrie | Ayse | VO_Valkyrie_11..17 |
| Arkeolog | Dede Hasan | VO_Archaeologist_01..02 |
| Terminal | Busra | VO_Terminal_03..06 |
| Haddad | Aydıns | VO_Haddad_01..01 |
| Sterling | Volkan | VO_Sterling_01..03 |
| Kerem | Barkın | VO_Lantern_01..02 |

## Player hurt sounds (20.12.2026)

Generated the same way with Kaelen's voice (Yavuz Türkmen), 6 takes (~170 credits); raw takes in
`Tools/Content/Audio/Player/takes/*.mp3`. Each take held two grunts, `Tools/Content/trim_vo.py` split and trimmed them:
`Content/Aegis/Audio/Player/VO_Kaelen_Hurt_01..06`, `VO_Kaelen_HurtHeavy_01..04`, `VO_Kaelen_LowBreath_01`.

## Emre is choked, Chapter 4 (24.12.2026)

`Content/Aegis/Audio/SFX/Ch4/VO_Emre_Choke_01..02`: Emre's voice (Efe), eleven_v4, 2 takes (144 credits, flow `CYwEIWCTP44CTJVR7cWp`), cut by `make_emre_choke.py`.
