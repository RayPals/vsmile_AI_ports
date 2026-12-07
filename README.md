# V.Smile AI Ports

Source-based native ports of Atari 2600-era games to **stock V.Smile (NTSC)**. These cartridges execute native unSP code; they are not Atari emulator bundles. Both have been exercised in the independent **V.Dream and veesem emulator cores**. Physical-console and flash-cartridge compatibility remain unverified.

## Download and play

Download each `.bin` using GitHub's **Download raw file** button, then load it as a V.Smile cartridge.

### Pong2600

- [Playable ROM](pong2600/dist/Pong2600-VSmile.bin)
- [Source, controls, build instructions and limitations](pong2600/README.md)
- [Native screenshot](pong2600/dist/Pong2600-VSmile.png)
- Original: [kamaleon70/Pong2600](https://github.com/kamaleon70/Pong2600), also [itch.io](https://kamaleon70.itch.io/pong-2600).
- Up/Down controls the left paddle; Green/Blue controls the right paddle; Enter restarts. Both players share one controller; no AI opponent.
- Preserves source game rules, with native video and adapted collision tones.

### Tetris26

- [Playable ROM](tetris26/dist/Tetris26-VSmile.bin)
- [Source, controls and build instructions](tetris26/README.md)
- [Original-to-native source map](tetris26/SOURCE_MAP.md)
- [Native screenshot](tetris26/dist/Tetris26-gameplay.png) / [gameplay video](tetris26/dist/Tetris26-gameplay.mp4)
- Original: [udibr/tetris26](https://github.com/udibr/tetris26), based on Colin Hughes's game.
- Left/Right moves, Down soft-drops, Red rotates. Hold and release Enter to restart. Allow roughly one second for the controller handshake after boot.
- Preserves original game rules and silence; native tile rendering and an explicit fixed startup entropy seed replace Atari-specific hardware behaviour. This is not Rightris.

## Rebuild and verify both

On Linux, install Python 3, GCC/G++ with C++20 support, make, curl, tar and coreutils. Bootstrap pinned public tools locally (no system-wide installation):

```sh
(cd tetris26 && bash tools.sh --verify)
(cd tetris26 && bash verify.sh && cmp build/Tetris26-VSmile.bin dist/Tetris26-VSmile.bin)
(cd pong2600 && bash verify.sh)
sha256sum -c SHA256SUMS
```

Pong's verification uses the shared tool/emulator downloads under `tetris26/build/deps`; `VD`, `VE`, `DASM` and `NAKEN_ASM` can override tool locations. Downloads and generated build products are ignored by Git. No unrelated games, retail ROMs or BIOS files are included.

## Verification

Both publication-directory builds were executed before upload and rebuilt byte-for-byte to the supplied native ROMs:

- **Pong2600:** 4,530 assertions per core; 2,255 native ticks per core compared against the assembled original 6502 game logic. Includes public-controller input, framebuffer changes and audio, plus explicitly injected collision/scoring/win scenarios.
- **Tetris26:** 2,667 total native ticks across six runs compared against all 128 bytes of original Atari RAM; controller-driven movement, rotation, line clearing, scoring, game over and restart; separate four-line BCD fixture, framebuffer checks and a rotation negative control.

[Publication verification summary](VERIFICATION.md). Headless Linux-core checks do not establish Windows/Android GUI, physical hardware, PAL timing or cycle-accurate Atari raster/audio behaviour.

## Licensing and provenance

Licences and original notices are retained per port. Pong includes upstream MIT and SDK notices; Tetris26 includes the repository MIT licence and Colin Hughes's original reuse permission. See each project's `reference/` directory and licence files. External build tools/emulators retain their separate licences and are downloaded rather than bundled. There is no blanket relicensing of third-party work.
