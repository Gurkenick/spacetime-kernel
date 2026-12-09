#include <iostream>
#include <iomanip>
#include "spacetime_core.hpp"

int main() {
    double alpha_erde = spacetime::berechne_alpha_gesamt(
        5.9722e24, 6371000.0, 0.0, 0.0, 465.1, 0.0, 0.0, 1.0, 1.0
    );
    double alpha_horizont = spacetime::berechne_alpha_gesamt(
        1.99e31, 29532.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0
    );

    std::cout << "=== STUFE 1 VERIFIZIERUNG (spacetime_core.hpp) ===\n";
    std::cout << std::fixed << std::setprecision(15);
    std::cout << "  -> Alpha Erdoberflaeche:   " << alpha_erde << "\n";
    std::cout << "  -> Alpha Ereignishorizont: " << alpha_horizont << " (Horizont-Grenze aktiv)\n";
    return 0;
}
