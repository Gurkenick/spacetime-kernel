#include <benchmark/benchmark.h>
#include <vector>
#include <cmath>
#include <cstdint>
#include <algorithm>
#include <omp.h>

// Naturkonstanten
constexpr double C = 299792458.0;
constexpr double L_P = 1.616255e-35;
constexpr double M_P = 2.176434e-8;
constexpr double PLANCK_GRAV_FAKTOR = 2.0 * L_P / M_P;
constexpr double MC_QUADRAT = (1.0 * C) * (1.0 * C);
constexpr double MC = 1.0 * C;

// 1. Standard-Benchmark: Einzelner 3D-Raumzeit-Knoten (Latenz in Nanosekunden)
static void BM_SingleNode_Latency(benchmark::State& state) {
    double m = 5.972e24;
    double x = 6.371e6, y = 1.5e6, z = 2.2e6;
    double px = 465.0, py = -120.0, pz = 80.0;
    double skala_a = 1.0;

    for (auto _ : state) {
        double r = std::sqrt(x*x + y*y + z*z);
        if (r < L_P) r = L_P;
        double schwarzschild = PLANCK_GRAV_FAKTOR * (m / r);
        double alpha_grav = (schwarzschild >= 1.0) ? 0.0 : std::sqrt(1.0 - schwarzschild);
        double p2 = px*px + py*py + pz*pz;
        double alpha_impuls = MC / std::sqrt(p2 + MC_QUADRAT);
        double res = alpha_grav * alpha_impuls * skala_a;
        
        // Verhindert, dass der Compiler die Berechnung wegoptimiert
        benchmark::DoNotOptimize(res);
    }
    state.SetItemsProcessed(state.iterations());
}
BENCHMARK(BM_SingleNode_Latency);

// 2. Standard-Benchmark: Multi-Core Schwarm + 2D-Horizont-Kompression
static void BM_Spacetime_Swarm_And_Shredder(benchmark::State& state) {
    // Ueberlastungsschutz: 2 Kerne fuer das System reservieren
    int safe_threads = std::max(1, omp_get_max_threads() - 2);
    omp_set_num_threads(safe_threads);

    const size_t N = state.range(0);
    std::vector<double> masse(N, 5.972e24);
    std::vector<double> x(N, 6.371e6), y(N, 1.5e6), z(N, 2.2e6);
    std::vector<double> px(N, 465.0), py(N, -120.0), pz(N, 80.0);
    std::vector<double> alpha_out(N, 0.0);

    for (auto _ : state) {
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < N; ++i) {
            double r = std::sqrt(x[i]*x[i] + y[i]*y[i] + z[i]*z[i]);
            if (r < L_P) r = L_P;
            double schwarzschild = PLANCK_GRAV_FAKTOR * (masse[i] / r);
            double alpha_grav = (schwarzschild >= 1.0) ? 0.0 : std::sqrt(1.0 - schwarzschild);
            double p2 = px[i]*px[i] + py[i]*py[i] + pz[i]*pz[i];
            double alpha_impuls = MC / std::sqrt(p2 + MC_QUADRAT);
            alpha_out[i] = alpha_grav * alpha_impuls;
        }

        // 2D-Horizont-Hash (Shredder)
        uint64_t horizont_hash = 14695981039346656037ULL;
        const uint8_t* raw_bytes = reinterpret_cast<const uint8_t*>(alpha_out.data());
        size_t total_bytes = N * sizeof(double);
        for (size_t b = 0; b < total_bytes; ++b) {
            horizont_hash ^= raw_bytes[b];
            horizont_hash *= 1099511628211ULL;
        }
        benchmark::DoNotOptimize(horizont_hash);
    }

    // Offizielle Google-Benchmark Metriken setzen (Knoten/s und GB/s)
    state.SetItemsProcessed(state.iterations() * N);
    state.SetBytesProcessed(state.iterations() * N * 7 * sizeof(double));
}
// Testet automatisch mit 10.000, 100.000 und 1.000.000 Knoten
BENCHMARK(BM_Spacetime_Swarm_And_Shredder)->Arg(10000)->Arg(100000)->Arg(1000000)->UseRealTime();

BENCHMARK_MAIN();
