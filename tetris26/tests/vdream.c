// SPDX-License-Identifier: MIT
#include "vsmile/vsmile.h"
#include "video.h"
#include "threads.h"
#include "sound.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned audio_nonzero;
static unsigned long long cycles;
int32_t __real_CPU_Tick(void);
int32_t __wrap_CPU_Tick(void) {
    int32_t elapsed=__real_CPU_Tick();
    cycles+=elapsed;
    return elapsed;
}
static unsigned long long cycle_count(void) { return cycles; }
static void frame(void) {
    VSmile_RunFrame();
    int16_t audio[4096];
    unsigned count=Sound_Pull(audio,2048);
    for(unsigned i=0;i<count*2;i++)audio_nonzero+=audio[i]!=0;
    if (VSmile_IsHalted()) {
        fprintf(stderr, "Halt %06x: %s\n", CPU_GetCSPC(), VSmile_GetHaltReason());
        exit(2);
    }
}
static void write_word(unsigned a,unsigned v) { Bus_Store(a,v); }
static unsigned read_word(unsigned address) { return Bus_Load(address); }
static void controller(unsigned pad) {
    unsigned native = 0;
    if (pad & 0x10) native |= 1u << INPUT_LEFT;
    if (pad & 0x20) native |= 1u << INPUT_RIGHT;
    if (pad & 0x40) native |= 1u << INPUT_UP;
    if (pad & 0x80) native |= 1u << INPUT_DOWN;
    if (pad & 1) native |= 1u << INPUT_GREEN;
    if (pad & 2) native |= 1u << INPUT_BLUE;
    if (pad & 0x08) native |= 1u << INPUT_RED;
    if (pad & 0x100) native |= 1u << INPUT_ENTER;
    VSmile_SetInput(0, native);
}
static unsigned pixel(unsigned i) {
    Frame image = Video_GetFrame();
    assert(image.width == 320 && image.height == 240);
    unsigned p = image.pixels[i];
    return ((p & 255) >> 3) << 10 | ((p >> 11) & 31) << 5 | ((p >> 19) & 31);
}
#define CORE_NAME "vdream"
#include "checks.h"

int main(int argc, char **argv) {
    assert(argc == 4);
    Sound_Init(48000,8192);
    Threads_Init(1);
    Video_Init(320, 240);
    assert(VSmile_Init(CONSOLE_VSMILE));
    VSmile_SetJit(false);
    VSmile_SetHleBios(true);
    assert(VSmile_LoadRom(argv[1]));
    check_game(argv[2], argv[3]);
    VSmile_Cleanup();
    Video_Shutdown();
    Threads_Shutdown();
}