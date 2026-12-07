/* Controller-only input sequence. Values use the harness pad masks. */
static unsigned scoring_schedule(unsigned frame) {
    if (frame < 60) return 0;
    if (frame < 70) return 16;
    if (frame < 126) return 128;
    if (frame < 127) return 0;
    if (frame < 130) return 24;
    if (frame < 194) return 128;
    if (frame < 195) return 0;
    if (frame < 202) return 40;
    if (frame < 206) return 32;
    if (frame < 272) return 128;
    if (frame < 273) return 0;
    if (frame < 290) return 32;
    if (frame < 352) return 128;
    if (frame < 353) return 0;
    return 0;
}
