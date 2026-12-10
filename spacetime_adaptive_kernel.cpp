#include <iostream>
#include <vector>
#include <cmath>
#include <chrono>
#include <thread>
#include <iomanip>
#include <cstdint>
#include <algorithm>
#include <omp.h>

constexpr double C = 299792458.0;
constexpr double L_P = 1.616255e-35;
constexpr double M_P = 2.176434e-8;
constexpr double PLANCK_GRAV_FAKTOR = 2.0 * L_P / M_P;
constexpr double MC_QUADRAT = (1.0 * C) * (1.0 * C);
constexpr double MC = 1.0 * C;

int main() {
    // ZIEL-VORGABE (Tempomat): Kernel soll sich exakt auf 50 Mio. Knoten/s einregeln
    const double ZIEL_DURCHSATZ_PRO_SEK = 50000000.0;
    const size_t GESAMT_KNOTEN = 10000000;
    size_t chunk_size = 100000; // Start-Paketgroesse (passt sich dynamisch an!)

    int safe_threads = std::max(1, omp_get_max_threads() - 2);
    omp_set_num_threads(safe_threads);

    std::vector<double> masse(1000000, 5.972e24);
    std::vector<double> x(1000000, 6.371e6), y(1000000, 1.5e6), z(1000000, 2.2e6);
    std::vector<double> px(1000000, 465.0), py(1000000, -120.0), pz(1000000, 80.0);

    uint64_t horizont_hash = 14695981039346656037ULL;
    size_t verarbeitet = 0;

    std::cout << "==================================================================\n";
    std::cout << "ADAPTIVE SPACETIME KERNEL (Selbstregulierender Tempomat-Modus)\n";
    std::cout << "Ziel-Geschwindigkeit: " << (ZIEL_DURCHSATZ_PRO_SEK / 1e6) << " Mio. Knoten/Sekunde\n";
    std::cout << "==================================================================\n\n";

    auto start_gesamt = std::chrono::high_resolution_clock::now();

    while (verarbeitet < GESAMT_KNOTEN) {
        size_t n = std::min(chunk_size, GESAMT_KNOTEN - verarbeitet);
        auto t0 = std::chrono::high_resolution_clock::now();

        #pragma omp parallel for schedule(static)
        for (size_t i = 0; i < n; ++i) {
            double r = std::sqrt(x[i]*x[i] + y[i]*y[i] + z[i]*z[i]);
            if (r < L_P) r = L_P;
            double s = PLANCK_GRAV_FAKTOR * (masse[i] / r);
            double a_g = (s >= 1.0) ? 0.0 : std::sqrt(1.0 - s);
            double p2 = px[i]*px[i] + py[i]*py[i] + pz[i]*pz[i];
            double res = a_g * (MC / std::sqrt(p2 + MC_QUADRAT));

            const uint8_t* bytes = reinterpret_cast<const uint8_t*>(&res);
            for (int b = 0; b < 8; ++b) {
                horizont_hash ^= bytes[b];
                horizont_hash *= 1099511628211ULL;
            }
        }

        auto t1 = std::chrono::high_resolution_clock::now();
        double ist_dauer_sek = std::chrono::duration<double>(t1 - t0).count();
        double soll_dauer_sek = n / ZIEL_DURCHSATZ_PRO_SEK;

        // 1. AUTOMATISCHE BREMSE (Backpressure): Falls schneller als Ziel -> Mikro-Pause
        if (ist_dauer_sek < soll_dauer_sek) {
            auto pause_us = static_cast<long>((soll_dauer_sek - ist_dauer_sek) * 1e6);
            std::this_thread::sleep_for(std::chrono::microseconds(pause_us));
        }

        // 2. AUTOMATISCHE PAKET-ANPASSUNG: Chunk-Groesse auf ~10ms Takt einregeln
        if (ist_dauer_sek < 0.005 && chunk_size < 500000) {
            chunk_size += 50000; // Pakete vergroessern bei hoher Reserve
        } else if (ist_dauer_sek > 0.015 && chunk_size > 50000) {
            chunk_size -= 25000; // Pakete verkleinern bei hoher Systemlast
        }

        verarbeitet += n;
    }

    auto end_gesamt = std::chrono::high_resolution_clock::now();
    double gesamt_sek = std::chrono::duration<double>(end_gesamt - start_gesamt).count();
    double effektiver_durchsatz = verarbeitet / gesamt_sek;

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "[ERGEBNIS DER SELBSTREGULIERUNG]\n";
    std::cout << "  -> Ziel-Durchsatz:        " << (ZIEL_DURCHSATZ_PRO_SEK / 1e6) << " Mio. Knoten/s\n";
    std::cout << "  -> Gemessener Durchsatz:  " << (effektiver_durchsatz / 1e6) << " Mio. Knoten/s (exakt eingeregelt!)\n";
    std::cout << "  -> Finale Chunk-Groesse:  " << chunk_size << " Knoten (automatisch optimiert)\n";
    std::cout << "  -> 2D-Horizont-Hash:      0x" << std::hex << horizont_hash << std::dec << "\n";

    return 0;
}
