#include <cuda_runtime.h>
#include <cstdint>
#include <cmath>
#include <vector>

__constant__ double D_L_P = 1.616255e-35;
__constant__ double D_PLANCK_GRAV = 2.0 * 1.616255e-35 / 2.176434e-8;
__constant__ double D_MC = 299792458.0;
__constant__ double D_MC_SQ = 299792458.0 * 299792458.0;

__global__ void cuda_stream_kernel(
    const double* __restrict__ m, const double* __restrict__ x, const double* __restrict__ y, const double* __restrict__ z,
    const double* __restrict__ px, const double* __restrict__ py, const double* __restrict__ pz,
    double* __restrict__ out, double a, size_t n
) {
    size_t i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= n) return;
    double r = sqrt(x[i]*x[i] + y[i]*y[i] + z[i]*z[i]);
    if (r < D_L_P) r = D_L_P;
    double s = D_PLANCK_GRAV * (m[i] / r);
    double ag = (s >= 1.0) ? 0.0 : sqrt(1.0 - s);
    double p2 = px[i]*px[i] + py[i]*py[i] + pz[i]*pz[i];
    out[i] = ag * (D_MC / sqrt(p2 + D_MC_SQ)) * a;
}

extern "C" uint64_t mika_cuda_dual_stream_sync(
    const double* hm, const double* hx, const double* hy, const double* hz,
    const double* hpx, const double* hpy, const double* hpz,
    size_t n, double a, float* s0_ms, float* s1_ms, int* gpu_cnt
) {
    int cnt = 0;
    if (cudaGetDeviceCount(&cnt) != cudaSuccess || cnt == 0) { *gpu_cnt = 0; return 0; }
    *gpu_cnt = cnt;
    size_t h0 = n / 2, h1 = n - h0, b0 = h0 * sizeof(double), b1 = h1 * sizeof(double);
    int d0 = 0, d1 = (cnt > 1) ? 1 : 0;

    cudaSetDevice(d0);
    cudaStream_t st0; cudaStreamCreate(&st0);
    cudaEvent_t e0a, e0b; cudaEventCreate(&e0a); cudaEventCreate(&e0b);
    double *dm0, *dx0, *dy0, *dz0, *dpx0, *dpy0, *dpz0, *do0;
    cudaMalloc(&dm0, b0); cudaMalloc(&dx0, b0); cudaMalloc(&dy0, b0); cudaMalloc(&dz0, b0);
    cudaMalloc(&dpx0, b0); cudaMalloc(&dpy0, b0); cudaMalloc(&dpz0, b0); cudaMalloc(&do0, b0);

    cudaSetDevice(d1);
    cudaStream_t st1; cudaStreamCreate(&st1);
    cudaEvent_t e1a, e1b; cudaEventCreate(&e1a); cudaEventCreate(&e1b);
    double *dm1, *dx1, *dy1, *dz1, *dpx1, *dpy1, *dpz1, *do1;
    cudaMalloc(&dm1, b1); cudaMalloc(&dx1, b1); cudaMalloc(&dy1, b1); cudaMalloc(&dz1, b1);
    cudaMalloc(&dpx1, b1); cudaMalloc(&dpy1, b1); cudaMalloc(&dpz1, b1); cudaMalloc(&do1, b1);

    std::vector<double> r0(h0), r1(h1);
    int th = 256;

    cudaSetDevice(d0);
    cudaEventRecord(e0a, st0);
    cudaMemcpyAsync(dm0, hm, b0, cudaMemcpyHostToDevice, st0);
    cudaMemcpyAsync(dx0, hx, b0, cudaMemcpyHostToDevice, st0);
    cudaMemcpyAsync(dy0, hy, b0, cudaMemcpyHostToDevice, st0);
    cudaMemcpyAsync(dz0, hz, b0, cudaMemcpyHostToDevice, st0);
    cudaMemcpyAsync(dpx0, hpx, b0, cudaMemcpyHostToDevice, st0);
    cudaMemcpyAsync(dpy0, hpy, b0, cudaMemcpyHostToDevice, st0);
    cudaMemcpyAsync(dpz0, hpz, b0, cudaMemcpyHostToDevice, st0);
    cuda_stream_kernel<<<(h0+th-1)/th, th, 0, st0>>>(dm0, dx0, dy0, dz0, dpx0, dpy0, dpz0, do0, a, h0);
    cudaMemcpyAsync(r0.data(), do0, b0, cudaMemcpyDeviceToHost, st0);
    cudaEventRecord(e0b, st0);

    cudaSetDevice(d1);
    cudaEventRecord(e1a, st1);
    cudaMemcpyAsync(dm1, hm+h0, b1, cudaMemcpyHostToDevice, st1);
    cudaMemcpyAsync(dx1, hx+h0, b1, cudaMemcpyHostToDevice, st1);
    cudaMemcpyAsync(dy1, hy+h0, b1, cudaMemcpyHostToDevice, st1);
    cudaMemcpyAsync(dz1, hz+h0, b1, cudaMemcpyHostToDevice, st1);
    cudaMemcpyAsync(dpx1, hpx+h0, b1, cudaMemcpyHostToDevice, st1);
    cudaMemcpyAsync(dpy1, hpy+h0, b1, cudaMemcpyHostToDevice, st1);
    cudaMemcpyAsync(dpz1, hpz+h0, b1, cudaMemcpyHostToDevice, st1);
    cuda_stream_kernel<<<(h1+th-1)/th, th, 0, st1>>>(dm1, dx1, dy1, dz1, dpx1, dpy1, dpz1, do1, a, h1);
    cudaMemcpyAsync(r1.data(), do1, b1, cudaMemcpyDeviceToHost, st1);
    cudaEventRecord(e1b, st1);

    cudaSetDevice(d0); cudaStreamSynchronize(st0); cudaEventElapsedTime(s0_ms, e0a, e0b);
    cudaSetDevice(d1); cudaStreamSynchronize(st1); cudaEventElapsedTime(s1_ms, e1a, e1b);

    uint64_t hash = 14695981039346656037ULL;
    const uint8_t* p0 = reinterpret_cast<const uint8_t*>(r0.data());
    for (size_t i = 0; i < b0; ++i) { hash ^= p0[i]; hash *= 1099511628211ULL; }
    const uint8_t* p1 = reinterpret_cast<const uint8_t*>(r1.data());
    for (size_t i = 0; i < b1; ++i) { hash ^= p1[i]; hash *= 1099511628211ULL; }

    cudaSetDevice(d0); cudaFree(dm0); cudaFree(dx0); cudaFree(dy0); cudaFree(dz0); cudaFree(dpx0); cudaFree(dpy0); cudaFree(dpz0); cudaFree(do0); cudaEventDestroy(e0a); cudaEventDestroy(e0b); cudaStreamDestroy(st0);
    cudaSetDevice(d1); cudaFree(dm1); cudaFree(dx1); cudaFree(dy1); cudaFree(dz1); cudaFree(dpx1); cudaFree(dpy1); cudaFree(dpz1); cudaFree(do1); cudaEventDestroy(e1a); cudaEventDestroy(e1b); cudaStreamDestroy(st1);
    return hash;
}
