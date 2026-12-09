#ifndef SPACETIME_CONTROLLER_HPP
#define SPACETIME_CONTROLLER_HPP

#include <vector>
#include <chrono>
#include <thread>
#include <algorithm>
#include <iostream>
#include <iomanip>
#include <omp.h>
#include "spacetime_core.hpp"

namespace spacetime {

struct NodeInput {
    double m;
    double x, y, z;
    double px, py, pz;
    double teilchen_m;
};

struct TelemetryReport {
    size_t verarbeitete_knoten;
    double gesamt_zeit_ms;
    double effektiver_durchsatz_mps; // Millionen Knoten pro Sekunde
    size_t finale_chunk_groesse;
    uint64_t horizont_hash_2d;
};

class AdaptiveController {
private:
    PowerMode modus;
    size_t aktuelle_chunk_size;
    int genutzte_threads;
    double ziel_last_faktor; // z.B. 0.30 fuer ECO, 0.70 fuer BALANCED, 1.0 fuer TURBO

public:
    AdaptiveController(PowerMode mode = PowerMode::BALANCED) : modus(mode) {
        int max_hw_threads = omp_get_max_threads();
        
        if (modus == PowerMode::ECO) {
            genutzte_threads = std::max(1, max_hw_threads / 2);
            aktuelle_chunk_size = 50000;
            ziel_last_faktor = 0.30; // Max 30% Auslastung
        } else if (modus == PowerMode::BALANCED) {
            genutzte_threads = std::max(1, max_hw_threads - 2);
            aktuelle_chunk_size = 150000;
            ziel_last_faktor = 0.70; // Angenehme 70% Auslastung
        } else { // TURBO
            genutzte_threads = std::max(1, max_hw_threads - 1);
            aktuelle_chunk_size = 500000;
            ziel_last_faktor = 1.00; // Volle Geschwindigkeit
        }
        omp_set_num_threads(genutzte_threads);
    }

    TelemetryReport verarbeite_strom(const std::vector<NodeInput>& datenstrom, double skala_a = 1.0) {
        size_t gesamt = datenstrom.size();
        size_t index = 0;
        uint64_t final_hash = 14695981039346656037ULL;
        std::vector<uint64_t> thread_hashes(genutzte_threads, 14695981039346656037ULL);

        auto t_start_gesamt = std::chrono::high_resolution_clock::now();

        while (index < gesamt) {
            size_t n = std::min(aktuelle_chunk_size, gesamt - index);
            auto t_chunk_start = std::chrono::high_resolution_clock::now();

            // Parallele Verarbeitung des aktuellen Chunks direkt ueber spacetime_core.hpp
            #pragma omp parallel
            {
                int tid = omp_get_thread_num();
                uint64_t local_h = thread_hashes[tid];

                #pragma omp for schedule(static)
                for (size_t i = 0; i < n; ++i) {
                    const NodeInput& node = datenstrom[index + i];
                    double alpha = berechne_alpha_gesamt(
                        node.m, node.x, node.y, node.z,
                        node.px, node.py, node.pz, node.teilchen_m, skala_a
                    );

                    // Sofortiges Register-Hashing (2D-Horizont-Shredder)
                    const uint8_t* bytes = reinterpret_cast<const uint8_t*>(&alpha);
                    for (int b = 0; b < 8; ++b) {
                        local_h ^= bytes[b];
                        local_h *= 1099511628211ULL;
                    }
                }
                thread_hashes[tid] = local_h;
            }

            auto t_chunk_end = std::chrono::high_resolution_clock::now();
            double work_sek = std::chrono::duration<double>(t_chunk_end - t_chunk_start).count();

            // 1. ADAPTIVE BREMSE (Backpressure nach PowerMode)
            if (ziel_last_faktor < 1.0 && work_sek > 0.0) {
                double sleep_sek = work_sek * ((1.0 - ziel_last_faktor) / ziel_last_faktor);
                auto sleep_us = static_cast<long>(sleep_sek * 1e6);
                if (sleep_us > 10) {
                    std::this_thread::sleep_for(std::chrono::microseconds(sleep_us));
                }
            }

            // 2. ADAPTIVE PAKETGROESSE (Regelt Takt auf ~8ms ein)
            if (work_sek < 0.004 && aktuelle_chunk_size < 1000000) {
                aktuelle_chunk_size += 25000;
            } else if (work_sek > 0.012 && aktuelle_chunk_size > 25000) {
                aktuelle_chunk_size -= 25000;
            }

            index += n;
        }

        // Teil-Hashes zu einem 2D-Horizont-Siegel verschmelzen
        for (uint64_t h : thread_hashes) {
            final_hash ^= h;
            final_hash *= 1099511628211ULL;
        }

        auto t_end_gesamt = std::chrono::high_resolution_clock::now();
        double gesamt_ms = std::chrono::duration<double, std::milli>(t_end_gesamt - t_start_gesamt).count();
        double mps = (gesamt / (gesamt_ms / 1000.0)) / 1e6;

        return {gesamt, gesamt_ms, mps, aktuelle_chunk_size, final_hash};
    }
};

} // namespace spacetime

#endif // SPACETIME_CONTROLLER_HPP
