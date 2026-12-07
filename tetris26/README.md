# Tetris26 for stock V.Smile

A native NTSC SPG200 cartridge based on Colin Hughes’s 1997 Tetris 2600 source. The build uses DASM to assemble that source, lowers the gameplay instruction paths to static unSP assembly, and assembles the result with naken_asm. The cartridge executes unSP directly. It needs no enhanced cartridge, guest CPU interpreter, or host-side gameplay code.

| V.Smile controller | Game |
| --- | --- |
| Left / Right | Move horizontally on the original input cadence |
| Down | Soft drop |
| Red | Rotate clockwise. Holding Red repeats on the original cadence. |
| Enter | Hold to pause at the original reset gate. Release to start again. |

The V.Smile controller first reports its state during the UART handshake. In the tested emulators, allow the first second after power-up for this exchange.

## Build and verify

Linux prerequisites are Python 3, GCC/G++ with C++20, make, curl, tar and coreutils. The pinned bootstrap downloads public dependency source archives and a pinned py65 wheel into `build/deps`. Temporary files are confined to `build/tmp`.

```sh
bash tools.sh --verify
bash build.sh
bash verify.sh
```

The native ROM is `build/Tetris26-VSmile.bin`. The extracted source ZIP builds the same raw image as the separately delivered ROM. When checking a delivered copy, run `cmp build/Tetris26-VSmile.bin /path/to/Tetris26-VSmile.bin`. Run `sha256sum -c ROM.sha256` from the source directory after building.

For an assembler-only rebuild, `bash tools.sh` omits the two emulator downloads. Existing dependencies may be supplied through `DASM`, `NAKEN_ASM`, `PYTHONPATH`, `VD` and `VE`. `VD` points to the V.Dream `core` directory and `VE` to the veesem `src` directory. The default bootstrap paths take precedence over local-project fallbacks. `dist` packaging does not require the dependencies to be bundled.

`verify.sh` rebuilds the original and compares it with the audited Atari binary. It builds two native harnesses and, for each, drives the public controller API, checks all 128 Atari RAM bytes after every published game tick, and inspects the actual RGB framebuffer. The fixture test initializes four bottom rows and a BCD score through the harness; both controller runs use controller input exclusively. The verification also builds a source mutant, executes it, and requires the precise rotation assertion and exit status 1.

Traces, capture frames, compiler logs, emulator JSON metrics and negative-control output go to `build/`. `STATUS.md` lists the executed acceptance checks. `SOURCE_MAP.md` maps original routines to the port.

## Notices

See [original source and notices](reference/PROVENANCE.md) and [harness reuse notice](tests/HARNESS-LICENSE).
