; SPDX-License-Identifier: MIT
; Original V.Smile SDK and demo graphics. See LICENSE.
;
; Stock SPG2xx / unSP. All addresses, offsets, lengths and stack sizes
; below are in 16-bit words unless explicitly identified as pixels.
; ABI: call / retf, r1-r4 and condition flags are caller-saved. SP must
; balance, BP and DS must be preserved. SDK uses DS=0 for near ROM/RAM.
; No IRQ callbacks. Keep app hooks short and call sdk_poll during long work.
;
; Internal RAM (0x2800 words total):
; 0000-001f reserved   0020-0026 SDK input/timing state
; 0027-07ff app RAM    0800-0fff default 64x32 tilemap
; 1000-23ff app RAM    2400-27ff descending stack (SP starts at 27ff)
; Demo reserves 0030-0033. The app example writes 0027 each frame.
; Other application RAM starts undefined.

.unsp
.define SDK_DEMO 1

.define RAM_WORDS      0x2800
.define STACK_TOP      0x27ff
.define MAP_BASE       0x0800
.define MAP_WORDS      2048
.define MAP_STRIDE     64
.define PAGE1          0x2810
.define PAGE1_ATTR     0x2812
.define PAGE1_CTRL     0x2813
.define PAGE1_MAP      0x2814
.define PAGE2          0x2816
.define PAGE2_CTRL     0x2819
.define PAGE1_SEG      0x2820
.define SPRITE_SEG     0x2822
.define SPRITE_CTRL    0x2842
.define VIDEO_ENABLE   0x2862
.define VIDEO_STATUS   0x2863
.define PALETTE_BASE   0x2b00
.define SPRITE_BASE    0x2c00
.define PORTC_BUFFER   0x3d0c
.define PORTC_DIR      0x3d0d
.define PORTC_ATTR     0x3d0e
.define PORTC_SPECIAL  0x3d0f
.define IRQ_MASK       0x3d21
.define WATCHDOG       0x3d24
.define UART_CTRL      0x3d30
.define UART_STATUS    0x3d31
.define UART_BAUD_LO   0x3d33
.define UART_BAUD_HI   0x3d34
.define UART_TX        0x3d35
.define UART_RX        0x3d36

.define SDK_HELD       0x20
.define SDK_PRESSED    0x21
.define SDK_RELEASED   0x22
.define SDK_FRAME      0x23
.define RAW_HELD       0x24
.define RAW_PRESSED    0x25
.define RAW_RELEASED   0x26
.define PAD_GREEN      0x001
.define PAD_BLUE       0x002
.define PAD_YELLOW     0x004
.define PAD_RED        0x008
.define PAD_LEFT       0x010
.define PAD_RIGHT      0x020
.define PAD_UP         0x040
.define PAD_DOWN       0x080
.define PAD_ENTER      0x100
.define PAD_BACK       0x200
.define PAD_HELP       0x400
.define PAD_ABC        0x800

.define SPRITE_PROBE_ATTR 0x3051
.define APP_TICK       0x27

.define DEMO_X         0x30
.define DEMO_Y         0x31
.define DEMO_PHASE     0x32
.define DEMO_READY     0x33

.org 0x4000
reset:
  int off
  ld sp, #STACK_TOP
  ld sr, #0
  call sdk_init
.if SDK_DEMO
  call demo_init
.else
  call app_init
.endif
main:
  call sdk_wait_frame
.if SDK_DEMO
  call demo_frame
.else
  call app_frame
.endif
  jmp main

; Reset-only initialization. Clears SDK state, default map, and sprite table.
; Sets up a disabled 4bpp uniform-attribute page and player-one UART.
sdk_init:
  ld r1, #0
  st r1, [IRQ_MASK]
  st r1, [PAGE1_CTRL]
  st r1, [PAGE2_CTRL]
  st r1, [SPRITE_CTRL]
  st r1, [PAGE1]
  st r1, [PAGE1 + 1]
  ld r2, #SDK_HELD
  ld r3, #7
  call sdk_fill
  ld r1, #0
  ld r2, #MAP_BASE
  ld r3, #MAP_WORDS
  call sdk_fill
  ld r1, #0
  ld r2, #SPRITE_BASE
  ld r3, #1024
  call sdk_fill
  ld r1, #MAP_BASE
  st r1, [PAGE1_MAP]
  ld r1, #1
  st r1, [PAGE1_ATTR]
  st r1, [VIDEO_STATUS]
  st r1, [VIDEO_ENABLE]
  ld r1, #0x50
  st r1, [UART_BAUD_LO]
  ld r1, #0xff
  st r1, [UART_BAUD_HI]
  ld r1, #0xc0
  st r1, [UART_CTRL]
  ld r1, #0x100
  st r1, [PORTC_ATTR]
  st r1, [PORTC_BUFFER]
  st r1, [PORTC_DIR]
  ld r1, #0
  st r1, [PORTC_SPECIAL]
  retf

; r1=value, r2=destination, r3=count. Zero count is valid.
; Also usable to clear a map or fill a row.
sdk_fill:
  cmp r3, #0
  je fill_done
fill_word:
  st r1, [r2++]
  sub r3, #1
  jne fill_word
fill_done:
  retf

; r1=near ROM source, r2=destination, r3=word count.
; Nonoverlapping forward copy. Also uploads palette spans and map runs.
sdk_rom_copy:
  cmp r3, #0
  je copy_done
copy_word:
  ld r4, [r1++]
  st r4, [r2++]
  sub r3, #1
  jne copy_word
copy_done:
  retf

; r1=near ROM word address, returns word in r1.
sdk_rom_word:
  ld r1, [r1]
  retf

; r1=palette index 0..255, r2=RGB555 (bit 15 makes it transparent).
sdk_palette_set:
  add r1, #PALETTE_BASE
  st r2, [r1]
  retf

; r1=palette destination index, r2=ROM source, r3=count.
; The complete span must fit in the palette.
sdk_palette_load:
  add r1, #PALETTE_BASE
  ld r4, r1
  ld r1, r2
  ld r2, r4
  goto sdk_rom_copy

; r1=64x32 map base, r2=column 0..63, r3=row 0..31, r4=tile ID.
sdk_tile_set:
  add r1, r2
  ld r3, r3 lsl 4
  add r1, r3 lsl 2
  st r4, [r1]
  retf

; r1=PAGE1 or PAGE2, r2=x pixels, r3=y pixels. Wrap at 512x256.
sdk_scroll:
  and r2, #511
  and r3, #255
  st r2, [r1++]
  st r3, [r1]
  retf

; r1=slot 0..255, r2=tile ID, r3=hardware attributes.
; Keep existing coordinates. The sprite layer must be enabled separately.
sdk_sprite_show:
  ld r1, r1 lsl 2
  add r1, #SPRITE_BASE
  st r2, [r1]
  add r1, #3
  st r3, [r1]
  retf

; r1=slot, r2=signed center-relative x, r3=signed upward y.
sdk_sprite_position:
  ld r1, r1 lsl 2
  add r1, #SPRITE_BASE + 1
  st r2, [r1++]
  st r3, [r1]
  retf

; r1=slot. Clear tile ID, preserving attributes and position.
sdk_sprite_hide:
  ld r1, r1 lsl 2
  add r1, #SPRITE_BASE
  ld r2, #0
  st r2, [r1]
  retf

; Consume at most one UART byte. Call frequently, including inside long
; app loops. Accumulate both transition masks until sdk_wait_frame publishes.
sdk_poll:
  ld r1, [UART_STATUS]
  test r1, #0x80
  jne poll_read
  retf
poll_read:
  ld r2, [UART_RX]
  cmp r2, #0x55
  jne poll_groups
  ld r1, #0x70
  st r1, [UART_TX]
  retf
poll_groups:
  ld r1, r2
  and r1, #0xf0
  cmp r1, #0x80
  je poll_y
  cmp r1, #0xc0
  je poll_x
  cmp r1, #0x90
  je poll_color
  cmp r1, #0xa0
  je poll_action
  retf
poll_y:
  ld r3, #PAD_UP + PAD_DOWN
  ld r4, #PAD_UP
  jmp poll_axis
poll_x:
  ld r3, #PAD_LEFT + PAD_RIGHT
  ld r4, #PAD_RIGHT
poll_axis:
  test r2, #7
  je poll_neutral
  test r2, #8
  je poll_positive
  xor r4, r3
poll_positive:
  jmp poll_update
poll_neutral:
  ld r4, #0
  jmp poll_update
poll_color:
  ld r3, #15
  ld r4, r2
  and r4, r3
  jmp poll_update
poll_action:
  ld r3, #0xf00
  ld r4, #0
  and r2, #15
  je poll_update
  cmp r2, #4
  ja poll_unknown
  ld r4, #PAD_ENTER
poll_action_bit:
  sub r2, #1
  je poll_update
  add r4, r4
  jmp poll_action_bit
poll_unknown:
  retf
poll_update:
  ; Changed group bits split by their new value.
  ld r1, [RAW_HELD]
  ld r2, r1
  and r2, r3
  xor r2, r4
  and r1, r2
  or r1, [RAW_RELEASED]
  st r1, [RAW_RELEASED]
  ld r1, r4
  and r1, r2
  or r1, [RAW_PRESSED]
  st r1, [RAW_PRESSED]
  ld r1, [RAW_HELD]
  xor r1, r2
  st r1, [RAW_HELD]
  retf

; Service UART until vblank. Acknowledge bit 0, service watchdog,
; increment wrapping SDK_FRAME and publish stable held/pressed/released.
sdk_wait_frame:
  call sdk_poll
  ld r1, [VIDEO_STATUS]
  test r1, #1
  je sdk_wait_frame
  ld r1, #1
  st r1, [VIDEO_STATUS]
  ld r1, #0x55aa
  st r1, [WATCHDOG]
  ld r1, [SDK_FRAME]
  add r1, #1
  st r1, [SDK_FRAME]
  ld r1, [RAW_HELD]
  st r1, [SDK_HELD]
  ld r1, [RAW_PRESSED]
  st r1, [SDK_PRESSED]
  ld r1, [RAW_RELEASED]
  st r1, [SDK_RELEASED]
  ld r1, #0
  st r1, [RAW_PRESSED]
  st r1, [RAW_RELEASED]
  retf

; Application hook example. Called once after reset, then once per vblank.
; Set SDK_DEMO to 0 and replace these routines with your application.
app_init:
  ld r1, #0
  ld r2, #0x14c7
  call sdk_palette_set
  retf
app_frame:
  ld r1, [SDK_FRAME]
  st r1, [APP_TICK]
  retf

.if SDK_DEMO
demo_init:
  ld r1, #0
  ld r2, #demo_palette
  ld r3, #16
  call sdk_palette_load

  ld r1, #1
  ld r2, #MAP_BASE
  ld r3, #MAP_WORDS
  call sdk_fill

  ld r1, #2
  ld r2, #MAP_BASE + 4 * MAP_STRIDE
  ld r3, #MAP_STRIDE
  call sdk_fill
  ld r1, #2
  ld r2, #MAP_BASE + 26 * MAP_STRIDE
  ld r3, #MAP_STRIDE
  call sdk_fill

  ld r1, #demo_title
  ld r2, #MAP_BASE + 3 * MAP_STRIDE + 15
  ld r3, #10
  call sdk_rom_copy
  ld r1, #demo_caption
  ld r2, #MAP_BASE + 27 * MAP_STRIDE + 15
  ld r3, #10
  call sdk_rom_copy
  ld r1, #MAP_BASE
  ld r2, #19
  ld r3, #27
  ld r4, #13
  call sdk_tile_set

  ld r1, #0
  st r1, [DEMO_X]
  st r1, [DEMO_Y]
  st r1, [DEMO_PHASE]
  ld r1, #PAGE1
  ld r2, #0
  ld r3, #0
  call sdk_scroll
  ld r1, #demo_tiles >> 6
  st r1, [PAGE1_SEG]
  ld r1, #demo_sprites >> 6
  st r1, [SPRITE_SEG]
  ld r1, #0
  ld r2, #1
  ld r3, #SPRITE_PROBE_ATTR
  call sdk_sprite_show
  ld r1, #0x0a
  st r1, [PAGE1_CTRL]
  ld r1, #1
  st r1, [SPRITE_CTRL]
  ld r1, #0x5344
  st r1, [DEMO_READY]
  retf

demo_frame:
  ld r1, [SDK_HELD]
  ld r2, [DEMO_X]
  ld r3, [DEMO_Y]
  test r1, #PAD_RIGHT
  je demo_left
  cmp r2, #144
  jge demo_left
  add r2, #2
demo_left:
  test r1, #PAD_LEFT
  je demo_up
  cmp r2, #-144
  jle demo_up
  sub r2, #2
demo_up:
  test r1, #PAD_UP
  je demo_down
  cmp r3, #80
  jge demo_down
  add r3, #2
demo_down:
  test r1, #PAD_DOWN
  je demo_move
  cmp r3, #-64
  jle demo_move
  sub r3, #2
demo_move:
  st r2, [DEMO_X]
  st r3, [DEMO_Y]
  ld r1, #0
  call sdk_sprite_position

  ld r1, [SDK_PRESSED]
  test r1, #PAD_RED
  je demo_release
  ld r1, #1
  st r1, [DEMO_PHASE]
demo_release:
  ld r1, [SDK_RELEASED]
  test r1, #PAD_RED
  je demo_color
  ld r1, #0
  st r1, [DEMO_PHASE]
demo_color:
  ld r1, #demo_palette + 5
  ld r2, [SDK_HELD]
  test r2, #PAD_RED
  je demo_get_color
  add r1, #1
demo_get_color:
  call sdk_rom_word
  ld r2, r1
  ld r1, #5
  call sdk_palette_set

  ld r1, [SDK_PRESSED]
  test r1, #PAD_ENTER
  je demo_show
  ld r1, #0
  call sdk_sprite_hide
  ld r1, #PAGE1
  ld r2, #516
  ld r3, #260
  call sdk_scroll
demo_show:
  ld r1, [SDK_RELEASED]
  test r1, #PAD_ENTER
  je demo_done
  ld r1, #0
  ld r2, #1
  ld r3, #SPRITE_PROBE_ATTR
  call sdk_sprite_show
  ld r1, #PAGE1
  ld r2, #0
  ld r3, #0
  call sdk_scroll
demo_done:
  retf

demo_palette:
.dw 0x8000,0x0888,0x110d,0x19b1,0x67df,0x1f9b,0x7d8a,0x7fff
.dw 0x0cce,0x1636,0x1ef8,0x471f,0x0000,0x0000,0x0000,0x0000
; SIGNAL LAB / RED : GLOW
demo_title:
.dw 3,4,5,6,7,8,1,8,7,9
demo_caption:
.dw 10,11,12,1,1,1,5,8,14,15

.org 0x5000
demo_tiles:
; Tile 0 (reserved)
.dw 0x0000,0x0000
.dw 0x0000,0x0000
.dw 0x0000,0x0000
.dw 0x0000,0x0000
.dw 0x0000,0x0000
.dw 0x0000,0x0000
.dw 0x0000,0x0000
.dw 0x0000,0x0000
; Tile 1 (navy grid)
.dw 0x2222,0x2222
.dw 0x1121,0x1111
.dw 0x1121,0x1111
.dw 0x1121,0x1111
.dw 0x1121,0x1111
.dw 0x1121,0x1111
.dw 0x1121,0x1111
.dw 0x1121,0x1111
; Tile 2 (signal rail)
.dw 0x1111,0x1111
.dw 0x2222,0x2222
.dw 0x3333,0x3333
.dw 0x4444,0x4444
.dw 0x3333,0x3333
.dw 0x2222,0x2222
.dw 0x1111,0x1111
.dw 0x1111,0x1111
; S
.dw 0x4414,0x1144
.dw 0x1114,0x1111
.dw 0x1114,0x1111
.dw 0x4414,0x1144
.dw 0x1111,0x1114
.dw 0x1111,0x1114
.dw 0x4414,0x1144
.dw 0x1111,0x1111
; I
.dw 0x4414,0x1144
.dw 0x1411,0x1111
.dw 0x1411,0x1111
.dw 0x1411,0x1111
.dw 0x1411,0x1111
.dw 0x1411,0x1111
.dw 0x4414,0x1144
.dw 0x1111,0x1111
; G
.dw 0x4411,0x1144
.dw 0x1114,0x1111
.dw 0x1114,0x1111
.dw 0x1414,0x1144
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x4411,0x1144
.dw 0x1111,0x1111
; N
.dw 0x1114,0x1114
.dw 0x4114,0x1114
.dw 0x1414,0x1114
.dw 0x1114,0x1144
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1111,0x1111
; A
.dw 0x4411,0x1141
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x4414,0x1144
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1111,0x1111
; L
.dw 0x1114,0x1111
.dw 0x1114,0x1111
.dw 0x1114,0x1111
.dw 0x1114,0x1111
.dw 0x1114,0x1111
.dw 0x1114,0x1111
.dw 0x4414,0x1144
.dw 0x1111,0x1111
; B
.dw 0x4414,0x1141
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x4414,0x1141
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x4414,0x1141
.dw 0x1111,0x1111
; R
.dw 0x4414,0x1141
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x4414,0x1141
.dw 0x1414,0x1111
.dw 0x1114,0x1141
.dw 0x1114,0x1114
.dw 0x1111,0x1111
; E
.dw 0x4414,0x1144
.dw 0x1114,0x1111
.dw 0x1114,0x1111
.dw 0x4414,0x1141
.dw 0x1114,0x1111
.dw 0x1114,0x1111
.dw 0x4414,0x1144
.dw 0x1111,0x1111
; D
.dw 0x4414,0x1141
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x4414,0x1141
.dw 0x1111,0x1111
; :
.dw 0x1111,0x1111
.dw 0x1411,0x1111
.dw 0x1411,0x1111
.dw 0x1111,0x1111
.dw 0x1411,0x1111
.dw 0x1411,0x1111
.dw 0x1111,0x1111
.dw 0x1111,0x1111
; O
.dw 0x4411,0x1141
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x4411,0x1141
.dw 0x1111,0x1111
; W
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1114,0x1114
.dw 0x1414,0x1114
.dw 0x1414,0x1114
.dw 0x4114,0x1144
.dw 0x1114,0x1114
.dw 0x1111,0x1111

.org 0x5100
demo_sprites:
; Sprite 0 (reserved)
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
; Sprite 1 (signal probe)
.dw 0x0000,0x4400,0x0044,0x0000
.dw 0x0000,0x7704,0x4077,0x0000
.dw 0x0000,0x7747,0x7477,0x0000
.dw 0x0400,0x8878,0x8788,0x0040
.dw 0x4700,0x9989,0x9899,0x0074
.dw 0x7804,0xaa9a,0xa9aa,0x4087
.dw 0x8947,0x55aa,0xaa55,0x7498
.dw 0x8947,0x55a5,0x5a55,0x7498
.dw 0x8947,0x57a5,0x5a75,0x7498
.dw 0x8947,0x57a5,0x5a75,0x7498
.dw 0x7804,0x559a,0xa955,0x4087
.dw 0x4700,0xaa89,0x98aa,0x0074
.dw 0x0400,0x9978,0x8799,0x0040
.dw 0x0000,0x8847,0x7488,0x0000
.dw 0x0000,0x4404,0x4044,0x0000
.dw 0x0000,0x0000,0x0000,0x0000
.endif

trap:
  goto trap

.org 0xfff5
.dw trap, trap, reset
.dw trap, trap, trap, trap, trap, trap, trap, trap
