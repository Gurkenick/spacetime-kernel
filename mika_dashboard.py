import os
import json
import subprocess
import numpy as np
from spacetime_master_orchestrator import SpacetimeMasterKernel
from mika_adaptive_table import AdaptiveRoutingTableWorker

def service_status(name):
    try:
        res = subprocess.run(["systemctl", "is-active", name], capture_output=True, text=True)
        return "AKTIV (RUNNING)" if res.stdout.strip() == "active" else "INAKTIV"
    except Exception:
        return "UNBEKANNT"

def dashboard_anzeigen():
    kernel = SpacetimeMasterKernel(power_mode="BALANCED")
    adapt = AdaptiveRoutingTableWorker()
    kernel.modul_registrieren_und_anlernen(adapt)

    while True:
        os.system("clear")
        print("==========================================================================")
        print("   🚀 MIKA & SPACETIME-KERNEL | ZENTRALES SICHERHEITS- & SYSTEM-DASHBOARD")
        print("==========================================================================")
        print(f"  [DIENSTE]  Mika Comm-Server (Kern 2):   {service_status('mika-server.service')}")
        print(f"             Tor Zero-Trust-Enklave (K3): {service_status('tor@default.service')}")
        print(f"  [KERNEL]   Aktiver Modus: {kernel.system_kontext['power_mode']} | c = {kernel.system_kontext['C']} m/s")
        print("--------------------------------------------------------------------------")
        print("  [ADAPTIONS-TABELLE (LIVE HARDWARE-ROUTING)]")
        for kanal, cfg in adapt.tabelle.items():
            print(f"   * {kanal:<14} | alpha={cfg['alpha_sync']:<6} | Faktor={cfg['shred_faktor']:<4}x | {cfg['modus']}")
        print("==========================================================================")
        print("  [1] Test-Datenstrom ueber Adaptions-Tabelle senden (Auto-Shredder)")
        print("  [2] System-Modus umschalten (ECO / BALANCED / TURBO)")
        print("  [3] Opera Browser sicher ueber Mika-Proxy (Kern 2) starten")
        print("  [4] Live-Herzschlag (Logs) des Mika-Dienstes anzeigen")
        print("  [0] Dashboard beenden")
        print("--------------------------------------------------------------------------")

        wahl = input("  Auswahl eingeben: ").strip()

        if wahl == "1":
            kanal = input("  Ziel-Kanal (nvme_ssd / intel_wifi6 / bluetooth_le): ").strip() or "intel_wifi6"
            N = 200_000
            paket = {
                "ziel_kanal": kanal,
                "masse": np.full(N, 5.972e24, dtype=np.float64),
                "pos_xyz": np.full((N, 3), [6.371e6, 1.5e6, 2.2e6], dtype=np.float64),
                "impuls_xyz": np.full((N, 3), [465.0, -120.0, 80.0], dtype=np.float64)
            }
            print()
            adapt.ausfuehren(paket)
            input("\n  Druecke Enter zum Fortfahren...")

        elif wahl == "2":
            modus = input("  Neuer Modus (ECO / BALANCED / TURBO): ").strip().upper()
            if modus in ("ECO", "BALANCED", "TURBO"):
                kernel.system_modus_aendern(modus)
            input("\n  Druecke Enter zum Fortfahren...")

        elif wahl == "3":
            print("\n  Starte Opera mit GPU-Beschleunigung & Mika-Proxy (127.0.0.1:8080)...")
            subprocess.Popen(["opera", "--proxy-server=http://127.0.0.1:8080", "--ignore-gpu-blocklist"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            input("  Opera gestartet! Druecke Enter...")

        elif wahl == "4":
            print("\n  Letzte 10 Eintraege des Mika-Hintergrunddienstes:\n")
            subprocess.run(["journalctl", "-u", "mika-server", "-n", "10", "--no-pager"])
            input("\n  Druecke Enter zum Fortfahren...")

        elif wahl == "0":
            print("\n  Dashboard geschlossen. Hintergrunddienste laufen sicher weiter.")
            break

if __name__ == "__main__":
    dashboard_anzeigen()
