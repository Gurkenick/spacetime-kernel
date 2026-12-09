#ifndef SPACETIME_CORE_HPP
#define SPACETIME_CORE_HPP

#include <cmath>
#include <cstdint>

namespace spacetime {

// Fundamentale Naturkonstanten (SI-Einheiten)
constexpr double C = 299792458.0;               // Lichtgeschwindigkeit (m/s)
constexpr double L_P = 1.616255e-35;            // Planck-Laenge (m)
constexpr double M_P = 2.176434e-8;             // Planck-Masse (kg)
constexpr double PLANCK_GRAV_FAKTOR = 2.0 * L_P / M_P;

// Betriebsmodi fuer Stufe 2 (Selbstregulierung)
enum class PowerMode {
    ECO,        // Max. 30% Last (Akku / Edge-Hardware)
    BALANCED,   // Dynamische Anpassung an Datenstrom
    TURBO       // Maximale Hardware-Bandbreite
};

// Zentrale Berechnung von alpha_gesamt (Inline fuer 0 ns Overhead)
inline double berechne_alpha_gesamt(
    double masse_kg,
    double x, double y, double z,
    double px, double py, double pz,
    double teilchen_masse_kg,
    double skala_a = 1.0
) {
    // 1. 3D-Abstand r (begrenzt durch Planck-Laenge l_P)
    double r = std::sqrt(x * x + y * y + z * z);
    if (r < L_P) r = L_P;

    // 2. Gravitativer Anteil (Planck-skaliert)
    double schwarzschild = PLANCK_GRAV_FAKTOR * (masse_kg / r);
    if (schwarzschild >= 1.0) {
        return 0.0; // Ereignishorizont erreicht (alpha -> 0)
    }
    double alpha_grav = std::sqrt(1.0 - schwarzschild);

    // 3. Kinematischer Anteil (3D-Impuls)
    double alpha_impuls = 1.0;
    if (teilchen_masse_kg > 0.0) {
        double mc = teilchen_masse_kg * C;
        double p2 = px * px + py * py + pz * pz;
        alpha_impuls = mc / std::sqrt(p2 + (mc * mc));
    }

    // 4. Gesamtkopplung inklusive kosmischer Expansion (a / a_0)
    return alpha_grav * alpha_impuls * skala_a;
}

} // namespace spacetime

#endif // SPACETIME_CORE_HPP
