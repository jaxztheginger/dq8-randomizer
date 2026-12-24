// fight.c: plays out Dragon Quest VIII battles in bulk. Built and used by tools/simfight.py.
#include <stdint.h>
#include <math.h>
enum{NONE,PHYS,FIXED,LEVEL,HEAL,SLEEP,PARA,DEATH,SKIP,CRIT,PSYCHE,FLEE,SLAM,BLAST,FULLHEAL,CALL,DMGADD};
typedef struct{int32_t kind,all,mp;float a,b;}Move;                    // a,b: factor or range
typedef struct{int32_t hp,mp,agi,atk,def,lv,turns,regen;Move mv[6];}Mon;
typedef struct{float lo,hi;int32_t all,mp;}Spell;
typedef struct{int32_t hp,mp,agi,atk,def;float mult;int32_t nh,na,zing;Spell heal[6],att[10];}Hero;
typedef struct{int32_t w,lo,hi,id;}Slot;                                 // slots 0-4 mixed (0..hi of each), 5-9 one species (lo..hi)
typedef struct{Slot s[10];int32_t p2,p3,max,pw,pn;int32_t pid[4],pc[4];}Tile;
static uint64_t S; static inline double U(){S^=S<<13;S^=S>>7;S^=S<<17;return (S>>11)*(1.0/9007199254740992.0);}
static inline int I(int n){return (int)(U()*n);}
static double hit(double a,double d){double x=a/2-d/4,m=a/16;if(x<m)x=U()*m*2;else x*=.875+U()*.25;return x<1?(U()<.5):x;}
typedef struct{int id,hp,mp,sleep,para,tens;}MS; typedef struct{int hp,mp,sleep,skip,tens;}HS;
static double hurt(HS*h,const Hero*H,int n,int t,double x){ if(x>h[t].hp)x=h[t].hp; h[t].hp-=(int)(x+.5); if(h[t].hp<0)h[t].hp=0; if(h[t].sleep&&U()<.5)h[t].sleep=0; return x; }
static int pick(HS*h,int n){int c=0,k;for(k=0;k<n;k++)c+=h[k].hp>0;if(!c)return -1;c=I(c);for(k=0;k<n;k++)if(h[k].hp>0&&!c--)return k;return -1;}
// out: [0] wins [1] rounds [2] damage taken / party HP [3] deaths [4] healing / HP [5] monsters met [6] fights with a death [7] biggest single loss in one round / HP, summed
void fight(const Tile*T,const Mon*M,const Hero*H,int n,int trials,uint64_t seed,double mpshare,int herbs0,double*out){
  S=seed*0x9E3779B97F4A7C15ull|1; for(int i=0;i<20;i++)U(); double tot=0; for(int i=0;i<n;i++)tot+=H[i].hp; for(int i=0;i<8;i++)out[i]=0;
  for(int q=0;q<trials;q++){
    MS m[12];int c=0;double W=T->pw;for(int j=0;j<10;j++)W+=T->s[j].w; double r=U()*W;int s=-1;for(int j=0;j<10;j++){if(r<T->s[j].w){s=j;break;}r-=T->s[j].w;}
    #define ADD(ID,N) for(int z_=0;z_<(N)&&c<8;z_++){int d_=(ID);m[c].id=d_;m[c].hp=M[d_].hp;m[c].mp=M[d_].mp;m[c].sleep=m[c].para=m[c].tens=0;c++;}
    if(s<0){for(int j=0;j<4;j++)if(T->pid[j]>=0)ADD(T->pid[j],T->pc[j]);}
    else if(s>4){ADD(T->s[s].id,T->s[s].lo+I(T->s[s].hi-T->s[s].lo+1));}
    else{int left=T->max,used=1<<s,k=U()*(T->p2+T->p3)<T->p2?2:3;int now=s;while(k--&&left>0&&now>=0){int x=1+I(T->s[now].hi>0?T->s[now].hi:1);if(x>left)x=left;ADD(T->s[now].id,x);left-=x;
      double w=0;for(int j=0;j<5;j++)if(!(used>>j&1))w+=T->s[j].w;double y=U()*w;now=-1;for(int j=0;j<5;j++)if(!(used>>j&1)&&T->s[j].w){if(y<T->s[j].w){now=j;used|=1<<j;break;}y-=T->s[j].w;}}}
    if(!c){out[0]++;continue;} out[5]+=c;
    HS h[4];for(int i=0;i<n;i++){h[i].hp=H[i].hp;h[i].mp=(int)(H[i].mp*mpshare);h[i].sleep=h[i].skip=h[i].tens=0;}
    int herbs=herbs0,died=0,round=0,won=0;double took=0,healed=0,big=0;
    for(round=1;round<=60;round++){
      double lost=0;int ord[96];double key[96];int k=0;for(int i=0;i<n;i++){ord[k]=i;key[k++]=H[i].agi*(.5+U()*.5);}
      for(int i=0;i<c;i++){int t=M[m[i].id].turns,x=t==0?1:t==1||t==4?1+(U()<.5):t==2||t==5?2:t==6?1+I(2):t==3?3:2;while(x--&&k<96){ord[k]=100+i;key[k++]=M[m[i].id].agi*(.5+U()*.5);}}
      for(int a=1;a<k;a++){int o=ord[a];double v=key[a];int b=a-1;while(b>=0&&key[b]<v){key[b+1]=key[b];ord[b+1]=ord[b];b--;}key[b+1]=v;ord[b+1]=o;}
      for(int a=0;a<k;a++){
        int alive=0;for(int i=0;i<c;i++)alive+=m[i].hp>0;if(!alive){won=1;break;} if(pick(h,n)<0)break;
        if(ord[a]<100){int i=ord[a];if(h[i].hp<=0)continue;if(h[i].skip){h[i].skip--;continue;}if(h[i].sleep){if(U()<.4)h[i].sleep=0;else continue;}
          int low=-1,bad=0,dead=-1;double f=.5;for(int j=0;j<n;j++){if(h[j].hp<=0){dead=j;continue;}double g=(double)h[j].hp/H[j].hp;if(g<.55)bad++;if(g<f){f=g;low=j;}}
          if(dead>=0&&H[i].zing&&h[i].mp>=8&&U()<.7){h[i].mp-=8;if(U()<(H[i].zing>1?1:.5))h[dead].hp=H[dead].hp/2;continue;}
          if(low>=0){int b=-1;double bv=0;for(int j=0;j<H[i].nh;j++)if(h[i].mp>=H[i].heal[j].mp){double v=0;for(int g=0;g<n;g++)if(h[g].hp>0&&(H[i].heal[j].all||g==low)){double w=H[g].hp-h[g].hp;v+=w<H[i].heal[j].hi?w:H[i].heal[j].hi;}v-=H[i].heal[j].mp*2;if(v>bv){bv=v;b=j;}}
            if(b>=0){h[i].mp-=H[i].heal[b].mp;for(int g=0;g<n;g++)if(h[g].hp>0&&(H[i].heal[b].all||g==low)){int w=H[g].hp-h[g].hp,x=(int)(H[i].heal[b].lo+U()*(H[i].heal[b].hi-H[i].heal[b].lo));if(x>w)x=w;h[g].hp+=x;healed+=x;}continue;}
            if(herbs>0&&f<.4){herbs--;int w=H[low].hp-h[low].hp,x=30+I(11);if(x>w)x=w;h[low].hp+=x;healed+=x;continue;}}
          int t=-1;for(int j=0;j<c;j++)if(m[j].hp>0&&(t<0||m[j].hp<m[t].hp))t=j;
          double wd=hit(H[i].atk,M[m[t].id].def)*H[i].mult,wv=wd<m[t].hp?wd:m[t].hp;int b=-1;double bv=wv*1.3;
          for(int j=0;j<H[i].na;j++)if(h[i].mp>=H[i].att[j].mp){double av=(H[i].att[j].lo+H[i].att[j].hi)/2,v=0;for(int g=0;g<c;g++)if(m[g].hp>0&&(H[i].att[j].all==2||g==t||(H[i].att[j].all==1&&m[g].id==m[t].id)))v+=(av<m[g].hp?av:m[g].hp)*.85;if(v>bv){bv=v;b=j;}}
          if(b>=0){h[i].mp-=H[i].att[b].mp;for(int g=0;g<c;g++)if(m[g].hp>0&&(H[i].att[b].all==2||g==t||(H[i].att[b].all==1&&m[g].id==m[t].id))&&U()<.85)m[g].hp-=(int)(H[i].att[b].lo+U()*(H[i].att[b].hi-H[i].att[b].lo));}
          else{if(U()<.03)wd=H[i].atk;m[t].hp-=(int)(wd+.5);}
        }else{MS*e=&m[ord[a]-100];if(e->hp<=0)continue;const Mon*E=&M[e->id];const Move*v=&E->mv[I(6)];if(v->mp&&e->mp<v->mp)v=0;else e->mp-=v?v->mp:0;
          double tens=e->tens==0?1:e->tens==1?1.7:e->tens==2?3:e->tens==3?5:7.5;int t=pick(h,n);double x;
          if(!v){double z=hurt(h,H,n,t,hit(E->atk,H[t].def)*tens);lost+=z;e->tens=0;continue;}
          switch(v->kind){
            case PHYS:case CRIT:case DMGADD:case FIXED:case LEVEL:case SLAM:case BLAST:
              for(int g=0;g<n;g++)if(h[g].hp>0&&(v->all||g==t)){
                if(v->kind==PHYS)x=hit(E->atk,H[g].def)*v->a;else if(v->kind==CRIT)x=E->atk*(.95+U()*.1);else if(v->kind==DMGADD)x=hit(E->atk,H[g].def)*v->a+v->b;
                else if(v->kind==FIXED)x=v->a+U()*(v->b-v->a);else if(v->kind==LEVEL)x=(E->lv*v->a+v->b)*(.9+U()*.2);else if(v->kind==SLAM)x=h[g].hp*v->a;else x=E->hp*v->a;
                if(v->kind<=PHYS&&U()<.02)continue; lost+=hurt(h,H,n,g,x*tens);}
              e->tens=0;if(v->kind==BLAST&&v->b>0)e->hp=0;break;
            case HEAL:case FULLHEAL:{int b=-1;double f=.95;for(int g=0;g<c;g++)if(m[g].hp>0){double y=(double)m[g].hp/M[m[g].id].hp;if(y<f){f=y;b=g;}}if(b>=0)for(int g=0;g<c;g++)if(m[g].hp>0&&(v->all||g==b)){m[g].hp+=(int)(v->a+U()*(v->b-v->a));if(m[g].hp>M[m[g].id].hp)m[g].hp=M[m[g].id].hp;}}break;
            case SLEEP:case PARA:for(int g=0;g<n;g++)if(h[g].hp>0&&(v->all||g==t)&&U()<v->a)h[g].sleep=1;break;
            case SKIP:for(int g=0;g<n;g++)if(h[g].hp>0&&(v->all||g==t)&&U()<v->a)h[g].skip=1;break;
            case DEATH:for(int g=0;g<n;g++)if(h[g].hp>0&&(v->all||g==t)&&U()<v->a)lost+=hurt(h,H,n,g,h[g].hp);break;
            case PSYCHE:e->tens+=(int)v->a;if(e->tens>4)e->tens=4;break;
            case FLEE:e->hp=0;break;
            case CALL:if(c<8&&U()<.5){ADD(e->id,1);}break;
            default:break;}
        }}
      took+=lost;if(lost>big)big=lost; int al=0;for(int i=0;i<c;i++){if(m[i].hp>0){al++;if(M[m[i].id].regen){m[i].hp+=M[m[i].id].regen;if(m[i].hp>M[m[i].id].hp)m[i].hp=M[m[i].id].hp;}}}
      if(!al)won=1;if(won||pick(h,n)<0)break;}
    for(int i=0;i<n;i++)died+=h[i].hp<=0; out[0]+=won&&pick(h,n)>=0;out[1]+=round;out[2]+=took/tot;out[3]+=died;out[4]+=healed/tot;out[6]+=died>0;out[7]+=big/tot;
  }
  for(int i=0;i<8;i++)out[i]/=trials;
}
