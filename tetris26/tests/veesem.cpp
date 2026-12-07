// SPDX-License-Identifier: MIT
#include "core/vsmile/vsmile.h"
#include <fstream>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <cstring>

// Read-only bus observation against the unmodified core. Inputs use UpdateJoystick.
struct BusMember { using Type = Spg200 VSmile::*; friend Type bus_member(BusMember); };
template<typename Tag, typename Tag::Type member>
struct Observer { friend typename Tag::Type bus_member(Tag) { return member; } };
template struct Observer<BusMember, &VSmile::spg200_>;

static VSmile *console;
static unsigned audio_nonzero;
struct CycleMember { using Type = uint64_t Spg200::*; friend Type cycle_member(CycleMember); };
template<typename Tag, typename Tag::Type member>
struct CycleObserver { friend typename Tag::Type cycle_member(Tag) { return member; } };
template struct CycleObserver<CycleMember, &Spg200::cycle_count_>;
static unsigned long long cycle_count() {
    return (console->*bus_member(BusMember{})).*cycle_member(CycleMember{});
}
static void frame() {
    console->RunFrame();
    auto audio=console->GetAudio();
    for(auto sample:audio)audio_nonzero+=sample!=0x8000;
}
static void write_word(unsigned a,unsigned v) { (console->*bus_member(BusMember{})).WriteWord(a,v); }
static unsigned read_word(unsigned address) {
    return (console->*bus_member(BusMember{})).ReadWord(address);
}
static void controller(unsigned pad) {
    VSmile::JoyInput joy{};
    joy.x = pad & 0x20 ? 5 : pad & 0x10 ? -5 : 0;
    joy.y = pad & 0x40 ? 5 : pad & 0x80 ? -5 : 0;
    joy.green = (pad & 1) != 0;
    joy.blue = (pad & 2) != 0;
    joy.red = (pad & 8) != 0;
    joy.enter = (pad & 0x100) != 0;
    console->UpdateJoystick(joy);
}
static unsigned pixel(unsigned i) {
    auto picture = console->GetPicture();
    return picture[2*i] | ((picture[2*i+1] & 127) << 8);
}
#define CORE_NAME "veesem"
#include "checks.h"

int main(int argc, char **argv) {
    assert(argc == 4);
    auto system = std::make_unique<VSmile::SysRomType>();
    auto cartridge = std::make_unique<VSmile::CartRomType>();
    system->fill(0);
    cartridge->fill(0);
    std::ifstream file(argv[1], std::ios::binary);
    assert(file.read(reinterpret_cast<char *>(cartridge->data()), 4194304));
    auto owner = std::make_unique<VSmile>(std::move(system), std::move(cartridge),
        VSmile::CartType::STANDARD, nullptr, 0xe, false, VideoTiming::NTSC);
    console = owner.get();
    console->Reset();
    check_game(argv[2], argv[3]);
}