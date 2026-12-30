
#include <cuda_runtime.h>
#include <math.h>
using ll=long long;
constexpr int W=16;
__device__ ll split(ll v, double *out){
 ll q=(v+500)/1000;
 if(v+500<0 && (v+500)%1000) --q;
 *out=double(v-q*1000);return q;
}

__global__ void fold(const double* a,double* x,ll* carry,int m,int* flags,double scale){
 // shared transpose: coalesced reads, one thread per carry chain.
 __shared__ ll tile[128][17];
 int tid=threadIdx.x,base=blockIdx.x*128*W,j=base/W+tid,n=m/W;
 double worst=0;
 for(int k=tid;k<128*W;k+=128){
 int i=base+k;
 if(i<n*W){
  double u=a[i]*scale,v=a[i+m]*scale;
  ll l=__double2ll_rn(u),h=__double2ll_rn(v);
  worst=fmax(worst,fmax(fabs(u-l),fabs(v-h)));
  if(!(fabs(u)<8.5e13 && fabs(v)<8.5e13)){atomicOr(flags,1);l=h=0;}
  tile[k/W][k%W]=l-OFFSET*h;
 }}
 __syncthreads();
 if(j<n){
  ll c=0;
  #pragma unroll
  for(int z=0;z<W;z++){double r;c=split(tile[tid][z]+c,&r);tile[tid][z]=ll(r);}
  if(j==n-1)for(int i=n*W;i<m;i++){
   double u=a[i]*scale,v=a[i+m]*scale;
   ll l=__double2ll_rn(u),h=__double2ll_rn(v);
   worst=fmax(worst,fmax(fabs(u-l),fabs(v-h)));
   if(!(fabs(u)<8.5e13 && fabs(v)<8.5e13)){atomicOr(flags,1);l=h=0;}
   c=split(l-OFFSET*h+c,x+i);
  }
  carry[j]=c;
 }
 __syncthreads();
 for(int k=tid;k<128*W;k+=128)if(base+k<n*W)x[base+k]=double(tile[k/W][k%W]);
 for(int z=16;z;z>>=1)worst=fmax(worst,__shfl_down_sync(0xffffffff,worst,z));
 if(!(tid%32)){
 if(worst>=0.375)atomicOr(flags,2);
 atomicMax(flags+1,__float_as_int((float)worst));}
}
__global__ void correct(double*x,const ll*carry,int m,int*flags,int verify){
 int j=blockIdx.x*blockDim.x+threadIdx.x,n=m/W;
 if(j>=n)return;
 ll c=carry[j?j-1:n-1]; int i=j*W;
 // Unroll the wrapped coefficient in two parts so OFFSET*c never overflows.
 if(j==0){
   ll hi=c/1000,lo=c%1000;
   c=split(ll(x[0])-OFFSET*lo,x)-OFFSET*hi;i++;
 }
 for(;i<j*W+10;i++) c=split(ll(x[i])+c,x+i);
 if(c>1||c< -1)atomicOr(flags,4);
 x[i]+=double(c);
 if(verify){
  int end=j==n-1?m:(j+1)*W;
  for(int k=j*W;k<end;k++)if(x[k]!=(k==0?LOW:k==1?MID:HIGH))atomicOr(flags,8);
 }
}
extern "C" int run(double*a,double*x,ll*c,int m,int*flags,int verify,cudaStream_t stream,double scale){
 int blocks=(m/W+127)/128;
 fold<<<blocks,128,0,stream>>>(a,x,c,m,flags,scale);
 correct<<<blocks,128,0,stream>>>(x,c,m,flags,verify);
 return cudaGetLastError();
}
__global__ void pair_square(double2* y,int n,const double2* w){
 int k=blockIdx.x*blockDim.x+threadIdx.x;
 if(k>n/2)return;
 int h=k?n-k:0;
 double2 a=y[k],b=y[h],z=w[k];
 double er=(a.x+b.x)*.5,ei=(a.y-b.y)*.5;
 double orr=(a.y+b.y)*.5,oi=(b.x-a.x)*.5;
 double u=orr*orr-oi*oi,v=2*orr*oi;
 double r=er*er-ei*ei+z.x*u-z.y*v;
 double i=2*er*ei+z.x*v+z.y*u;
 double p=2*(er*orr-ei*oi),q=2*(er*oi+ei*orr);
 y[k]=make_double2(r-q,i+p);
 if(h!=k)y[h]=make_double2(r+q,p-i);
}
extern "C" int fuse(double2*y,int n,double2*w,cudaStream_t stream){
 pair_square<<<(n/2+256)/256,256,0,stream>>>(y,n,w);return cudaGetLastError();
}
