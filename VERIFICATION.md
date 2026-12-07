# Publication verification

The repository copies were rebuilt and exercised before publication. Original development directories were not modified. Build-tool defaults were changed to repository-local paths; native ROM bytes remained identical to the delivered ports.

## Commands executed successfully

```sh
(cd tetris26 && bash tools.sh --verify && bash verify.sh && cmp build/Tetris26-VSmile.bin dist/Tetris26-VSmile.bin)
(cd pong2600 && bash verify.sh)
```

## Pong2600

Both V.Dream and veesem reported 4,530 assertions and 2,255 original-source parity ticks per core. Independent py65 execution of the assembled upstream source matched all eleven observed gameplay fields for each of those ticks. Public-controller paths covered movement, release, bounds and reset. Separate RAM-injected scenarios covered collision, points, cooldown and win conditions. The native ROM rebuilt byte-for-byte against `dist/Pong2600-VSmile.bin`.

## Tetris26

Both independent emulator cores completed controller game, controller scoring and isolated fixture runs. There were 2,667 matched ticks in total (2,518 from controller-only runs and 149 from the fixture). All 128 original Atari RAM bytes matched the independently executed original on every tick. Both cores cleared a line through public-controller input, showed score 0001, reached game over and restarted. The four-line fixture verified BCD 0095 to 0105 and message expiry. Visual source-glyph assertions and a compiled rotation negative control passed. The native ROM rebuilt byte-for-byte against `dist/Tetris26-VSmile.bin`.

The recorded results and captures are under `tetris26/dist/`; complete traces/compiler logs are generated under each ignored `build/` directory by verification. Per-port READMEs explain hardware substitutions and upstream provenance. SHA256SUMS identifies the playable images.

## Open gates

Physical V.Smile/flash-cartridge operation, PAL timing and emulator GUI/device testing remain unverified. Game-rule parity does not establish cycle-exact Atari TIA/audio equivalence. Neither project includes a proprietary BIOS or unrelated retail game input.
