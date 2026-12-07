# Pong2600 — native V.Smile port

A native unSP source translation of [kamaleon70/Pong2600](https://github.com/kamaleon70/Pong2600), not an Atari emulator. Target: original/stock V.Smile, NTSC. No BIOS or retail ROM is included or needed by the supplied test harnesses.

## Play

Load `build/Pong2600-VSmile.bin` as a V.Smile cartridge.

- Joystick Up / Down: left (pink) paddle.
- Green / Blue: right (green) paddle up / down.
- Enter: restart, including scores.

**Both players share one V.Smile controller.** Two separate controller ports are not implemented. There is no computer opponent (the Atari original is also two-player).

The ball moves automatically. The original game awards a win on the **21st** point: its code checks whether the existing score is 20 *before* incrementing. This quirk is retained. Regular points pause play for 20 simulation ticks; a win pauses for 160 ticks, then starts a fresh game. The point-awarding tick already decrements the pause counter, as in the source.

## Build

Python 3 and [naken_asm](https://github.com/mikeakohn/naken_asm) with unSP support are required. Tested assembler revision: `247c23706909f09bac77c587780b8a826bbda27c`.

```sh
# Either install naken_asm on PATH, or:
git clone https://github.com/mikeakohn/naken_asm tools/naken_asm
(cd tools/naken_asm && git checkout 247c23706909f09bac77c587780b8a826bbda27c && ./configure && make -j4)
python3 build.py
# An alternate assembler location can be supplied with NAKEN_ASM=/path/to/naken_asm
```

`build.py` generates `pong.asm`, assembles a payload whose lowest origin is word 0x4000, and places that payload at byte 0x8000 in the 4 MiB cartridge. The reset vector is checked at word 0xFFF7. `sdk.asm` is bundled; no other project checkout is a build input. Generated `pong.asm` can also be assembled independently. The original Atari source and its include files are under `reference/` for provenance and source-parity tests, not executed in the cartridge.

## Source mapping

Upstream revision: `5e0e907667118a4ae5e255c42ed496da22dd111c`.

- `Start` → `new_game`: initial paddles 80/37, ball 50/140, zero scores/direction/cooldown/win. Native ball-enable uses 1 instead of TIA value 2.
- `NextFrame` → `app_frame`: one simulation tick per PPU vblank; controller report decoding uses the bundled SDK UART service.
- Source overscan lines 338–392 → `goals` / `score`: goal X=157/8, serve X=100/50, horizontal reversal, decimal-score equivalent of BCD, and original pre-increment win check.
- Lines 396–483 → `move` / clamping: ball +/-1, paddles +/-2, bounds 2..123; pause freezes ball and paddles and hides the ball.
- Lines 487–515 → `source_hit` / `collisions`: exact source paddle-mask rows intersected with the 2x4 source-coordinate ball; collision state comes from the pre-movement pose. Ten-tick collision cooldown retained.
- Lines 523–549 → `walls` / `countdown`: Y=154/2 reversal, point/win pauses and automatic fresh game.
- `DigitsBitmap` and `PlayerSprite` → build-time native tile/sprite conversion. Source coordinates remain in gameplay RAM. The ball's horizontal source coordinate is doubled for a 320-pixel display; paddle silhouettes remain 8 pixels wide. Score digits are enlarged for readability.
- `SetScoreColor` → native palette flash during point pauses. Native RGB555 colors and flash cadence are an approximation, not TIA color emulation.
- `AUDV0` collision events → short native PCM square-tone playback. Left-paddle hits are louder than right/wall hits, matching source event distinctions. The waveform/pitch is an adaptation, **not bit-accurate Atari sound**.
- `SetHorizPos`, VSYNC/scanline kernel, playfield and collision registers → native sprites, tilemap, vblank polling and software silhouette collision. This is not a cycle-accurate TIA port: horizontal positioning delay and P1 delayed graphics are not modeled. Borders/net are adapted to V.Smile tiles.

## Verification

`bash verify.sh` builds the ROM, independent V.Dream/veesem harnesses, and original-source parity checks, then compares the ROM with `dist/Pong2600-VSmile.bin`. First run `(cd ../tetris26 && bash tools.sh --verify)` to bootstrap the repository-local shared tools. Override `VD`, `VE`, `DASM` or `NAKEN_ASM` for existing installations.

Tested emulator sources:
- https://github.com/fodsoft/vdream at `5a321ee2d2ba4cb94ffaff547822eceacf1b2a9f`.
- https://github.com/TimmyTurner51/VSmileEmu-Android at `8e36fefa4ce56fe9defe0565a196317876dc502a`, core path `app/src/main/cpp/veesem/src`.

The harnesses compile unmodified emulator sources. Gameplay input uses their public controller APIs. Read-only state observation uses each core's bus. Isolated collision, wall, score, win and silhouette-edge scenarios explicitly seed native RAM; these are unit scenarios, not evidence that a human played to 21 points. Both approaches are identified in the logs.

Original-source execution comparison:
```sh
# Install dasm (tested e629d260b92dd8d2b5c2ff11cbbc6265ebb46946) and py65==1.2.0.
(cd reference && /path/to/dasm Pong2600.dasm -f3 -o../build/atari.bin -s../build/atari.sym -l../build/atari.lst)
python3 tests/source_parity.py
```

This executes the original assembled 6502 overscan in py65 for every traced native tick and compares eleven gameplay fields. TIA collision latches are provided from the original sprite bitmap and pre-tick geometry; the RIOT timer is assumed finished. This establishes CPU/game-rule parity under the stated hardware substitutions, **not full Atari raster/audio equivalence**.

Final normal run in each core: **4,530 assertions; 2,255 traced ticks matching the original 6502 game logic**. Tests cover boot/vblank, both held paddles, stopping on release, upper/lower bounds, public-controller reset after accumulated score, changing framebuffers, actual nonzero collision audio samples, top/bottom and both paddle bounces, cooldown, decimal carry, pause/serve, 21-point win/reset, and silhouette edges. See `build/*.log` and `build/*-trace.csv`.

ASan/UBSan also exercised both full harnesses; leak detection was disabled (`ASAN_OPTIONS=detect_leaks=0`). Native ROM SHA-256 is recorded in `build/SHA256SUMS`.

**Not tested on a physical V.Smile or in a Windows/Android emulator GUI.** Linux core tests do not establish those. No cartridge flash procedure or hardware compatibility guarantee is supplied.

## Memory and licensing

Game state uses 0x30–0x43; SDK state 0x20–0x26; tilemap 0x0800–0x0FFF; descending stack starts at 0x27FF. Video/audio device tables are in their native register regions. Code, tiles, sprites, tone and vectors occupy disjoint ROM origins (0x4000, 0x5000, 0x6000, 0x6400, 0xFFF5). No far banking or save persistence is required.

MIT-licensed upstream source/assets: copyright (c) 2022 kamaleon70, see `LICENSE` and `reference/LICENSE`. Bundled SDK and its original authorship notice: `SDK-LICENSE`. Port additions are provided under MIT as well. Third-party build tools/emulators are not bundled in the source archive; their separate licenses apply.
