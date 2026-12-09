#include <iostream>
#include <vector>
#include <cmath>
#include <chrono>
#include <iomanip>
#include <cstdint>
#include <fstream>
#include <string>
#include <algorithm>
#include <omp.h>

constexpr double C = 299792458.0;
constexpr double L_P = 1.616255e-35;
constexpr double M_P = 2.176434e-8;
constexpr double PLANCK_GRAV_FAKTOR = 2.0 * L_P / M_P;
constexpr double MC_QUADRAT = (1.0 * C) * (1.0 * C);
constexpr double MC = 1.0 * C;

// Liest den aktuell verfuegbaren Arbeitsspeicher (RAM) unter Linux aus
size_t get_available_ram_bytes() {
    std::ifstream meminfo("/proc/meminfo");
    std::string key;
    size_t value_kb = 0;
    std::string unit;
    while (meminfo >> key >> value_kb >> unit) {
        if (key == "MemAvailable:") {
            return value_kb * 1024;
        }
    }
    return 1024ULL * 1024ULL * 1024ULL; // Fallback: 1 GB
}

int main() {
    std::cout << "==================================================================\n";
    std::cout << "SAFE C++ SPACETIME KERNEL (Mit Hardware- & RAM-Ueberlastungsschutz)\n";
    std::cout << "==================================================================\n\n";

    // 1. CPU-SCHUTZ: Mindestens 2 Kerne fuer Ubuntu / Desktop frei lassen
    int max_threads = omp_get_max_threads();
    int safe_threads = std::max(1, max_threads - 2);
    omp_set_num_threads(safe_threads);

    // 2. RAM-SCHUTZ: Maximal 25% des freien RAMs nutzen
    size_t free_ram = get_available_ram_bytes();
    size_t max_safe_bytes = free_ram / 4;
    // Ein Knoten benoetigt 8 doubles (64 Bytes)
    size_t max_safe_nodes = max_safe_bytes / (8 * sizeof(double));

    size_t gewuenschte_knoten = 5000000; // 5 Millionen Knoten testen
    size_t N = std::min(gewuenschte_knoten, max_safe_nodes);

    // 3. CHUNK-SIZE: Verarbeitung in sicheren 250.000er Paketen (Streaming-Shredder)
    const size_t CHUNK_SIZE = 250000;

    std::cout << "[UEBERLASTUNGSSCHUTZ AKTIV]\n";
    std::cout << "  -> Freier System-RAM:      " << (free_ram / (1024 * 1024)) << " MB\n";
    std::cout << "  -> Genutzte CPU-Kerne:     " << safe_threads << " von " << max_threads << " (2 Kerne fuer System reserviert)\n";
    std::cout << "  -> Sichere Paketgroesse:   " << CHUNK_SIZE << " Knoten pro Chunk (Streaming-Modus)\n";
    std::cout << "  -> Gesamt-Testmenge:       " << N << " 3D-Raumzeit-Knoten\n\n";

    // Speicher nur einmal fuer EINEN kleinen Chunk reservieren (spart 95% RAM!)
    std::vector<double> masse(CHUNK_SIZE, 5.972e24);
    std::vector<double> x(CHUNK_SIZE, 6.371e6), y(CHUNK_SIZE, 1.5e6), z(CHUNK_SIZE, 2.2e6);
    std::vector<double> px(CHUNK_SIZE, 465.0), py(CHUNK_SIZE, -120.0), pz(CHUNK_SIZE, 80.0);
    std::vector<double> alpha_out(CHUNK_SIZE, 0.0);

    uint64_t horizont_hash = 14695981039346656037ULL;
    size_t verarbeitete_knoten = 0;

    auto start_total = std::chrono::high_resolution_clock::now();

    while (verarbeitete_knoten < N) {
        size_t aktuelle_menge = std::min(CHUNK_SIZE, N - verarbeitete_knoten);

        // Parallele Berechnung des aktuellen Chunks
        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < aktuelle_menge; ++i) {
            double r = std::sqrt(x[i]*x[i] + y[i]*y[i] + z[i]*z[i]);
            if (r < L_P) r = L_P;

            double schwarzschild = PLANCK_GRAV_FAKTOR * (masse[i] / r);
            if (schwarzschild >= 1.0) {
                alpha_out[i] = 0.0;
                continue;
            }
            double alpha_grav = std::sqrt(1.0 - schwarzschild);

            double p2 = px[i]*px[i] + py[i]*py[i] + pz[i]*pz[i];
            double alpha_impuls = MC / std::sqrt(p2 + MC_QUADRAT);

            alpha_out[i] = alpha_grav * alpha_impuls;
        }

        // Sofortiges "Schreddern" auf den 2D-Horizont-Hash (gibt Speicher sofort frei)
        const uint8_t* raw_bytes = reinterpret_cast<const uint8_t*>(alpha_out.data());
        size_t chunk_bytes = aktuelle_menge * sizeof(double);
        for (size_t b = 0; b < chunk_bytes; ++b) {
            horizont_hash ^= raw_bytes[b];
            horizont_hash *= 1099511628211ULL;
        }

        verarbeitete_knoten += aktuelle_menge;

        // 4. WATCHDOG: Notbremse falls Laufzeit > 5 Sekunden
        auto now = std::chrono::high_resolution_clock::now();
        std::chrono::duration<double> elapsed = now - start_total;
        if (elapsed.count() > 5.0) {
            std::cout << "[WATCHDOG] Zeitlimit (5.0s) erreicht - kontrollierter Stopp!\n";
            break;
        }
    }

    auto end_total = std::chrono::high_resolution_clock::now();
    std::chrono::duration<double, std::milli> gesamt_ms = end_total - start_total;
    double durchsatz = verarbeitete_knoten / (gesamt_ms.count() / 1000.0);

    std::cout << "[ERGEBNISSE]\n";
    std::cout << std::fixed << std::setprecision(3);
    std::cout << "  -> Verarbeitete Knoten:    " << verarbeitete_knoten << "\n";
    std::cout << "  -> Gesamt-Rechenzeit:      " << gesamt_ms.count() << " Millisekunden\n";
    std::cout << std::setprecision(0);
    std::cout << "  -> Durchsatz:              " << durchsatz << " Knoten pro Sekunde!\n";
    std::cout << "  -> Maximaler RAM-Bedarf:   nur " << ((CHUNK_SIZE * 8 * sizeof(double)) / (1024 * 1024)) << " MB (konstant!)\n";
    std::cout << "  -> 2D-Horizont-Hash:       0x" << std::hex << horizont_hash << std::dec << "\n";

    return 0;
}
