import time
import numpy as np
from spacetime_master_orchestrator import (
    SpacetimeMasterKernel,
    OrtungsWorker,
    SecurityWorker,
    HolografischerShredderWorker
)
from mika_cuda_pool_test import CudaPersistentPoolWorker

class MikaAutonomousCore:
    """
    Zentrale Steuerungseinheit (Mika):
    Uebernimmt den Haupt-Kernel, trainiert alle untergeordneten Worker-Module
    und routet Datenstroeme vollautomatisch zwischen C++ CPU und NVIDIA CUDA VRAM-Pool.
    """
    def __init__(self, initial_mode="BALANCED", skala_a=1.0, vram_pool_size=10_000_000):
        print("==================================================================")
        print("MIKA AUTONOMOUS CORE | Initialisiere Gesamtsystem...")
        print("==================================================================\n")

        # 1. Haupt-Kernel starten
        self.kernel = SpacetimeMasterKernel(power_mode=initial_mode, skala_a=skala_a)

        # 2. Untergeordnete Module registrieren und vom Kernel anlernen lassen
        self.ortung = OrtungsWorker()
        self.security = SecurityWorker()
        self.cpu_shredder = HolografischerShredderWorker()
        self.gpu_pool = CudaPersistentPoolWorker(max_knoten=vram_pool_size)

        self.kernel.modul_registrieren_und_anlernen(self.ortung)
        self.kernel.modul_registrieren_und_anlernen(self.security)
        self.kernel.modul_registrieren_und_anlernen(self.cpu_shredder)
        self.kernel.modul_registrieren_und_anlernen(self.gpu_pool)

        self.gpu_schwellenwert = 3_000_000
        print("\n[MIKA] System bereit. Alle Module haben die Physik- und Systemregeln gelernt.\n")

    def verarbeite_mission(self, missions_name, anzahl_knoten, modus=None):
        if modus and modus != self.kernel.system_kontext["power_mode"]:
            self.kernel.system_modus_aendern(modus)

        print(f"--- MISSION: '{missions_name}' ({anzahl_knoten:,} 3D-Knoten | Modus: {self.kernel.system_kontext['power_mode']}) ---")
        
        paket = {
            "masse": np.full(anzahl_knoten, 5.972e24, dtype=np.float64),
            "pos_xyz": np.full((anzahl_knoten, 3), [6.371e6, 1.5e6, 2.2e6], dtype=np.float64),
            "impuls_xyz": np.full((anzahl_knoten, 3), [465.0, -120.0, 80.0], dtype=np.float64),
            "teilchen_masse": 1.0
        }

        # Schritt 1 & 2: Physikalische Ortungs- und Anti-Spoofing-Pruefung
        paket = self.ortung.ausfuehren(paket)
        paket = self.security.ausfuehren(paket)

        # Schritt 3: Mikas intelligente Hardware-Entscheidung (CPU-Bridge vs. GPU-VRAM-Pool)
        if anzahl_knoten < self.gpu_schwellenwert:
            print("  [MIKA-ROUTING] Waehle C++ Adaptive CPU-Bridge (Niedrigste Latenz)")
            paket = self.cpu_shredder.ausfuehren(paket)
            res = paket["horizont_ergebnis"]
            print(f"  -> Ergebnis: {res['zeit_ms']} ms | {res['durchsatz_mps']} Mio. Knoten/s | 2D-Hash: {res['horizont_hash_hex']}\n")
        else:
            print("  [MIKA-ROUTING] Waehle NVIDIA CUDA Dual-Stream VRAM-Pool (Massendaten-Offload)")
            paket = self.gpu_pool.ausfuehren(paket)
            rep = paket["pool_report"]
            print(f"  -> Ergebnis: {rep['ms']} ms | {rep['mps']} Mio. Knoten/s | Stream-Drift: {rep['drift']} ms\n")

    def herunterfahren(self):
        self.gpu_pool.schliessen()
        print("[MIKA] VRAM-Pool sauber freigegeben. Gesamtsystem sicher beendet.")

if __name__ == "__main__":
    mika = MikaAutonomousCore(initial_mode="BALANCED", skala_a=1.0, vram_pool_size=10_000_000)

    try:
        # Mission 1: Schneller Edge-Sensor-Check (1 Million Knoten -> C++ CPU-Bruecke)
        mika.verarbeite_mission("Drohnenschwarm Sektor Nord", anzahl_knoten=1_000_000, modus="BALANCED")

        # Mission 2: Grosser Satelliten-Datenstrom (8 Millionen Knoten -> GTX 980 Ti CUDA-Pool)
        mika.verarbeite_mission("Satelliten-Telemetrie Orbit", anzahl_knoten=8_000_000, modus="TURBO")

        # Mission 3: Stromsparender Dauerbetrieb (500.000 Knoten -> ECO-Modus)
        mika.verarbeite_mission("Nachtwache Akku-Betrieb", anzahl_knoten=500_000, modus="ECO")
    finally:
        mika.herunterfahren()
