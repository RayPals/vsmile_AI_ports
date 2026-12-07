# Verification status

The raw NTSC V.Smile cartridge boots and plays on the headless V.Dream and veesem cores. The two 870-frame public-controller runs reached game over at native tick 478, observed Enter reported held at 811, and reset on release at 831. They exercised left and right movement, wall rejection, repeated fire rotation, gravity, soft drop, and locking. A separate 390-frame controller sequence cleared a line and scored `0001` at tick 353 on both cores. Nothing seeded or wrote game state in those two runs.

The isolated 75-frame fixture initialized four full rows and BCD score `0095`. It verified row removal, the ten-point award with BCD carry to `0105`, and 30-tick flash expiry. Each tick trace matched the independently executed DASM/py65 original across all 128 Atari RAM bytes, including PRNG state, block buffers, score, message graphics and original return-address residues. Controller replay takes the decoded pad state published by the cartridge.

| Core | Main run ticks | Controller scoring ticks | Fixture ticks | Main run emulated CPU cycles | Main run emulated FPS |
| --- | ---: | ---: | ---: | ---: | ---: |
| V.Dream | 870 | 390 | 75 | 391,145,046 | 60.054448 |
| veesem | 869 | 389 | 74 | 391,107,293 | 60.060245 |

V.Dream wraps the emulator’s CPU tick and sums its cycle return values. veesem reads the core’s cycle counter. Rates use a modeled 27 MHz clock over the measured frame windows. veesem’s first host frame stops at visible line 239 before its first gameplay tick, so its initial interval contributes 240 scanlines and the aggregate rate includes that startup boundary. Main-run host wall durations were about 3.03 s and 3.57 s respectively. Both cores produced silent mixed audio.

Framebuffer assertions sampled 582,120 well cells across the six runs and checked source bitmap pixels for `0001`, `0105`, the one- and four-line flashes, and game over. Both cores recorded 121 changed framebuffers in the game-over run and 97 in the controller scoring run. The rotation source mutant assembled and executed. The independent replay exited with status 1 and the exact assertion `rotation must advance the original piece table by four bytes`.

Evidence is in `build/results.json`, the per-run traces, and the full build logs. Physical console, flash cartridge, display/controller variants, GUI and PAL behavior remain unverified. The reference models controller state and source phase boundaries. It does not validate the Atari display’s cycle-exact TIA output.
