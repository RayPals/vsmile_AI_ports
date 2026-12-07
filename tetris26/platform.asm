; SPG200 host for the statically translated original gameplay.
; Word addresses. RAM+0x80..0xff mirrors the 128 bytes of Atari RAM.
; 0x20..0x3f host state, 0x180..0x1ff original RAM, 0x800..0xfff map.
; Stack descends from 0x27ff. All interrupts masked, video status polled.
.unsp
.define RAM 0x100
.define MAP 0x800
.define pad 0x20
.define tick 0x21
.define used_pad 0x22
.define resetting 0x23
.define joy 0x24
.define fire 0x25
.define switches 0x26
.define zero 0x27
.define nz 0x28
.define carry6502 0x29
.define bit_nv 0x2a
.define stack6502 0x2b
.define board_cursor 0x2c
.define map_cursor 0x2d
.define bcd_low 0x2e
.define bcd_carry 0x2f
.define score_cursor 0x30
.define ready 0x31
.define uart_count 0x32
.define uart_last 0x33
.define stamp_width 0x34
.define save_a 0x35
.define save_x 0x36
.define save_y 0x37

.org 0x4000
reset:
 int off
 ld sp, #0x27ff
 ld sr, #0
 ld r1, #0
 st r1, [0x3d21]
 st r1, [0x2810]
 st r1, [0x2811]
 st r1, [0x2813]
 st r1, [0x2819]
 st r1, [0x2842]
 ld r2, #pad
 ld r3, #24
 call fill
 ld r2, #MAP
 ld r3, #2048
 ld r1, #1
 call fill
 ld r1, #MAP
 st r1, [0x2814]
 ld r1, #tiles >> 6
 st r1, [0x2820]
 ld r1, #1
 st r1, [0x2812]
 st r1, [0x2863]
 st r1, [0x2862]
 ld r1, #0x50
 st r1, [0x3d33]
 ld r1, #0xff
 st r1, [0x3d34]
 ld r1, #0xc0
 st r1, [0x3d30]
 ld r1, #0x100
 st r1, [0x3d0c]
 st r1, [0x3d0d]
 st r1, [0x3d0e]
 ld r1, #0
 st r1, [0x3d0f]
 ld r1, #palette
 ld r2, #0x2b00
 ld r3, #16
palette_loop:
 ld r4, [r1++]
 st r4, [r2++]
 sub r3, #1
 jne palette_loop
 call static_map
 ld r1, #10
 st r1, [0x2813]
 goto new_game

new_game:
 ld r4, #0x5a
 st r4, [RAM+255]
 ld r4, #RAM+255
 st r4, [stack6502]
 ld r4, #0
 st r4, [carry6502]
 st r4, [resetting]
 goto src_f815
reset_done:
 ld r4, #0x2636
 st r4, [ready]
 ld r4, [tick]
 cmp r4, #0
 je wait_frame
 goto tick_done

wait_frame:
 call poll
 ld r1, [0x2863]
 test r1, #1
 je wait_frame
 ld r1, #1
 st r1, [0x2863]
 ld r1, #0x55aa
 st r1, [0x3d24]
 ld r1, [pad]
 st r1, [used_pad]
 ld r2, #255
 test r1, #16
 je joy_right
 xor r2, #0x40
joy_right:
 test r1, #32
 je joy_down
 xor r2, #0x80
joy_down:
 test r1, #128
 je joy_publish
 xor r2, #0x20
joy_publish:
 st r2, [joy]
 ld r2, #128
 test r1, #8
 je fire_publish
 ld r2, #0
fire_publish:
 st r2, [fire]
 ld r2, #1
 test r1, #256
 je switch_publish
 ld r2, #0
switch_publish:
 st r2, [switches]
 ld r4, [resetting]
 cmp r4, #0
 je run_frame
 cmp r2, #0
 jne do_reset
 goto tick_done
do_reset:
 ; Recreate the boot state on the first released frame.
 goto new_game
run_frame:
 ; The source score section inherits C=0 from the preceding frame's
 ; display/overscan and reset. Preserve carry across frames generally.
 goto src_f82f
hold_reset:
 ld r4, #1
 st r4, [resetting]
tick_done:
 ld r4, [tick]
 add r4, #1
 st r4, [tick]
 goto wait_frame
trap:
 goto trap

; At the end of the source display loop these five values are predictable.
; Native tile rendering replaces the scanline loop itself.
native_display:
 call render
 ld r1, #0
 st r1, [RAM+0xd8]
 st r1, [RAM+0xd9]
 st r1, [carry6502]
 ld r1, #0x7e
 st r1, [RAM+0xda]
 ld r1, #21
 st r1, [RAM+0xdb]
 ld r2, #0x1e
 ld r3, [RAM+0xc2+21]
 goto src_fc1e

; Decimal ADC for the two fixed SED sites. r1=A, r4=operand.
; Only result and carry are live after these sites.
bcd_add:
 st r4, [bcd_carry]
 ld bp, r1
 and bp, #15
 and r4, #15
 add bp, r4
 add bp, [carry6502]
 cmp bp, #10
 jb bcd_single
 add bp, #6
bcd_single:
 st bp, [bcd_low]
 and r1, #240
 ld r4, [bcd_carry]
 and r4, #240
 add r1, r4
 add r1, [bcd_low]
 ld r4, #0
 cmp r1, #160
 jb bcd_done
 add r1, #96
 ld r4, #1
bcd_done:
 and r1, #255
 st r4, [carry6502]
 retf

; Poll one byte. Each packet replaces only its own input group.
poll:
 ld r1, [0x3d31]
 test r1, #0x80
 jne poll_read
 retf
poll_read:
 ld r2, [0x3d36]
 st r2, [uart_last]
 ld r1, [uart_count]
 add r1, #1
 st r1, [uart_count]
 cmp r2, #0x55
 jne poll_groups
 ld r1, #0x70
 st r1, [0x3d35]
 retf
poll_groups:
 ld r1, r2
 and r1, #0xf0
 cmp r1, #0x80
 je poll_down
 cmp r1, #0xc0
 je poll_side
 cmp r1, #0x90
 je poll_red
 cmp r1, #0xa0
 je poll_enter
 retf
poll_down:
 ld r3, #128
 ld r4, #0
 test r2, #7
 je poll_set
 test r2, #8
 je poll_set
 ld r4, #128
 jmp poll_set
poll_side:
 ld r3, #48
 ld r4, #0
 test r2, #7
 je poll_set
 ld r4, #32
 test r2, #8
 je poll_set
 ld r4, #16
 jmp poll_set
poll_red:
 ld r3, #8
 ld r4, r2
 and r4, #8
 jmp poll_set
poll_enter:
 ld r3, #256
 ld r4, #0
 cmp r2, #0xa1
 jne poll_set
 ld r4, #256
poll_set:
 xor r3, #0xffff
 ld r1, [pad]
 and r1, r3
 or r1, r4
 st r1, [pad]
 retf

fill:
 st r1, [r2++]
 sub r3, #1
 jne fill
 retf

; Static title, score label, and well frame.
static_map:
 ld r1, #static_stamps
static_next:
 ld r2, [r1++]
 cmp r2, #0
 je static_border
 ld r4, [r1++]
 st r4, [stamp_width]
 ld r3, [r1++]
 call stamp
 jmp static_next
static_border:
 ld r1, #3
 ld r2, #MAP+4*64+6
 ld r3, #12
 call fill
 ld r2, #MAP+27*64+6
 ld r3, #12
 call fill
 ld r2, #MAP+5*64+6
 ld r3, #22
border_sides:
 st r1, [r2]
 add r2, #11
 st r1, [r2]
 add r2, #53
 sub r3, #1
 jne border_sides
 retf

; Blit a rectangle of immutable tile IDs. Return source pointer after it.
stamp:
 ld r4, [stamp_width]
stamp_row:
 ld bp, [r1++]
 st bp, [r2++]
 sub r4, #1
 jne stamp_row
 add r2, #64
 sub r2, [stamp_width]
 sub r3, #1
 jne stamp
 retf

render:
 ld r1, #21
 st r1, [board_cursor]
 ld r2, #MAP+5*64+7
 st r2, [map_cursor]
board_row:
 ld bp, [board_cursor]
 add bp, #RAM+0x80
 ld r1, [bp]
 add bp, #22
 ld r3, [bp]
 ld r2, [map_cursor]
 ld r4, [board_cursor]
 ; Alternate six tile shades, repeated across the source's 22 lines.
 and r4, #7
 cmp r4, #6
 jb row_color
 sub r4, #6
row_color:
 add r4, #4
 ld bp, #6
board_left:
 test r1, #32
 je board_left_empty
 st r4, [r2++]
 jmp board_left_next
board_left_empty:
 ld r3, #2
 st r3, [r2++]
board_left_next:
 ld r1, r1 lsl 1
 sub bp, #1
 jne board_left
 ld bp, [board_cursor]
 add bp, #RAM+0x96
 ld r1, [bp]
 ld bp, #4
board_right:
 test r1, #1
 je board_right_empty
 st r4, [r2++]
 jmp board_right_next
board_right_empty:
 ld r3, #2
 st r3, [r2++]
board_right_next:
 ld r1, r1 lsr 1
 sub bp, #1
 jne board_right
 ld r2, [map_cursor]
 add r2, #64
 st r2, [map_cursor]
 call poll
 ld r1, [board_cursor]
 sub r1, #1
 st r1, [board_cursor]
 test r1, #0x8000
 jne render_score
 goto board_row
render_score:
 ld r2, #MAP+10*64+23
 st r2, [score_cursor]
 ld r1, [RAM+0xf2]
 ld r1, r1 lsr 4
 call render_digit
 ld r1, [RAM+0xf2]
 and r1, #15
 call render_digit
 ld r1, [RAM+0xf1]
 ld r1, r1 lsr 4
 call render_digit
 ld r1, [RAM+0xf1]
 and r1, #15
 call render_digit
 ld r4, [RAM+0xf3]
 cmp r4, #0
 je message_blank
 test r4, #128
 jne message_over
 ld r1, [RAM+0xac+12]
 ld r2, #message_signatures
 ld r3, #1
message_find:
 ld r4, [r2++]
 cmp r1, r4
 je message_index
 add r3, #1
 cmp r3, #5
 jb message_find
message_blank:
 ld r3, #0
 jmp message_index
message_over:
 ld r3, #5
message_index:
 ld r1, r3 lsl 3
 add r1, r3 lsl 2
 add r1, #message_tiles
 ld r2, #MAP+15*64+23
 ld r3, #3
 ld r4, #4
 st r4, [stamp_width]
 call stamp
 call poll
 retf

render_digit:
 ld r1, r1 lsl 1
 add r1, #digit_tiles
 ld r2, [score_cursor]
 ld r3, [r1++]
 st r3, [r2]
 add r2, #64
 ld r3, [r1]
 st r3, [r2]
 sub r2, #63
 st r2, [score_cursor]
 retf
