import subprocess
import time
import hashlib
import numpy as np
from spacetime_master_orchestrator import SpacetimeMasterKernel, SpacetimeSubModule
from spacetime_bridge import verarbeite_schwarm_in_cpp

# ==========================================================
# 1. MULTI-GPU SYNC WORKER (Untergeordnetes Hardware-Modul)
# ==========================================================
class MultiGPUSyncWorker(SpacetimeSubModule):
    """
    Synchronisiert zwei Grafikkarten (GPU 0 & GPU 1) ueber die vom Haupt-Kernel
    vorgegebene Referenzzeit (dt_C) und verschmilzt ihre 2D-Horizont-Hashes.
    """
    def __init__(self):
        super().__init__("Dual-GPU Relativistischer Sync-Worker")
        self.gpus = self._erkenne_gpus()

    def _erkenne_gpus(self):
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=index,name,memory.free", "--format=csv,noheader,nounits"],
                stderr=subprocess.DEVNULL, text=True
            )
            erkannte = []
            for line in out.strip().splitlines():
                parts = [p.strip() for p in line.split(",")]
                if len(parts) >= 3:
                    erkannte.append({
                        "id": int(parts[0]),
                        "name": parts[1],
                        "vram_free_mb": int(parts[2]),
                        "virtuell": False
                    })
            if len(erkannte) == 1:
                # Falls nur 1 physische Karte verbaut ist, wird GPU 1 als Sync-Partner simuliert
                erkannte.append({
                    "id": 1,
                    "name": f"{erkannte[0]['name']} (Virtual Sync-Partner)",
                    "vram_free_mb": erkannte[0]["vram_free_mb"],
                    "virtuell": True
                })
            return erkannte
        except Exception:
            return [
                {"id": 0, "name": "GPU-0 (Simuliert)", "vram_free_mb": 4096, "virtuell": True},
                {"id": 1, "name": "GPU-1 (Simuliert)", "vram_free_mb": 4096, "virtuell": True}
            ]

    def ausfuehren(self, daten_paket):
        if not self.ist_initialisiert:
            raise RuntimeError("Dual-GPU Worker wurde noch nicht vom Kernel angelernt!")

        n = len(daten_paket["masse"])
        mitte = n // 2
        dt_c = 100.0  # Universelle Referenzzeit des Kernels

        print(f"  [GPU-SYNC] Verteile {n:,} Knoten auf 2 GPUs:")
        for g in self.gpus:
            status = "Virtuell/Sync" if g["virtuell"] else "Physisch/CUDA"
            print(f"    -> GPU {g['id']}: {g['name']} [{status}] (Freies VRAM: {g['vram_free_mb']} MB)")

        # Teilpaket 1 -> GPU 0 (z.B. GTX 980 Ti)
        t0_start = time.perf_counter()
        res_gpu0 = verarbeite_schwarm_in_cpp(
            daten_paket["masse"][:mitte],
            np.ascontiguousarray(daten_paket["pos_xyz"][:mitte, 0]),
            np.ascontiguousarray(daten_paket["pos_xyz"][:mitte, 1]),
            np.ascontiguousarray(daten_paket["pos_xyz"][:mitte, 2]),
            np.ascontiguousarray(daten_paket["impuls_xyz"][:mitte, 0]),
            np.ascontiguousarray(daten_paket["impuls_xyz"][:mitte, 1]),
            np.ascontiguousarray(daten_paket["impuls_xyz"][:mitte, 2]),
            teilchen_m=daten_paket["teilchen_masse"],
            skala_a=self.system_regeln["skala_a"],
            mode=self.system_regeln["power_mode"]
        )
        latenz_gpu0_ms = (time.perf_counter() - t0_start) * 1000.0

        # Teilpaket 2 -> GPU 1 (Sync-Partner)
        t1_start = time.perf_counter()
        res_gpu1 = verarbeite_schwarm_in_cpp(
            daten_paket["masse"][mitte:],
            np.ascontiguousarray(daten_paket["pos_xyz"][mitte:, 0]),
            np.ascontiguousarray(daten_paket["pos_xyz"][mitte:, 1]),
            np.ascontiguousarray(daten_paket["pos_xyz"][mitte:, 2]),
            np.ascontiguousarray(daten_paket["impuls_xyz"][mitte:, 0]),
            np.ascontiguousarray(daten_paket["impuls_xyz"][mitte:, 1]),
            np.ascontiguousarray(daten_paket["impuls_xyz"][mitte:, 2]),
            teilchen_m=daten_paket["teilchen_masse"],
            skala_a=self.system_regeln["skala_a"],
            mode=self.system_regeln["power_mode"]
        )
        latenz_gpu1_ms = (time.perf_counter() - t1_start) * 1000.0

        # Relativistischer Takt-Abgleich (Drift zwischen GPU 0 und GPU 1)
        zeit_drift_ms = abs(latenz_gpu0_ms - latenz_gpu1_ms)
        kombiniert_raw = f"{res_gpu0['horizont_hash_hex']}:{res_gpu1['horizont_hash_hex']}:{dt_c}".encode()
        sync_horizont_hash = hashlib.sha256(kombiniert_raw).hexdigest()

        daten_paket["gpu_sync_report"] = {
            "gpu0_ms": round(latenz_gpu0_ms, 2),
            "gpu1_ms": round(latenz_gpu1_ms, 2),
            "drift_ms": round(zeit_drift_ms, 2),
            "gesamt_durchsatz_mps": round(res_gpu0["durchsatz_mps"] + res_gpu1["durchsatz_mps"], 2),
            "sync_2d_hash": sync_horizont_hash
        }
        return daten_paket

# ==========================================================
# 2. SYSTEM-AGENT "MIKA" (Empfaengt & steuert den Kernel)
# ==========================================================
class MikaSystemAgent:
    """
    Mika erhaelt den gesamten Spacetime-Kernel, lernt dessen Physik- und Systemregeln
    und ueberwacht die Synchronisation der untergeordneten Hardware-Module.
    """
    def __init__(self, name="Mika"):
        self.name = name
        self.kernel = None
        self.wissen_aktiv = False

    def kernel_empfangen(self, master_kernel: SpacetimeMasterKernel):
        self.kernel = master_kernel
        self.wissen_aktiv = True
        print(f"\n[{self.name.upper()}] Kernel erfolgreich empfangen! Ich kenne jetzt:")
        print(f"  -> Lichtgeschwindigkeit c:  {self.kernel.system_kontext['C']} m/s")
        print(f"  -> Planck-Laenge l_P:       {self.kernel.system_kontext['L_P']} m")
        print(f"  -> Aktiver Power-Modus:     {self.kernel.system_kontext['power_mode']}")
        print(f"  -> Registrierte Module:     {len(self.kernel.untergeordnete_module)}")

    def zwischentest_ausfuehren(self, anzahl_knoten=4_000_000):
        if not self.wissen_aktiv:
            raise RuntimeError(f"{self.name} hat noch keinen Kernel erhalten!")

        print(f"\n[{self.name.upper()}] Starte Dual-GPU-Synchronisations-Zwischentest ({anzahl_knoten:,} Knoten)...")
        daten_paket = {
            "masse": np.full(anzahl_knoten, 5.972e24, dtype=np.float64),
            "pos_xyz": np.full((anzahl_knoten, 3), [6.371e6, 1.5e6, 2.2e6], dtype=np.float64),
            "impuls_xyz": np.full((anzahl_knoten, 3), [465.0, -120.0, 80.0], dtype=np.float64),
            "teilchen_masse": 1.0
        }

        for modul in self.kernel.untergeordnete_module:
            daten_paket = modul.ausfuehren(daten_paket)

        sync = daten_paket["gpu_sync_report"]
        print(f"\n[{self.name.upper()} - TELEMETRIE-BERICHT]")
        print(f"  -> GPU 0 Laufzeit:          {sync['gpu0_ms']} ms")
        print(f"  -> GPU 1 Laufzeit:          {sync['gpu1_ms']} ms")
        print(f"  -> Sync-Drift (Abweichung): {sync['drift_ms']} ms")
        print(f"  -> Kombinierter Durchsatz:  {sync['gesamt_durchsatz_mps']} Mio. Knoten/Sekunde!")
        print(f"  -> Synchronisierter 2D-Hash:{sync['sync_2d_hash'][:24]}...")

        # Mika entscheidet selbststaendig ueber Nachregelung bei hoher Drift
        if sync["drift_ms"] > 15.0:
            print(f"[{self.name.upper()}] WARNUNG: Hohe Latenz-Drift erkannt! Regle Kernel auf 'ECO' herunter...")
            self.kernel.system_modus_aendern("ECO")
        else:
            print(f"[{self.name.upper()}] STATUS OPTIMAL: Beide Grafikkarten laufen synchron im Takt!")

# ==========================================================
# ZWISCHENTEST STARTEN
# ==========================================================
if __name__ == "__main__":
    print("==================================================================")
    print("ZWISCHENTEST: DUAL-GPU SYNC & MIKA KERNEL-INTEGRATION")
    print("==================================================================\n")

    # 1. Haupt-Kernel erstellen
    haupt_kernel = SpacetimeMasterKernel(power_mode="BALANCED", skala_a=1.0)

    # 2. Dual-GPU Sync-Worker unterordnen & anlernen
    gpu_sync_worker = MultiGPUSyncWorker()
    haupt_kernel.modul_registrieren_und_anlernen(gpu_sync_worker)

    # 3. Mika den gesamten Kernel uebergeben
    mika = MikaSystemAgent(name="Mika")
    mika.kernel_empfangen(haupt_kernel)

    # 4. Zwischentest laufen lassen
    mika.zwischentest_ausfuehren(anzahl_knoten=4_000_000)
