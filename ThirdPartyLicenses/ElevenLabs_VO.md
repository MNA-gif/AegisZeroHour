# Voice-over (VO_*) · ElevenLabs text-to-speech

All 75 recordings in `Content/Aegis/Audio/VO/<Speaker>/VO_<Speaker>_<nn>` (sources: `Tools/Content/Audio/VO/*.mp3`)
were generated on 20.12.2026 with ElevenLabs text-to-speech (model eleven_v4) on the account owner's paid Starter plan.
Paid plans grant a commercial licence for the generated audio; the voices are ElevenLabs library voices.
The line texts, speaker and voice per file are in `Tools/Content/vo_lines.json`.

| Character | ElevenLabs voice | Files |
|---|---|---|
| Valkyrie (suit AI) | Ayse | VO_Valkyrie_01..10 |
| Emre | Efe | VO_Emre_01..46 |
| Vural (radio) | Seyfullah Kartal | VO_Vural_01..08 |
| Kaelen | Yavuz Türkmen | VO_Kaelen_01..04 |
| Malik | Arif Yaşaroğlu | VO_Malik_01..03 |
| Guard (log entries) | HAKAN | VO_Guard_01..02 |
| Terminal | Busra | VO_Terminal_01..02 |

## Player hurt sounds (20.12.2026)

Generated the same way with Kaelen's voice (Yavuz Türkmen), 6 takes (~170 credits); raw takes in
`Tools/Content/Audio/Player/takes/*.mp3`. Each take held two grunts, `Tools/Content/trim_vo.py` split and trimmed them:
`Content/Aegis/Audio/Player/VO_Kaelen_Hurt_01..06`, `VO_Kaelen_HurtHeavy_01..04`, `VO_Kaelen_LowBreath_01`.
