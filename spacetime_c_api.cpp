#include <vector>
#include <cstdint>
#include "spacetime_controller.hpp"

extern "C" {

// Einfache Einzel-Abfrage fuer Python
double py_berechne_alpha(
    double m, double x, double y, double z,
    double px, double py, double pz, double teilchen_m, double skala_a
) {
    return spacetime::berechne_alpha_gesamt(m, x, y, z, px, py, pz, teilchen_m, skala_a);
}

// Hochgeschwindigkeits-Batch-Verarbeitung mit wählbarem PowerMode (0=ECO, 1=BALANCED, 2=TURBO)
uint64_t py_verarbeite_schwarm_shredder(
    const double* m_arr, const double* x_arr, const double* y_arr, const double* z_arr,
    const double* px_arr, const double* py_arr, const double* pz_arr,
    size_t anzahl, double teilchen_m, double skala_a, int mode_id,
    double* out_zeit_ms, double* out_durchsatz_mps
) {
    spacetime::PowerMode mode = spacetime::PowerMode::BALANCED;
    if (mode_id == 0) mode = spacetime::PowerMode::ECO;
    else if (mode_id == 2) mode = spacetime::PowerMode::TURBO;

    std::vector<spacetime::NodeInput> batch(anzahl);
    for (size_t i = 0; i < anzahl; ++i) {
        batch[i] = {m_arr[i], x_arr[i], y_arr[i], z_arr[i], px_arr[i], py_arr[i], pz_arr[i], teilchen_m};
    }

    spacetime::AdaptiveController ctrl(mode);
    spacetime::TelemetryReport rep = ctrl.verarbeite_strom(batch, skala_a);

    *out_zeit_ms = rep.gesamt_zeit_ms;
    *out_durchsatz_mps = rep.effektiver_durchsatz_mps;
    return rep.horizont_hash_2d;
}

} // extern "C"
