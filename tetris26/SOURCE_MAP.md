# Source map

`reference/tetris.s` and its original include are the editable gameplay inputs. `build.py` uses the DASM symbol table and py65's opcode metadata to emit one labeled sequence of native instructions per assembled source instruction. `build/native.asm` and `build/native.lst` retain the original instruction addresses. The runtime has no 6502 instruction fetch or dispatcher. The supported lowering intentionally covers this game’s instruction paths.

| Original source | Native implementation |
| --- | --- |
| `start`, `clear` | `platform.asm` supplies the explicit power-on/reset entropy-fold byte `$5A`. The translated startup clears the mirrored RAM bytes and runs the original first-piece selection and speed initialization. |
| `left`, `right`, `offb4`, `pf1b4`, `pf2b4` | Same Atari byte values at native word address `0x100 + source address`. The well contains all 22 rows. The source uses six PF1 bits and four PF2 bits per row. |
| `buildblock`, `testblock`, `drawblock` | Translated byte arithmetic, original mask table boundaries, collision tests and XOR erasure/redraw. There is no extra wall kick or lowering rule. |
| `blktab`, `blocks`, `mask1`, `mask2` | Original assembled bytes copied to native ROM one byte per word, with the original table adjacency and indices intact. |
| `random`, `randomblk` | Translated seed transitions and zero-page XOR. The mirrored TIA pairs cancel. The native calls also deposit original 6502 JSR return bytes in mirrored source RAM because this XOR sees those bytes. |
| `playing`, `noreload`, `blockdown`, `stopped`, `clearimage` | Source counter, 16-tick gravity, modulo-four movement/rotation and soft drop, collision rollback, lock and next-spawn sequencing. The cleared-mask interval after spawning remains visible. |
| `checks`, `checkline`, `blankfill`, `normscore`, `flashit` | Original post-input-phase row compaction by exact PF masks. Native decimal ADC carries the two packed BCD bytes. Source awards one point per line except four lines award ten. The original flash graphics and 30-tick expiry are preserved. |
| `scoredigits`, `remove` | Translated source RAM preparation before the native draw. The PPU draws equivalent four-digit bitmap glyphs from the original `digits` table, including the normal/reversed playfield order. |
| `endgame`, `resetgame` | Translated spawn collision and game-over state. Native Enter report `A1` begins the original hold gate and neutral action report `A0` releases it. Original counter continues changing during game over and freezes at the reset gate. |
| `display1`, `display2`, `disploop`, `inner` | Native tile renderer replaces the interlaced TIA title, raster timing, margins and color effects. It draws the same gameplay rows in top-to-bottom order, with a native title/score layout and a six-color row palette. It retains source PF glyphs for flash and game over. The source display loop’s final scratch values and carry are supplied before the gameplay phase. |
| RIOT, TIA and reset switches | NTSC V.Smile vblank is the frame boundary. The platform polls UART from idle and throughout board rendering, and latches actual reports once before a game tick. Active-low Atari directional/fire/switch values are derived from that snapshot. The reference executes the source TIA display and overscan instruction streams with timer waits released at phase boundaries. |
| Audio | The original is silent. No sound effects were added. |

## Memory and word units

All V.Smile addresses here are 16-bit **word** addresses. Native state occupies `0x0020–0x0037`, the original RAM mirror occupies `0x0180–0x01FF`, the PPU tile map occupies `0x0800–0x0FFF`, and the native stack descends from `0x27FF`. The renderer uses one uniform-attribute 4bpp page. There is no RAM graphics buffer. Palette MMIO starts at `0x2B00`. Code begins at `0x4000`, read-only original tables at `0xE000`, palette/map constants at `0xE400`, tile pixels at `0xE800`, and vectors at `0xFFF5–0xFFFF`. The reset vector at word `0xFFF7` contains `0x4000`. The assembler's flat payload begins at ROM file byte `0x8000` and its words are little-endian. The image is padded to 4 MiB for standard cartridge mapping.

The native host enables PPU vblank status through `0x2862` bit 0 and masks CPU IRQs through `0x3D21`. Both emulator harnesses drain audio every frame. The V.Dream RGBA bytes and veesem little-endian RGB555 words are converted separately to a common RGB555 representation for verification.
