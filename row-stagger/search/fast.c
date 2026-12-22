/* The two slow steps of driver.py in C: _t3_emissions (rules to key presses) and transform_t3 (which copy of a mirrored
   letter, chiral swaps). Same results as the Python versions, which stay as the reference (fast.py compares them).
   Build: gcc -O2 -shared -fPIC -o libfast.so fast.c */
#include <stdint.h>
#include <string.h>
typedef uint32_t U; typedef uint8_t B;
typedef struct {
    B rule[128], let[128], sym[128];
    U ph[128];                       /* Shift symbol: its placeholder */
    B m1[128][8], m2[128][128][8];   /* Magic: the text it types, 0-ended */
    B ad[128][128], ms[128][2], a2[128][128][128];
    int nw; B wa[256], wb[256], wl[256], w[256][24];   /* T15 word pairs: first letter, second key, length of the rest, the rest + Space */
} R;
#define A(c) ((c)<128?(int)(c):0)
/* raw: text, low: the same in lower case; out, held: room for 2n. Returns the number of keys. */
long emit(int HOLD,const R*r,const U*raw,const U*low,long n,U*out,B*held,U SHIFT,U ENTER,long*saved){
    long o=0,sv=0; U prev=0,prev2=0; int lm=0,down=0,many=0;
    for(long i=0;i<n;i++){
        U c0=raw[i];
        if(r->nw&&(prev2==' '||prev2=='\n')){
            int hit=-1; for(int j=0;j<r->nw&&hit<0;j++) if(r->wa[j]==prev){ int l=r->wl[j],k=0; if(i+l<=n){ while(k<l&&raw[i+k]==r->w[j][k]) k++; if(k==l) hit=j; } }
            if(hit>=0){ int l=r->wl[hit]; out[o]=0xE100+r->wb[hit]; held[o++]=0; sv+=l-1; i+=l-1; if(l>1) prev2=r->w[hit][l-2]; else prev2=prev; prev=' '; lm=many=0; down=0; continue; }
        }
        if(c0=='\n'){ out[o]=ENTER; held[o++]=0; prev2=prev; prev='\n'; lm=many=0; down=0; continue; }
        if(c0<128&&r->ph[c0]){ if(HOLD&&many&&prev==' '&&!down){ down=1; sv++; } out[o]=r->ph[c0]; held[o++]=down?1:2; prev2=prev; prev=1; lm=many=0; down=1; continue; }
        U ch=low[i]; int cap=ch!=c0&&ch<128&&r->let[ch];
        if(cap&&!down){ if(HOLD&&many&&prev==' ') sv++; else { out[o]=SHIFT; held[o++]=0; } }
        if(cap) down=1; else if(c0!=' ') down=0;
        U e=ch; int M=0,p=A(prev),q=A(prev2),h=A(ch),act=prev<128&&r->rule[p]&&!lm,ms=act&&r->ms[p][0];
        if(act&&!cap&&!many&&!ms){
            const B*w=r->m2[q][p][0]?r->m2[q][p]:r->m1[p]; int l=0; while(w[l]) l++;
            if(l>1&&i+l<=n){ int k=0; while(k<l&&raw[i+k]==w[k]) k++;
                if(k==l){ out[o]='@'; held[o++]=0; sv+=l-1; i+=l-1; prev2=w[l-2]; prev=w[l-1]; many=1; continue; } }
        }
        if(act&&h){
            B a=r->ad[p][h];
            if(ms){ U c=r->ms[p][0],x=r->ms[p][1];
                if(cap&&(ch==c||ch==prev||ch==x)) e=ch; else if(ch==c) M=1; else if(ch==prev) e=x; else if(ch==x) e=c; else if(a) e=a; }
            else if(r->m1[p][0]){ if(!r->m1[p][1]&&r->m1[p][0]==ch) M=1; else if(a) e=a; }
            else if(a) e=a; else if(ch==prev) M=1;
            const B*w=r->m2[q][p];
            if(w[0]){ if(!w[1]&&w[0]==ch) M=1; else if(M){ M=0; e=a?a:ch; } }
            if(M&&(cap||(many&&!ms))){ M=0; e=a?a:ch; }
            if(r->a2[q][p][h]&&(r->a2[q][p][h]!=h||!M)){ M=0; e=r->a2[q][p][h]; }
        } 
        if(cap&&!M&&e<128&&r->sym[e]) e=ch;
        out[o]=M?'@':e; lm=M; many=0; held[o++]=down?1:0; prev2=prev; prev=ch;
    }
    *saved=sv; return o;
}
typedef struct { int f[128], hand[128], pos[128]; double x[128]; U mk[2], mt[2]; int mth[2]; int own, same, TA; U pair[128]; int ph[128]; } K;
/* f: finger 0-9, 20/21 a thumb, -1 none; mk: mirrored letters, mt: their thumb keys, mth: the thumb's hand */
static double st(const K*k,U a,U b){
    if(a>127||b>127||!k->pos[a]||!k->pos[b]) return 0; int f=k->f[a],g=k->f[b];
    if(f==g||(f<=4)!=(g<=4)||f==4||f==5||g==4||g==5) return 0;
    double d=k->x[a]-k->x[b]; if(d<0) d=-d; d-=0.25; if(d<0) d=0; int s=f>g?f-g:g-f; d=d/s; d=d*d-1; return 80*(d>0?d:0);
}
#define BK(c) ((c)>=0xE100&&(c)<0xE180?(c)-0xE100:(c))
void copies(const K*k,U*o,const B*held,long n){
    #define CP(c) ((c)&&((c)==k->mk[0]||(c)==k->mk[1]))
    #define F(j) ((j)<0||(j)>=n||BK(o[j])>127||CP(o[j])?-1:k->f[BK(o[j])])
    if(k->mk[0]||k->mk[1]) for(long i=0;i<n;i++) if(CP(o[i])){
        int m=o[i]==k->mk[0]?0:1; U key[2]={o[i],k->mt[m]}; int f[2]={k->f[o[i]],k->f[k->mt[m]]},h[2]={k->hand[o[i]],k->mth[m]};
        int ok[2]={1,1};
        if(held[i]){ int a=f[0]!=k->TA,b=f[1]!=k->TA; if(a||b){ ok[0]=a; ok[1]=b; } }
        if(ok[0]+ok[1]==1){ o[i]=key[ok[0]?0:1]; continue; }
        int n1=F(i-1),a1=F(i+1),n2=F(i-2),a2=F(i+2),a,b;
        a=f[0]!=n1&&f[0]!=a1; b=f[1]!=n1&&f[1]!=a1; if(a||b){ ok[0]=a; ok[1]=b; }
        a=ok[0]&&f[0]!=n2&&f[0]!=a2; b=ok[1]&&f[1]!=n2&&f[1]!=a2; if(a||b){ ok[0]=a; ok[1]=b; }
        if(ok[0]+ok[1]==1){ o[i]=key[ok[0]?0:1]; continue; }
        if(k->own){ o[i]=key[0]; continue; }
        U pk=i>0?BK(o[i-1]):0,nk=i+1<n&&!CP(o[i+1])?BK(o[i+1]):0; double c0=st(k,pk,key[0])+st(k,key[0],nk),c1=st(k,pk,key[1])+st(k,key[1],nk);
        if(c0!=c1){ double mn=c0<c1?c0:c1; ok[0]=c0<=mn+1e-9; ok[1]=c1<=mn+1e-9; if(ok[0]+ok[1]==1){ o[i]=key[ok[0]?0:1]; continue; } }
        int last=i>0&&BK(o[i-1])<128?k->hand[BK(o[i-1])]:-1;
        if(last<0||h[0]==h[1]){ o[i]=key[0]; continue; }
        o[i]=h[0]==(k->same?last:1-last)?key[0]:key[1];
    }
    int any=0; for(int c=0;c<128;c++) any|=k->pair[c]!=0;
    if(any){ int last=-1; for(long i=0;i<n;i++){ U c=o[i]; if(c>=0xE100&&c<0xE180){ if(k->hand[c-0xE100]>=0) last=k->hand[c-0xE100]; continue; } if(c<128&&k->pair[c]&&last==k->ph[c]) c=o[i]=k->pair[c]; if(c<128&&k->hand[c]>=0) last=k->hand[c]; } }
}
/* T15: costs that span 3 or 4 presses (driver.flow) */
void flow(const B*t,long n,const int*f,long*c){
    int r=0; c[0]=c[1]=c[2]=c[3]=0;
    for(long i=1;i<n;i++){
        int a=f[t[i-1]],b=f[t[i]]; r=a>=0&&b>=0&&a!=b&&(a<=4)==(b<=4)?r+1:0;
        if(r==4) c[1]++; else if(r>4) c[2]++;
        if(r&&i>1&&f[t[i-2]]==a&&t[i-2]!=t[i-1]) c[3]++;
        if(i>2&&b>=0&&f[t[i-3]]==b&&t[i-3]!=t[i]&&a!=b&&f[t[i-2]]!=b) c[0]++;
    }
}
