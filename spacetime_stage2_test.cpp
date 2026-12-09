#include <iostream>
#include <iomanip>
#include <vector>
#include "spacetime_controller.hpp"

int main() {
    const size_t N = 5000000; // 5 Millionen 3D-Knoten als Teststrom
    std::vector<spacetime::NodeInput> test_daten(N, {5.972e24, 6.371e6, 1.5e6, 2.2e6, 465.0, -120.0, 80.0, 1.0});

    std::cout << "==================================================================\n";
    std::cout << "STUFE 2 TEST: SELBSTREGULIERENDER CONTROLLER (5.000.000 KNOTEN)\n";
    std::cout << "==================================================================\n\n";

    // Test 1: ECO-Modus
    spacetime::AdaptiveController eco_ctrl(spacetime::PowerMode::ECO);
    auto rep_eco = eco_ctrl.verarbeite_strom(test_daten);

    // Test 2: BALANCED-Modus
    spacetime::AdaptiveController bal_ctrl(spacetime::PowerMode::BALANCED);
    auto rep_bal = bal_ctrl.verarbeite_strom(test_daten);

    // Test 3: TURBO-Modus
    spacetime::AdaptiveController turbo_ctrl(spacetime::PowerMode::TURBO);
    auto rep_turbo = turbo_ctrl.verarbeite_strom(test_daten);

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "[1. ECO-MODUS (Max. 30% Last / Akku-Schutz)]\n";
    std::cout << "  -> Zeit: " << rep_eco.gesamt_zeit_ms << " ms | Durchsatz: " << rep_eco.effektiver_durchsatz_mps
              << " Mio./s | Finale Chunk-Size: " << rep_eco.finale_chunk_groesse << "\n\n";

    std::cout << "[2. BALANCED-MODUS (70% Last / System-fluessig)]\n";
    std::cout << "  -> Zeit: " << rep_bal.gesamt_zeit_ms << " ms | Durchsatz: " << rep_bal.effektiver_durchsatz_mps
              << " Mio./s | Finale Chunk-Size: " << rep_bal.finale_chunk_groesse << "\n\n";

    std::cout << "[3. TURBO-MODUS (Maximale Bandbreite)]\n";
    std::cout << "  -> Zeit: " << rep_turbo.gesamt_zeit_ms << " ms | Durchsatz: " << rep_turbo.effektiver_durchsatz_mps
              << " Mio./s | Finale Chunk-Size: " << rep_turbo.finale_chunk_groesse << "\n";

    return 0;
}
