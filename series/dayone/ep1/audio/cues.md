# video_1 - soundtrack cue sheet

All sound is original: synthesized in numpy/scipy by `sfx_gen.py` / `instruments.py`, placed by `sfx.py` / `music.py`, mixed by `mix.py`. Voice = `audio/dialogue.wav`, gain only.

## Files
| file | content |
|---|---|
| `mix.wav` | final mix, 48 kHz, stereo, 24-bit, 30,745,600 samples = 640.533 s |
| `stem_voice.wav` / `stem_music.wav` / `stem_sfx.wav` | stems at mix gain (they sum to the mix before the limiter) |

## Master loudness (own BS.1770-4 meter)
- Integrated **-15.0 LUFS**, true peak **-1.2 dBTP**, LRA 7.5 LU, max momentary -6.9 LUFS, max short-term -10.3 LUFS
- Stems: voice -14.6 LUFS, music -34.0 LUFS, sfx -43.8 LUFS (master gain +12.17 dB on every stem)
- Limiter (4x oversampled look-ahead, ceiling -1.2 dBTP): max gain reduction 5.89 dB, active (>0.1 dB) on 7.99 % of samples, >0.5 dB on 3.40 %

ffmpeg ebur128 cross-check:
```
Summary:
  Integrated loudness:
    I:         -15.0 LUFS
    Threshold: -26.1 LUFS
  Loudness range:
    LRA:         7.5 LU
    Threshold: -36.1 LUFS
    LRA low:   -20.2 LUFS
    LRA high:  -12.7 LUFS
  True peak:
    Peak:       -1.2 dBFS
```

## Voice on top: per-scene loudness (LUFS, integrated per stem, at mix gain)
bed = music + sfx. margin = voice - bed over the shot. speech median / p10 = median and 10th percentile of the 400 ms momentary margin over windows centred on spoken words.

| scene | time s | voice | music | sfx | bed | margin LU | speech median LU | speech p10 LU |
|---|---|---|---|---|---|---|---|---|
| scene 1 | 0.00-66.41 | -16.0 | -35.6 | -48.1 | -35.3 | 19.3 | 19.4 | 14.3 |
| scene 2 | 66.41-90.30 | -17.3 | -36.8 | -46.2 | -36.3 | 19.0 | 19.8 | 15.5 |
| scene 3 | 90.30-147.12 | -16.8 | -36.3 | -47.3 | -36.0 | 19.2 | 18.9 | 13.7 |
| scene 4 | 147.12-172.98 | -14.6 | -34.1 | -48.7 | -33.9 | 19.4 | 19.3 | 14.0 |
| scene 5 | 172.98-207.54 | -14.1 | -33.6 | -43.9 | -33.2 | 19.1 | 18.8 | 14.0 |
| scene 6 | 207.54-250.70 | -14.7 | -34.2 | -45.9 | -33.9 | 19.2 | 19.1 | 14.0 |
| scene 7 | 250.70-288.42 | -14.1 | -33.5 | -43.5 | -33.1 | 19.1 | 19.6 | 14.2 |
| scene 8 | 288.42-311.95 | -12.3 | -31.8 | -41.7 | -31.4 | 19.1 | 21.0 | 15.2 |
| scene 9 | 311.95-339.56 | -12.9 | -32.4 | -39.1 | -31.6 | 18.6 | 18.7 | 12.5 |
| scene 10 | 339.56-370.58 | -14.6 | -34.0 | -48.0 | -33.9 | 19.3 | 18.1 | 13.4 |
| scene 11 | 370.58-411.21 | -14.2 | -33.7 | -44.1 | -33.4 | 19.1 | 20.5 | 14.0 |
| scene 12 | 411.21-442.71 | -16.8 | -36.3 | -47.5 | -36.0 | 19.2 | 19.8 | 14.3 |
| scene 13 | 442.71-470.87 | -14.7 | -34.2 | -45.9 | -33.9 | 19.2 | 20.1 | 13.0 |
| scene 14 | 470.87-499.26 | -13.1 | -32.6 | -44.0 | -32.3 | 19.2 | 20.0 | 14.6 |
| scene 15 | 499.26-523.41 | -16.3 | -35.8 | -43.3 | -35.1 | 18.8 | 20.1 | 13.6 |
| scene 16 | 523.41-557.42 | -14.1 | -33.6 | -42.0 | -33.0 | 18.9 | 20.0 | 14.7 |
| scene 17 | 557.42-592.48 | -13.2 | -32.7 | -40.1 | -32.0 | 18.8 | 17.9 | 12.3 |
| scene 18 | 592.48-637.54 | -14.9 | -34.4 | -41.4 | -33.6 | 18.7 | 18.2 | 12.7 |

## Music map
Sections: s1 0.00-66.41 s, s2 66.41-90.30 s, s3 90.30-147.12 s, s4 147.12-172.98 s, s5 172.98-207.54 s, s6 207.54-250.70 s, s7 250.70-288.42 s, s8 288.42-311.95 s, s9 311.95-339.56 s, s10 339.56-370.58 s, s11 370.58-411.21 s, s12 411.21-442.71 s, s13 442.71-470.87 s, s14 470.87-499.26 s, s15 499.26-523.41 s, s16 523.41-557.42 s, s17 557.42-592.48 s, s18 592.48-637.54 s, end 637.54-640.53 s. Each sits -19.5 LU (or its MUSIC_UNDER_VOICE value) under the voice after a -6 dB speech duck. Applied section gains (dB): s1 -21.2, s2 -24.7, s3 -23.7, s4 -19.8, s5 -20.5, s6 -20.1, s7 -20.5, s8 -15.6, s9 -19.6, s10 -21.4, s11 -18.4, s12 -24.2, s13 -19.9, s14 -19.8, s15 -23.7, s16 -20.7, s17 -19.6, s18 -22.4, end -28.7.

| time s | frame | music |
|---|---|---|
| 0.00 | 0 | scene 1: D minor, 60 bpm, drone+heart |
| 46.11 | 1383 | scene 1 turn: D minor, 60 bpm, drone+arp, piano motif |
| 66.41 | 1992 | scene 2: D minor, 64 bpm, pad+arp, piano motif |
| 90.30 | 2709 | scene 3: F major, 66 bpm, pad+arp, box motif |
| 147.12 | 4413 | scene 4: D minor, 62 bpm, pad+heart |
| 164.99 | 4950 | scene 4 turn: F major, 62 bpm, pad+arp |
| 172.98 | 5189 | scene 5: G major, 84 bpm, pad+bass+pluckc, glock motif |
| 207.54 | 6226 | scene 6: A minor, 80 bpm, pad+bass+pluckc |
| 250.70 | 7521 | scene 7: G major, 96 bpm, pad+bass+pluckc+brush, glock motif |
| 288.42 | 8653 | scene 8: A minor, 100 bpm, bass+pluckc+brush |
| 311.95 | 9358 | scene 9: G major, 104 bpm, pad+bass+pluckc+brush+glock, glock motif |
| 339.56 | 10187 | scene 10: F major, 70 bpm, pad+arp |
| 370.58 | 11117 | scene 11: C minor, 58 bpm, drone+heart |
| 411.21 | 12336 | scene 12: D minor, 60 bpm, pad+arp, piano motif |
| 442.71 | 13281 | scene 13: B minor, 58 bpm, drone+heart |
| 445.73 | 13372 | sting: the Child Services letter (timpani + a diminished chord) |
| 470.87 | 14126 | scene 14: G major, 92 bpm, pad+bass+pluckc+brush, glock motif |
| 499.26 | 14978 | scene 15: F major, 66 bpm, pad+arp, piano motif |
| 523.41 | 15702 | scene 16: G major, 96 bpm, pad+bass+pluckc |
| 534.93 | 16048 | riser: snare roll + reversed cymbal under the bookings |
| 541.92 | 16258 | sting: $1,271.40 (cymbal, glock + piano G major) |
| 557.42 | 16723 | scene 17: A major, 100 bpm, pad+bass+pluckc+brush+glock, glock motif |
| 592.48 | 17774 | scene 18: F major, 66 bpm, pad+arp, piano motif |
| 621.10 | 18633 | the music-box theme returns (the callback, 'He fixes things now') |
| 637.54 | 19126 | end card: the tonic chord rings out |

## SFX events
Every EVENT has a naive level (LU vs the voice stem, as its max momentary loudness); applied = naive -6 dB + offsets. BEDS are integrated loudness, not reduced. 'mix LUFS' = the event's level in the final mix (voice stem = -14.6 LUFS integrated).

| # | time s | frame | cue | what | naive LU | applied LU | mix LUFS | pan |
|---|---|---|---|---|---|---|---|---|
| 1 | 0.000 | 0.0 | bed1 (bed, integrated) | room tone: in_night | -34 | -34.0 | -48.6 | +0.00 |
| 2 | 41.967 | 1259.0 | bottle | the empty bottle rolls against the wall | -14 | -20.0 | -34.6 | +0.30 |
| 3 | 66.410 | 1992.3 | bed2 (bed, integrated) | room tone: in_night | -34 | -34.0 | -48.6 | +0.00 |
| 4 | 72.400 | 2172.0 | bottles | bottles behind the cereal knock together | -13 | -19.0 | -33.6 | -0.20 |
| 5 | 75.767 | 2273.0 | notice | the bank letter rustles | -18 | -24.0 | -38.6 | +0.10 |
| 6 | 90.297 | 2708.9 | bed3 (bed, integrated) | room tone: in_night | -36 | -36.0 | -50.6 | +0.00 |
| 7 | 111.933 | 3358.0 | closet | the closet door creaks open | -16 | -22.0 | -36.6 | +0.30 |
| 8 | 122.174 | 3665.2 | buzz_dana | Jen's phone buzzes: Dana | -14 | -20.0 | -34.6 | +0.20 |
| 9 | 134.567 | 4037.0 | keys | keys and wallet set down outside the door | -14 | -20.0 | -34.6 | -0.20 |
| 10 | 147.116 | 4413.5 | bed4 (bed, integrated) | room tone: in_night | -34 | -34.0 | -48.6 | +0.00 |
| 11 | 172.980 | 5189.4 | bed5 (bed, integrated) | room tone: in_morning | -32 | -32.0 | -46.6 | +0.00 |
| 12 | 179.167 | 5375.0 | clink5 | bottle against the sink | -12 | -18.0 | -32.6 | +0.00 |
| 13 | 179.317 | 5379.5 | pour | bottle poured down the sink | -15 | -21.0 | -35.6 | +0.00 |
| 14 | 207.540 | 6226.2 | bed6 (bed, integrated) | room tone: in_morning | -32 | -32.0 | -46.6 | +0.00 |
| 15 | 212.499 | 6375.0 | ping_clinic | the clinic confirms | -15 | -21.0 | -35.6 | +0.00 |
| 16 | 239.554 | 7186.6 | ping_bank | the bank app opens | -17 | -23.0 | -37.6 | +0.00 |
| 17 | 250.700 | 7521.0 | bed7 (bed, integrated) | room tone: out_day | -31 | -31.0 | -45.6 | +0.00 |
| 18 | 250.900 | 7527.0 | door7 | the garage roll-up door | -16 | -22.0 | -36.6 | +0.00 |
| 19 | 258.200 | 7746.0 | tarp | the tarp pulled off the tow truck | -12 | -18.0 | -32.6 | +0.00 |
| 20 | 261.433 | 7843.0 | tools | his father's tools in the box | -15 | -21.0 | -35.6 | +0.20 |
| 21 | 288.420 | 8652.6 | bed8 (bed, integrated) | room tone: out_day | -29 | -29.0 | -43.6 | +0.00 |
| 22 | 295.642 | 8869.3 | sputter | Gloria's car sputters and dies | -14 | -20.0 | -34.6 | +0.40 |
| 23 | 302.969 | 9089.1 | clicks | the starter clicks, won't turn over | -15 | -21.0 | -35.6 | +0.40 |
| 24 | 311.946 | 9358.4 | bed9 (bed, integrated) | room tone: out_day | -29 | -29.0 | -43.6 | +0.00 |
| 25 | 317.600 | 9528.0 | wrench | the wrench on the battery terminal | -14 | -20.0 | -34.6 | +0.00 |
| 26 | 318.978 | 9569.3 | start9 | the engine cranks and catches | -12 | -18.0 | -32.6 | +0.30 |
| 27 | 322.478 | 9674.3 | idle9 | Gloria's car idling | -24 | -30.0 | -44.6 | +0.30 |
| 28 | 339.559 | 10186.8 | bed10 (bed, integrated) | room tone: in_night | -34 | -34.0 | -48.6 | +0.00 |
| 29 | 340.159 | 10204.8 | door10 | the front door closes behind Jen | -17 | -23.0 | -37.6 | -0.50 |
| 30 | 370.581 | 11117.4 | bed11 (bed, integrated) | room tone: out_night | -32 | -32.0 | -46.6 | +0.00 |
| 31 | 370.881 | 11126.4 | knock | Ray knocks at the back door | -12 | -18.0 | -32.6 | +0.40 |
| 32 | 380.754 | 11422.6 | cans | the six-pack clinks | -16 | -22.0 | -36.6 | +0.40 |
| 33 | 401.090 | 12032.7 | door11 | Ben shuts the back door | -11 | -17.0 | -31.6 | +0.20 |
| 34 | 411.208 | 12336.2 | bed12 (bed, integrated) | room tone: in_night | -35 | -35.0 | -49.6 | +0.00 |
| 35 | 418.767 | 12563.0 | scrape | the putty knife on the patch | -17 | -23.0 | -37.6 | +0.00 |
| 36 | 438.857 | 13165.7 | scrape2 | he keeps patching | -22 | -28.0 | -42.6 | +0.00 |
| 37 | 442.712 | 13281.4 | bed13 (bed, integrated) | room tone: in_morning | -32 | -32.0 | -46.6 | +0.00 |
| 38 | 445.733 | 13372.0 | letter | the letter unfolds | -16 | -22.0 | -36.6 | +0.00 |
| 39 | 470.867 | 14126.0 | bed14 (bed, integrated) | room tone: out_day | -30 | -30.0 | -44.6 | +0.00 |
| 40 | 481.394 | 14441.8 | cash14 | Gloria's $60 lands | -14 | -20.0 | -34.6 | +0.00 |
| 41 | 499.262 | 14977.9 | bed15 (bed, integrated) | room tone: out_night | -31 | -31.0 | -45.6 | +0.00 |
| 42 | 499.762 | 14992.9 | idle15 | Jen's car idling in the driveway | -25 | -31.0 | -45.6 | +0.30 |
| 43 | 523.408 | 15702.2 | bed16 (bed, integrated) | room tone: in_morning | -32 | -32.0 | -46.6 | +0.00 |
| 44 | 523.808 | 15714.2 | buzz16a | the phone keeps buzzing | -13 | -19.0 | -33.6 | +0.00 |
| 45 | 526.790 | 15803.7 | buzz16b | and again | -14 | -20.0 | -34.6 | +0.00 |
| 46 | 535.131 | 16053.9 | flood | the bookings flood in | -14 | -20.0 | -34.6 | +0.00 |
| 47 | 542.522 | 16275.7 | cash16 | the balance rolls to $1,271.40 | -13 | -19.0 | -33.6 | +0.00 |
| 48 | 557.423 | 16722.7 | bed17 (bed, integrated) | room tone: diner | -26 | -26.0 | -40.6 | +0.00 |
| 49 | 557.723 | 16731.7 | bell | the diner door bell | -15 | -21.0 | -35.6 | -0.40 |
| 50 | 569.767 | 17093.0 | mug | coffee mug set down | -14 | -20.0 | -34.6 | +0.00 |
| 51 | 574.050 | 17221.5 | plate | the giant pancake plate lands | -13 | -19.0 | -33.6 | +0.00 |
| 52 | 592.482 | 17774.5 | bed18 (bed, integrated) | room tone: out_sunset | -31 | -31.0 | -45.6 | +0.00 |
| 53 | 595.617 | 17868.5 | neon | the HALE AUTO sign buzzes on | -15 | -21.0 | -35.6 | +0.20 |
| 54 | 601.933 | 18058.0 | toy | the toy truck rolls on its new wheel | -14 | -20.0 | -34.6 | +0.00 |
| 55 | 606.800 | 18204.0 | idle18 | Jen's car runs | -22 | -28.0 | -42.6 | +0.00 |
| 56 | 611.100 | 18333.0 | closet18 | the closet opens: the suitcase | -17 | -23.0 | -37.6 | +0.30 |
| 57 | 614.932 | 18448.0 | zip | Jen zips the suitcase shut | -15 | -21.0 | -35.6 | +0.20 |
| 58 | 618.273 | 18548.2 | closet18b | the closet door closes | -20 | -26.0 | -40.6 | +0.30 |
