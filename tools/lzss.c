// Okumura LZSS as used by Apple kernelcache (N=4096,F=18,THRESHOLD=2, fill ' ')
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#define N 4096
#define F 18
#define THRESHOLD 2
#define NIL N
static int decompress(uint8_t*dst,int dstlen,const uint8_t*src,int srclen){
  uint8_t text_buf[N+F-1]; uint8_t*d=dst,*de=dst+dstlen; const uint8_t*s=src,*se=src+srclen;
  int i,j,k,r,c; unsigned flags=0;
  for(i=0;i<N-F;i++)text_buf[i]=' '; r=N-F;
  for(;;){ if(((flags>>=1)&0x100)==0){ if(s<se)c=*s++; else break; flags=c|0xFF00; }
    if(flags&1){ if(s<se)c=*s++; else break; if(d<de)*d++=c; else break; text_buf[r++]=c; r&=N-1; }
    else { if(s<se)i=*s++; else break; if(s<se)j=*s++; else break; i|=((j&0xF0)<<4); j=(j&0x0F)+THRESHOLD;
      for(k=0;k<=j;k++){ c=text_buf[(i+k)&(N-1)]; if(d<de)*d++=c; else goto out; text_buf[r++]=c; r&=N-1; } } }
out: return d-dst; }
// compression (Okumura binary tree)
static int match_position,match_length,lson[N+1],rson[N+257],dad[N+1]; static uint8_t tb[N+F-1];
static void init_tree(void){int i;for(i=N+1;i<=N+256;i++)rson[i]=NIL;for(i=0;i<N;i++)dad[i]=NIL;}
static void insert_node(int r){int i,p,cmp=1;uint8_t*key=&tb[r];p=N+1+key[0];rson[r]=lson[r]=NIL;match_length=0;
 for(;;){ if(cmp>=0){ if(rson[p]!=NIL)p=rson[p]; else{rson[p]=r;dad[r]=p;return;} } else { if(lson[p]!=NIL)p=lson[p]; else{lson[p]=r;dad[r]=p;return;} }
  for(i=1;i<F;i++) if((cmp=key[i]-tb[p+i])!=0)break;
  if(i>match_length){match_position=p;if((match_length=i)>=F)break;} }
 dad[r]=dad[p];lson[r]=lson[p];rson[r]=rson[p];dad[lson[p]]=r;dad[rson[p]]=r; if(rson[dad[p]]==p)rson[dad[p]]=r; else lson[dad[p]]=r; dad[p]=NIL;}
static void delete_node(int p){int q;if(dad[p]==NIL)return;if(rson[p]==NIL)q=lson[p];else if(lson[p]==NIL)q=rson[p];else{q=lson[p];if(rson[q]!=NIL){do{q=rson[q];}while(rson[q]!=NIL);rson[dad[q]]=lson[q];dad[lson[q]]=dad[q];lson[q]=lson[p];dad[lson[p]]=q;}rson[q]=rson[p];dad[rson[p]]=q;}
 dad[q]=dad[p]; if(rson[dad[p]]==p)rson[dad[p]]=q; else lson[dad[p]]=q; dad[p]=NIL;}
static long skip_at=-1,nth=0; /* emit the n-th 3-byte match as a literal, to tune the output size */
static int compress(uint8_t*dst,const uint8_t*src,int srclen){
 const uint8_t*se=src+srclen; uint8_t*d=dst; int i,c,len,r,s,last_match_length,code_buf_ptr; uint8_t code_buf[17],mask;
 init_tree(); code_buf[0]=0; code_buf_ptr=mask=1; s=0;r=N-F;
 for(i=s;i<r;i++)tb[i]=' ';
 for(len=0;len<F&&src<se;len++)tb[r+len]=*src++;
 if(len==0)return 0;
 for(i=1;i<=F;i++)insert_node(r-i); insert_node(r);
 do{ if(match_length>len)match_length=len;
  if(match_length==THRESHOLD+1&&skip_at>=0&&nth++==skip_at)match_length=1;
  if(match_length<=THRESHOLD){match_length=1;code_buf[0]|=mask;code_buf[code_buf_ptr++]=tb[r];}
  else{code_buf[code_buf_ptr++]=(uint8_t)match_position;code_buf[code_buf_ptr++]=(uint8_t)(((match_position>>4)&0xF0)|(match_length-(THRESHOLD+1)));}
  if((mask<<=1)==0){for(i=0;i<code_buf_ptr;i++)*d++=code_buf[i];code_buf[0]=0;code_buf_ptr=mask=1;}
  last_match_length=match_length;
  for(i=0;i<last_match_length&&src<se;i++){c=*src++;delete_node(s);tb[s]=c;if(s<F-1)tb[s+N]=c;s=(s+1)&(N-1);r=(r+1)&(N-1);insert_node(r);}
  while(i++<last_match_length){delete_node(s);s=(s+1)&(N-1);r=(r+1)&(N-1);if(--len)insert_node(r);}
 }while(len>0);
 if(code_buf_ptr>1)for(i=0;i<code_buf_ptr;i++)*d++=code_buf[i];
 return d-dst;}
static uint32_t adler(const uint8_t*b,int n){uint32_t a=1,c=0;for(int i=0;i<n;i++){a=(a+b[i])%65521;c=(c+a)%65521;}return (c<<16)|a;}
static uint32_t be(const uint8_t*p){return p[0]<<24|p[1]<<16|p[2]<<8|p[3];}
static void wbe(uint8_t*p,uint32_t v){p[0]=v>>24;p[1]=v>>16;p[2]=v>>8;p[3]=v;}
static uint8_t*rd(const char*f,long*n){FILE*fp=fopen(f,"rb");if(!fp){perror(f);exit(1);}fseek(fp,0,2);*n=ftell(fp);rewind(fp);uint8_t*b=malloc(*n);fread(b,1,*n,fp);fclose(fp);return b;}
int main(int argc,char**argv){ long n; if(argc<4){fprintf(stderr,"d in.complzss out.raw | c in.raw out.complzss\n");return 1;}
 uint8_t*in=rd(argv[2],&n);
 if(argv[1][0]=='d'){ uint32_t ad=be(in+8),ul=be(in+12),cl=be(in+16); uint8_t*o=malloc(ul+16); int got=decompress(o,ul,in+0x180,cl);
   uint32_t a=adler(o,got); fprintf(stderr,"hdr adler %08x ulen %u clen %u -> got %d adler %08x %s\n",ad,ul,cl,got,a,a==ad?"OK":"BAD");
   FILE*f=fopen(argv[3],"wb");fwrite(o,1,got,f);fclose(f); return a==ad?0:2; }
 if(argc>4)skip_at=atol(argv[4]);
 uint8_t*o=calloc(1,n*2+0x200); int cl=compress(o+0x180,in,n); memcpy(o,"complzss",8); wbe(o+8,adler(in,n)); wbe(o+12,n); wbe(o+16,cl);
 FILE*f=fopen(argv[3],"wb");fwrite(o,1,0x180+cl,f);fclose(f); fprintf(stderr,"compressed %ld -> %d\n",n,cl); return 0; }
