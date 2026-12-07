/* SPDX-License-Identifier: MIT */
#include <time.h>
#include "scoring-input.h"

#define WELL_ADDR (0x800+5*64+7)
static unsigned captured[76800];
static unsigned rgb(unsigned p) { return (p & 31) * 255 / 31; }

static void dump(FILE *file) {
    for (unsigned i=0; i<76800; i++) {
        unsigned p=captured[i];
        fputc(rgb(p>>10),file);
        fputc(rgb(p>>5),file);
        fputc(rgb(p),file);
    }
}

static unsigned schedule(unsigned f) {
    if (f >= 106 && f < 128) return 16;
    if (f >= 65 && f < 90) return 32;
    if (f >= 91 && f < 101) return 8;
    if (f >= 140 && f < 780) return 128;
    if (f >= 810 && f < 830) return 256;
    return 0;
}

static void check_game(const char *directory, const char *mode) {
    char path[1024];
    const int fixture = strcmp(mode, "fixture") == 0;
    const int scoring = strcmp(mode, "scoring") == 0;
    snprintf(path,sizeof(path),"%s/%s%s.trace",directory,CORE_NAME,fixture?"-fixture":scoring?"-scoring":"");
    FILE *trace=fopen(path,"w");
    assert(trace);
    FILE *video=NULL;
    if (scoring && strcmp(CORE_NAME,"vdream")==0) {
        snprintf(path,sizeof(path),"%s/gameplay.rgb",directory);
        video=fopen(path,"wb");
        assert(video);
    }
    unsigned previous=0, changes=0, frame_hash=0, last_hash=0, visual_cells=0;
    unsigned score_pixels=0, score_changes=0, last_score=0, count=fixture?75:scoring?390:870;
    struct timespec begin, end;
    unsigned long long cycle_start=cycle_count();
    timespec_get(&begin,TIME_UTC);
    for (unsigned f=0; f<count; f++) {
        unsigned board[220];
        for(unsigned y=0;y<22;y++)
            for(unsigned x=0;x<10;x++) board[y*10+x]=read_word(WELL_ADDR+y*64+x);
        int inject = fixture && f == 16;
        if (inject) {
            // Four full bottom rows; score 0095 should become 0105.
            for(unsigned row=0;row<4;row++){
                write_word(0x180+row,63);
                write_word(0x196+row,15);
            }
            write_word(0x1f1,0x95);
            write_word(0x1ef,4);
        }
        unsigned well_before[44], holding=read_word(0x23);
        for(unsigned i=0;i<44;i++) well_before[i]=read_word(0x180+i);
        controller(fixture?0:scoring?scoring_schedule(f):schedule(f));
        frame();
        unsigned now=read_word(0x21);
        if (now != previous) {
            assert(now == previous+1);
            fprintf(trace,"{\"tick\":%u,\"frame\":%u,\"pad\":%u,\"reset\":%u,\"uart_count\":%u,\"uart_last\":%u,\"ram\":\"",
                    now,f,read_word(0x22),read_word(0x23),read_word(0x32),read_word(0x33));
            for(unsigned i=0;i<128;i++) fprintf(trace,"%02x",read_word(0x180+i));
            fputc('"',trace);
            if(inject) {
                fputs(",\"fixture\":[",trace);
                for(unsigned row=0;row<4;row++) fprintf(trace,"[%u,63],[%u,15],",0x80+row,0x96+row);
                fputs("[241,149],[239,4]]",trace);
            }
            fputs("}\n",trace);
            previous=now;
            if (!holding) for(unsigned y=0;y<22;y++) for(unsigned x=0;x<10;x++) {
                unsigned row=21-y;
                unsigned occupied=x<6 ? (well_before[row] & (32u>>x)) :
                                        (well_before[22+row] & (1u<<(x-6)));
                unsigned tile=read_word(WELL_ADDR+y*64+x);
                assert(occupied ? tile>=4 && tile<=9 : tile==2);
            }
        } else {
            assert(!inject);
        }
        if (strcmp(CORE_NAME,"veesem")==0) {
            // This core returns at line 239, after drawing the updated map.
            for(unsigned y=0;y<22;y++)
                for(unsigned x=0;x<10;x++) board[y*10+x]=read_word(WELL_ADDR+y*64+x);
        }
        if(f<4) continue;
        frame_hash=2166136261u;
        unsigned score_hash=2166136261u;
        for(unsigned i=0;i<76800;i++){
            unsigned p=pixel(i);
            captured[i]=p;
            frame_hash=(frame_hash^p)*16777619u;
            if(i/320>=80 && i/320<92 && i%320>=184 && i%320<216)
                score_hash=(score_hash^p)*16777619u;
        }
        if(frame_hash!=last_hash) changes++;
        last_hash=frame_hash;
        if(score_hash!=last_score) score_changes++;
        last_score=score_hash;
        for(unsigned y=0;y<22;y++) for(unsigned x=0;x<10;x++){
            unsigned p=captured[(43+y*8)*320+59+x*8];
            unsigned tile=board[y*10+x];
            if(tile>=2 && tile<=9){
                const unsigned colors[]={0x10a7,0x2a10,0x72a4,0x1ed6,0x4a7c,0x6d6d,0x57a8,0x651b};
                if(p!=colors[tile-2]) {
                    fprintf(stderr,"%s frame %u cell %u,%u tile %u pixel %04x expected %04x\n",CORE_NAME,f,x,y,tile,p,colors[tile-2]);
                    exit(3);
                }
                visual_cells++;
            }
        }
        for(unsigned y=80;y<90;y++) for(unsigned x=184;x<216;x++)
            if(captured[y*320+x]==0x7b49) score_pixels++;
        if(video && f>=60 && f<377) dump(video);
        if((scoring && f==360) || (!scoring && !fixture && (f==235 || f==790)) || (fixture && f==25)) {
            snprintf(path,sizeof(path),"%s/%s-%u.ppm",directory,CORE_NAME,f);
            FILE *image=fopen(path,"wb");
            assert(image);
            fputs("P6\n320 240\n255\n",image);
            dump(image);
            fclose(image);
        }
    }
    timespec_get(&end,TIME_UTC);
    double seconds=(end.tv_sec-begin.tv_sec)+(end.tv_nsec-begin.tv_nsec)/1e9;
    fclose(trace);
    if(video) fclose(video);
    assert(previous == count-(strcmp(CORE_NAME,"veesem")==0));
    assert(audio_nonzero==0);
    assert(changes>5);
    assert(visual_cells>1000);
    assert(score_pixels>1000);
    if(fixture) assert(score_changes>2);
    if(scoring) assert(score_changes>1);
    unsigned long long cycles=cycle_count()-cycle_start;
    printf("{\"core\":\"%s\",\"mode\":\"%s\",\"frames\":%u,\"ticks\":%u,\"frame_changes\":%u,\"board_pixel_checks\":%u,\"score_patterns_changed\":%u,\"emulated_cycles\":%llu,\"emulated_fps\":%.6f,\"host_seconds\":%.6f,\"nonzero_audio_samples\":%u}\n",
           CORE_NAME,mode,count,previous,changes,visual_cells,score_changes,cycles,27000000.0*count/cycles,seconds,audio_nonzero);
}
