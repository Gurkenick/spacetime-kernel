import time
import hashlib

try:
    import torch
    USE_TORCH = True
except ImportError:
    import numpy as np
    USE_TORCH = False

C = 299792458.0
L_P = 1.616255e-35
M_P = 2.176434e-8
PLANCK_GRAV_FAKTOR = 2.0 * L_P / M_P

class SpacetimeGPUKernel:
    def __init__(self):
        if USE_TORCH:
            if torch.cuda.is_available():
                self.device = torch.device("cuda")
                self.backend_name = f"PyTorch GPU ({torch.cuda.get_device_name(0)})"
            elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
                self.device = torch.device("mps")
                self.backend_name = "PyTorch Apple Silicon GPU (MPS)"
            else:
                self.device = torch.device("cpu")
                self.backend_name = "PyTorch Vektor-CPU"
        else:
            self.device = "cpu"
            self.backend_name = "NumPy SIMD Vektor-CPU"

    def berechne_batch_alpha(self, masse_tensor, pos_xyz_tensor, impuls_xyz_tensor, teilchen_masse, skala_a=1.0):
        if USE_TORCH:
            r = torch.linalg.norm(pos_xyz_tensor, dim=1)
            r = torch.clamp(r, min=L_P)
            schwarzschild_term = torch.clamp(PLANCK_GRAV_FAKTOR * (masse_tensor / r), max=1.0)
            alpha_grav = torch.sqrt(1.0 - schwarzschild_term)
            p_quadrat = torch.sum(impuls_xyz_tensor ** 2, dim=1)
            mc = teilchen_masse * C
            alpha_impuls = mc / torch.sqrt(p_quadrat + (mc ** 2))
            return alpha_grav * alpha_impuls * skala_a
        else:
            r = np.linalg.norm(pos_xyz_tensor, axis=1)
            r = np.maximum(r, L_P)
            schwarzschild_term = np.minimum(PLANCK_GRAV_FAKTOR * (masse_tensor / r), 1.0)
            alpha_grav = np.sqrt(1.0 - schwarzschild_term)
            p_quadrat = np.sum(impuls_xyz_tensor ** 2, axis=1)
            mc = teilchen_masse * C
            alpha_impuls = mc / np.sqrt(p_quadrat + (mc ** 2))
            return alpha_grav * alpha_impuls * skala_a

    def holografische_2d_kompression(self, alpha_vektor, dt_c):
        eigenzeiten = alpha_vektor * dt_c
        if USE_TORCH:
            raw_bytes = eigenzeiten.detach().cpu().numpy().tobytes()
        else:
            raw_bytes = eigenzeiten.tobytes()
        horizont_hash = hashlib.sha256(raw_bytes).hexdigest()
        return horizont_hash, len(raw_bytes)

def main():
    kernel = SpacetimeGPUKernel()
    anzahl_objekte = 1_000_000

    print("==================================================================")
    print(f"SPACETIME HIGH-PERFORMANCE KERNEL | Backend: {kernel.backend_name}")
    print("==================================================================\n")
    print(f"Initialisiere {anzahl_objekte:,} 3D-Raumzeit-Knoten im Speicher...")

    if USE_TORCH:
        massen = torch.full((anzahl_objekte,), 5.972e24, dtype=torch.float64, device=kernel.device)
        positionen = torch.empty((anzahl_objekte, 3), dtype=torch.float64, device=kernel.device).uniform_(6.37e6, 2.65e7)
        impulse = torch.empty((anzahl_objekte, 3), dtype=torch.float64, device=kernel.device).uniform_(-5000.0, 5000.0)
        _ = kernel.berechne_batch_alpha(massen, positionen, impulse, teilchen_masse=1.0)
        if kernel.device.type == "cuda":
            torch.cuda.synchronize()
    else:
        massen = np.full((anzahl_objekte,), 5.972e24, dtype=np.float64)
        positionen = np.random.uniform(6.37e6, 2.65e7, size=(anzahl_objekte, 3))
        impulse = np.random.uniform(-5000.0, 5000.0, size=(anzahl_objekte, 3))

    start = time.perf_counter()
    alpha_ergebnisse = kernel.berechne_batch_alpha(massen, positionen, impulse, teilchen_masse=1.0, skala_a=1.0)
    if USE_TORCH and kernel.device.type == "cuda":
        torch.cuda.synchronize()
    rechenzeit_ms = (time.perf_counter() - start) * 1000.0

    start_komp = time.perf_counter()
    horizont_hash, byte_groesse_3d = kernel.holografische_2d_kompression(alpha_ergebnisse, dt_c=100.0)
    komp_zeit_ms = (time.perf_counter() - start_komp) * 1000.0

    durchsatz = anzahl_objekte / (rechenzeit_ms / 1000.0)

    print(f"\n[ERGEBNISSE FUER {anzahl_objekte:,} 3D-KNOTEN]")
    print(f"  -> Kernel-Rechenzeit:         {rechenzeit_ms:.3f} Millisekunden")
    print(f"  -> Durchsatz:                 {durchsatz:,.0f} Knoten pro Sekunde!")
    print(f"  -> 3D-Zustandsgroesse (RAM):  {byte_groesse_3d / (1024*1024):.2f} MB")
    print(f"  -> 2D-Horizont-Hash (alpha->0): {horizont_hash} (32 Bytes!)")
    print(f"  -> Kompressions-Dauer:        {komp_zeit_ms:.3f} Millisekunden")

if __name__ == "__main__":
    main()
