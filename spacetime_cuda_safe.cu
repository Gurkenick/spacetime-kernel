#include <iostream>
#include <vector>
#include <cmath>
#include <chrono>
#include <iomanip>
#include <cstdint>
#include <cuda_runtime.h>

// Naturkonstanten (Double-Precision fuer maximale Genauigkeit)
__constant__ double D_L_P = 1.616255e-35;
__constant__ double D_PLANCK_GRAV = 2.0 * 1.616255e-35 / 2.176434e-8;
__constant__ double D_MC = 299792458.0;
__constant__ double D_MC_SQ = 299792458.0 * 299792458.0;

// GPU-Kernel: Laeuft parallel auf tausenden CUDA-Kernen deiner GTX 980 Ti
__global__ void spacetime_kernel_gpu(
    const double* __restrict__ masse,
    const double* __restrict__ x,
    const double* __restrict__ y,
    const double* __restrict__ z,
    const double* __restrict__ px,
    const double* __restrict__ py,
    const double* __restrict__ pz,
    double* __restrict__ alpha_out,
    double skala_a,
    size_t n
) {
    size_t idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= n) return;

    double xi = x[idx];
    double yi = y[idx];
    double zi = z[idx];
    double r = sqrt(xi * xi + yi * yi + zi * zi);
    if (r < D_L_P) r = D_L_P;

    double schwarzschild = D_PLANCK_GRAV * (masse[idx] / r);
    if (schwarzschild >= 1.0) {
        alpha_out[idx] = 0.0;
        return;
    }
    double alpha_grav = sqrt(1.0 - schwarzschild);

    double pxi = px[idx];
    double pyi = py[idx];
    double pzi = pz[idx];
    double p2 = pxi * pxi + pyi * pyi + pzi * pzi;
    double alpha_impuls = D_MC / sqrt(p2 + D_MC_SQ);

    alpha_out[idx] = alpha_grav * alpha_impuls * skala_a;
}

int main() {
    cudaDeviceProp prop;
    if (cudaGetDeviceProperties(&prop, 0) != cudaSuccess) {
        std::cerr << "Keine NVIDIA CUDA-GPU gefunden!\n";
        return 1;
    }

    // 1. VRAM-UEBERLASTUNGSSCHUTZ: Freien Grafikspeicher pruefen
    size_t free_vram = 0, total_vram = 0;
    cudaMemGetInfo(&free_vram, &total_vram);

    // Maximal 25% des freien VRAMs verwenden (8 doubles = 64 Bytes pro Knoten)
    size_t max_safe_nodes = (free_vram / 4) / (8 * sizeof(double));
    const size_t CHUNK_SIZE = 1000000; // 1 Million Knoten pro GPU-Paket
    size_t N = std::min((size_t)20000000, max_safe_nodes); // 20 Millionen Knoten testen

    std::cout << "==================================================================\n";
    std::cout << "SAFE NVIDIA CUDA KERNEL | GPU: " << prop.name << " (sm_" << prop.major << prop.minor << ")\n";
    std::cout << "==================================================================\n\n";
    std::cout << "[GPU-UEBERLASTUNGSSCHUTZ AKTIV]\n";
    std::cout << "  -> Freier Grafikspeicher (VRAM): " << (free_vram / (1024 * 1024)) << " MB\n";
    std::cout << "  -> Sichere Chunk-Groesse:        " << CHUNK_SIZE << " Knoten pro Durchlauf\n";
    std::cout << "  -> Gesamt-Testmenge:             " << N << " 3D-Raumzeit-Knoten\n\n";

    // Host-Speicher (CPU) fuer einen Chunk
    std::vector<double> h_masse(CHUNK_SIZE, 5.972e24);
    std::vector<double> h_x(CHUNK_SIZE, 6.371e6), h_y(CHUNK_SIZE, 1.5e6), h_z(CHUNK_SIZE, 2.2e6);
    std::vector<double> h_px(CHUNK_SIZE, 465.0), h_py(CHUNK_SIZE, -120.0), h_pz(CHUNK_SIZE, 80.0);
    std::vector<double> h_alpha(CHUNK_SIZE, 0.0);

    // Device-Speicher (GPU VRAM) reservieren
    size_t bytes = CHUNK_SIZE * sizeof(double);
    double *d_masse, *d_x, *d_y, *d_z, *d_px, *d_py, *d_pz, *d_alpha;
    cudaMalloc(&d_masse, bytes);
    cudaMalloc(&d_x, bytes); cudaMalloc(&d_y, bytes); cudaMalloc(&d_z, bytes);
    cudaMalloc(&d_px, bytes); cudaMalloc(&d_py, bytes); cudaMalloc(&d_pz, bytes);
    cudaMalloc(&d_alpha, bytes);

    // Daten einmalig auf die GPU kopieren
    cudaMemcpy(d_masse, h_masse.data(), bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_x, h_x.data(), bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_y, h_y.data(), bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_z, h_z.data(), bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_px, h_px.data(), bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_py, h_py.data(), bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(d_pz, h_pz.data(), bytes, cudaMemcpyHostToDevice);

    int threadsPerBlock = 256;
    int blocksPerGrid = (CHUNK_SIZE + threadsPerBlock - 1) / threadsPerBlock;

    // GPU Warmup
    spacetime_kernel_gpu<<<blocksPerGrid, threadsPerBlock>>>(d_masse, d_x, d_y, d_z, d_px, d_py, d_pz, d_alpha, 1.0, CHUNK_SIZE);
    cudaDeviceSynchronize();

    uint64_t horizont_hash = 14695981039346656037ULL;
    size_t verarbeitete_knoten = 0;

    auto start_total = std::chrono::high_resolution_clock::now();

    while (verarbeitete_knoten < N) {
        size_t aktuelle_menge = std::min(CHUNK_SIZE, N - verarbeitete_knoten);
        int grid = (aktuelle_menge + threadsPerBlock - 1) / threadsPerBlock;

        // GPU-Kernel starten
        spacetime_kernel_gpu<<<grid, threadsPerBlock>>>(d_masse, d_x, d_y, d_z, d_px, d_py, d_pz, d_alpha, 1.0, aktuelle_menge);
        cudaDeviceSynchronize();

        // Ergebnisse zurueckholen & sofort auf 2D-Horizont komprimieren
        cudaMemcpy(h_alpha.data(), d_alpha, aktuelle_menge * sizeof(double), cudaMemcpyDeviceToHost);
        const uint8_t* raw_bytes = reinterpret_cast<const uint8_t*>(h_alpha.data());
        size_t chunk_bytes = aktuelle_menge * sizeof(double);
        for (size_t b = 0; b < chunk_bytes; ++b) {
            horizont_hash ^= raw_bytes[b];
            horizont_hash *= 1099511628211ULL;
        }

        verarbeitete_knoten += aktuelle_menge;
    }

    auto end_total = std::chrono::high_resolution_clock::now();
    std::chrono::duration<double, std::milli> gesamt_ms = end_total - start_total;
    double durchsatz = verarbeitete_knoten / (gesamt_ms.count() / 1000.0);

    std::cout << "[GPU-ERGEBNISSE]\n";
    std::cout << std::fixed << std::setprecision(3);
    std::cout << "  -> Verarbeitete Knoten:    " << verarbeitete_knoten << "\n";
    std::cout << "  -> Gesamt-Rechenzeit:      " << gesamt_ms.count() << " Millisekunden\n";
    std::cout << std::setprecision(0);
    std::cout << "  -> GPU-Durchsatz:          " << durchsatz << " Knoten pro Sekunde!\n";
    std::cout << "  -> 2D-Horizont-Hash:       0x" << std::hex << horizont_hash << std::dec << "\n";

    // VRAM sauber freigeben
    cudaFree(d_masse); cudaFree(d_x); cudaFree(d_y); cudaFree(d_z);
    cudaFree(d_px); cudaFree(d_py); cudaFree(d_pz); cudaFree(d_alpha);

    return 0;
}
