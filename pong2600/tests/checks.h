/* MIT. Native execution tests. Controller integration + isolated injected scenarios. */
enum { HELD=0x20,TICKS=0x23,P0=0x30,P1,BX,BY,DIR,COOL,S0,S1,PAUSE,WIN,ENABLED,HIT,SCORER,READY };
static unsigned checks=0;
static void require(int ok,const char *msg) { checks++; if(!ok) { fprintf(stderr,"%s FAIL %s tick=%u p=%u/%u ball=%u/%u dir=%u score=%u/%u pause=%u held=%x\n",CORE_NAME,msg,read_word(TICKS),read_word(P0),read_word(P1),read_word(BX),read_word(BY),read_word(DIR),read_word(S0),read_word(S1),read_word(PAUSE),read_word(HELD)); exit(1); } }
static void advance(unsigned n) { while(n--) frame(); }
static unsigned hash(void) { unsigned h=2166136261u; for(unsigned i=0;i<76800;i++) h=(h^pixel(i))*16777619u; return h; }
static void shot(void) { FILE *f=fopen("build/" CORE_NAME ".ppm","wb"); assert(f); fprintf(f,"P6\n320 240\n255\n");for(unsigned i=0;i<76800;i++){ unsigned p=pixel(i);fputc((p>>10&31)*255/31,f); fputc((p>>5&31)*255/31,f);fputc((p&31)*255/31,f);}fclose(f); }
static void inject(unsigned x,unsigned y,unsigned d,unsigned a,unsigned b,unsigned s,unsigned t,unsigned cool) { write_word(BX,x);write_word(BY,y);write_word(DIR,d);write_word(P0,a);write_word(P1,b);write_word(S0,s);write_word(S1,t);write_word(PAUSE,0);write_word(WIN,0);write_word(COOL,cool);write_word(ENABLED,1); }
/* Independent source-rule reference. One NextFrame overscan, no hardware timing. */
static unsigned parity=0;
static FILE *trace;
static unsigned shape_hit(unsigned x,unsigned y,unsigned p,unsigned px) {
 static const unsigned masks[33]={0,24,60,60,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,126,60,60,24};
 for(unsigned row=0;row<4;row++){int local=(int)y+row-(int)p;if(local<0||local>=33)continue;for(unsigned col=0;col<8;col++)if((masks[local]&(128>>col))&&px+col>=x&&px+col<=x+1)return 1;}
 return 0;
}
static void step_checked(void) {
 unsigned a=read_word(P0),b=read_word(P1),x=read_word(BX),y=read_word(BY),d=read_word(DIR),c=read_word(COOL),s=read_word(S0),t=read_word(S1),p=read_word(PAUSE),w=read_word(WIN),en=read_word(ENABLED),h=read_word(HELD),tick=read_word(TICKS);
 unsigned hit=en && (shape_hit(x,y,a,10)||shape_hit(x,y,b,148));
 fprintf(trace,"%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",a,b,x,y,d,c,s,t,p,w,en,h);
 if(x==157){p=s==20?160:20;w|=s==20;x=100;d^=64;s++;}
 if(x==8){p=t==20?160:20;w|=t==20;x=50;d^=64;t++;}
 if(!p){x+=(d&64)?1:-1;y+=(d&128)?1:-1;en=1;if(h&64)a+=2;if(h&128)a-=2;if(h&1)b+=2;if(h&2)b-=2;}else en=0;
 if((int)a<2)a=2; if(a>=124)a=123;if((int)b<2)b=2;if(b>=124)b=123;
 if(c)c--;else if(hit){d^=64;c=10;}
 if(y==154||y==2)d^=128;
 if(p){p--;if(!p&&w){a=80;b=37;x=50;y=140;d=c=s=t=w=0;en=1;}}
 frame();
 for(unsigned j=P0;j<=ENABLED;j++)fprintf(trace,",%u",read_word(j));fputc('\n',trace);
 require(read_word(TICKS)==((tick+1)&65535),"one native tick per frame");
 require(read_word(P0)==a&&read_word(P1)==b&&read_word(BX)==x&&read_word(BY)==y&&read_word(DIR)==d&&read_word(COOL)==c&&read_word(S0)==s&&read_word(S1)==t&&read_word(PAUSE)==p&&read_word(WIN)==w&&read_word(ENABLED)==en,"source-rule state parity");parity++;
}
static void check_game(void) {
 trace=fopen("build/" CORE_NAME "-trace.csv","w");assert(trace);
 advance(100);require(read_word(READY)==0x5047,"boot");require(read_word(0x2862)==1,"vblank enabled");
 controller(256);advance(8);controller(0);advance(8);
 require(read_word(S0)==0&&read_word(S1)==0,"controller reset clears scores");
 unsigned before=hash();
 controller(64|1);advance(8);
 unsigned a=read_word(P0),b=read_word(P1),moved=0;
 for(unsigned i=0;i<10;i++){step_checked();unsigned next=read_word(P0);moved+=next==a+2; a=next;}
 require(moved==10&&read_word(P1)>b,"both held paddles continuously move");
 require(hash()!=before,"gameplay changes framebuffer"); shot();
 controller(0);advance(8);a=read_word(P0);b=read_word(P1);advance(5);require(read_word(P0)==a&&read_word(P1)==b,"release stops paddles");
 controller(128|2);advance(180);require(read_word(P0)==2&&read_word(P1)==2,"both lower bounds");
 controller(64|1);advance(180);require(read_word(P0)==123&&read_word(P1)==123,"both upper bounds");
 controller(0);advance(8);
 unsigned silent=audio_nonzero;
 inject(80,153,128,80,37,0,0,0);step_checked();require(read_word(DIR)==0,"top wall bounce");
 require(audio_nonzero>silent,"collision produces actual audio samples");
 inject(80,3,0,80,37,0,0,0);step_checked();require(read_word(DIR)==128,"bottom wall bounce");
 inject(14,90,0,80,37,0,0,0);step_checked();require(read_word(COOL)==10&&(read_word(DIR)&64),"left paddle collision");
 inject(151,45,64,80,37,0,0,0);step_checked();require(read_word(COOL)==10&&!(read_word(DIR)&64),"right paddle collision");
 inject(14,90,0,80,37,0,0,5);step_checked();require(read_word(COOL)==4&&read_word(DIR)==0,"collision cooldown");
 inject(157,80,64,80,37,9,0,0);step_checked();require(read_word(S0)==10&&read_word(PAUSE)==19&&!read_word(ENABLED),"point + decimal carry + pause");
 for(unsigned i=0;i<20;i++)step_checked(); require(read_word(ENABLED)==1,"serve resumes");
 inject(8,80,0,80,37,0,19,0);step_checked();require(read_word(S1)==20&&!read_word(WIN),"20 is not win in source");
 inject(8,80,0,80,37,0,20,0);step_checked();require(read_word(S1)==21&&read_word(WIN)&&read_word(PAUSE)==159,"source 21-point win");
 for(unsigned i=0;i<159;i++)step_checked();require(read_word(S0)==0&&read_word(S1)==0&&read_word(BX)==50&&read_word(BY)==140,"winner automatic fresh game");
 for(unsigned i=0;i<1200;i++)step_checked();
 /* Exercise the silhouette edges, not just the solid paddle middle. */
 for(unsigned side=0;side<2;side++)
  for(unsigned x=8;x<=18;x++)
   for(unsigned y=76;y<=114;y++) {
    inject(x+(side?138:0),y,side?64:0,80,80,0,0,0);
    step_checked();
   }
 inject(80,80,0,80,37,12,17,0);
 controller(256);advance(8);controller(0);advance(8);
 require(read_word(S0)==0&&read_word(S1)==0&&!read_word(WIN),"public reset after accumulated score");
 fclose(trace);
 printf("%s PASS: %u assertions, %u source-rule parity ticks; public controller movement/release/bounds/reset and rendered changes; injected bounce/points/cooldown/win scenarios\n",CORE_NAME,checks,parity);
}