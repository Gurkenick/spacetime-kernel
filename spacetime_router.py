import subprocess
import os
import numpy as np
from spacetime_bridge import verarbeite_schwarm_in_cpp

class SpacetimeHybridRouter:
    """
    Stufe 4: Intelligentes Hardware-Routing zwischen selbstregulierender CPU (C++)
    und nativer NVIDIA CUDA GPU (GTX 980 Ti).
    """
    def __init__(self, gpu_schwellenwert=2_500_000):
        self.gpu_schwellenwert = gpu_schwellenwert
        self.cuda_binary_verfuegbar = os.path.exists("./spacetime_cuda_safe")

    def verarbeite_automatisch(self, anzahl_knoten, modus="BALANCED"):
        print(f"[AUTO-ROUTER] Eingehender Datenstrom: {anzahl_knoten:,} 3D-Knoten (Modus: {modus})")

        # Entscheidung 1: Kleine/Mittlere Pakete -> Sofortiger C++ CPU-Controller (keine PCIe-Kopierzeit)
        if anzahl_knoten < self.gpu_schwellenwert or not self.cuda_binary_verfuegbar:
            print("  -> Entscheidung: Route auf C++ Adaptive CPU-Controller (Niedrigste Latenz)")
            m = np.full(anzahl_knoten, 5.972e24, dtype=np.float64)
            x = np.full(anzahl_knoten, 6.371e6, dtype=np.float64)
            y = np.full(anzahl_knoten, 1.5e6, dtype=np.float64)
            z = np.full(anzahl_knoten, 2.2e6, dtype=np.float64)
            px = np.full(anzahl_knoten, 465.0, dtype=np.float64)
            py = np.full(anzahl_knoten, -120.0, dtype=np.float64)
            pz = np.full(anzahl_knoten, 80.0, dtype=np.float64)

            res = verarbeite_schwarm_in_cpp(m, x, y, z, px, py, pz, mode=modus)
            print(f"  -> Ergebnis: {res['zeit_ms']} ms | {res['durchsatz_mps']} Mio. Knoten/s | Hash: {res['horizont_hash_hex']}\n")
            return res

        # Entscheidung 2: Massendaten (>= 2.5 Mio. Knoten) -> Offload auf NVIDIA CUDA GPU
        else:
            print("  -> Entscheidung: Route auf NVIDIA CUDA GPU-Kernel (Entlastung der Host-CPU)")
            proc = subprocess.run(["./spacetime_cuda_safe"], capture_output=True, text=True)
            for line in proc.stdout.splitlines():
                if "Gesamt-Rechenzeit:" in line or "GPU-Durchsatz:" in line or "2D-Horizont-Hash:" in line:
                    print(f"  {line.strip()}")
            print()

if __name__ == "__main__":
    print("==================================================================")
    print("STUFE 4 TEST: HYBRID AUTO-ROUTER (CPU <-> NVIDIA CUDA GPU)")
    print("==================================================================\n")

    router = SpacetimeHybridRouter(gpu_schwellenwert=2_500_000)

    # Test A: Kleiner Edge-Datenstrom (500.000 Knoten) -> waehlt automatisch C++ CPU
    router.verarbeite_automatisch(500_000, modus="BALANCED")

    # Test B: Grosser Massendatenstrom (20.000.000 Knoten) -> waehlt automatisch GTX 980 Ti GPU
    router.verarbeite_automatisch(20_000_000, modus="TURBO")
