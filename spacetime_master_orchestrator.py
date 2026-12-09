import hashlib
import time
import numpy as np
from abc import ABC, abstractmethod
from spacetime_bridge import verarbeite_schwarm_in_cpp

# ==========================================================
# 1. BASISSCHNITTSTELLE FUER UNTERGEORDNETE MODULE
# ==========================================================
class SpacetimeSubModule(ABC):
    """
    Jedes Modul ist dem Haupt-Kernel untergeordnet und muss beim Start
    die Systemregeln und Konstanten vom Kernel uebernehmen.
    """
    def __init__(self, modul_name):
        self.modul_name = modul_name
        self.system_regeln = None
        self.ist_initialisiert = False

    def system_regeln_lernen(self, kernel_kontext):
        """Der Kernel uebergibt dem Modul seine Regeln, Konstanten und Grenzen."""
        self.system_regeln = kernel_kontext
        self.ist_initialisiert = True
        print(f"  [KERNEL -> MODUL] '{self.modul_name}' hat Systemregeln gelernt "
              f"(Modus: {kernel_kontext['power_mode']}, c={kernel_kontext['C']} m/s).")

    @abstractmethod
    def ausfuehren(self, daten_paket):
        pass

# ==========================================================
# 2. UNTERGEORDNETE WORKER-MODULE
# ==========================================================
class OrtungsWorker(SpacetimeSubModule):
    def __init__(self):
        super().__init__("3D-Ortungs- & Sensor-Modul")

    def ausfuehren(self, daten_paket):
        if not self.ist_initialisiert:
            raise RuntimeError("Modul wurde nicht vom Kernel trainiert!")
        # Prueft, ob Koordinaten im gueltigen 3D-Raum liegen (abstand >= Planck-Laenge l_P)
        pos = daten_paket["pos_xyz"]
        r = np.linalg.norm(pos, axis=1)
        gueltig = np.all(r >= self.system_regeln["L_P"])
        daten_paket["ortung_ok"] = bool(gueltig)
        return daten_paket

class SecurityWorker(SpacetimeSubModule):
    def __init__(self):
        super().__init__("Relativistisches Anti-Spoofing-Modul")

    def ausfuehren(self, daten_paket):
        if not self.ist_initialisiert:
            raise RuntimeError("Modul wurde nicht vom Kernel trainiert!")
        # Prueft mit der vom Kernel vorgegebenen Lichtgeschwindigkeit c, ob Impulse physikalisch moeglich sind
        impulse = daten_paket["impuls_xyz"]
        geschwindigkeiten = np.linalg.norm(impulse, axis=1) / daten_paket["teilchen_masse"]
        ueberlicht = np.any(geschwindigkeiten >= self.system_regeln["C"])
        daten_paket["security_ok"] = not bool(ueberlicht)
        if not daten_paket["security_ok"]:
            raise ValueError("SECURITY ALARM: Ueberlicht-Impuls erkannt! Paket blockiert.")
        return daten_paket

class HolografischerShredderWorker(SpacetimeSubModule):
    def __init__(self):
        super().__init__("C++ Hochgeschwindigkeits-Shredder (alpha -> 0)")

    def ausfuehren(self, daten_paket):
        if not self.ist_initialisiert:
            raise RuntimeError("Modul wurde nicht vom Kernel trainiert!")
        # Nutzt den kompilierten C++ Kern mit dem vom Kernel vorgegebenen PowerMode
        pos = daten_paket["pos_xyz"]
        imp = daten_paket["impuls_xyz"]
        ergebnis = verarbeite_schwarm_in_cpp(
            daten_paket["masse"],
            np.ascontiguousarray(pos[:, 0]),
            np.ascontiguousarray(pos[:, 1]),
            np.ascontiguousarray(pos[:, 2]),
            np.ascontiguousarray(imp[:, 0]),
            np.ascontiguousarray(imp[:, 1]),
            np.ascontiguousarray(imp[:, 2]),
            teilchen_m=daten_paket["teilchen_masse"],
            skala_a=self.system_regeln["skala_a"],
            mode=self.system_regeln["power_mode"]
        )
        daten_paket["horizont_ergebnis"] = ergebnis
        return daten_paket

# ==========================================================
# 3. DER ZENTRALE HAUPT-KERNEL (ORCHESTRATOR)
# ==========================================================
class SpacetimeMasterKernel:
    def __init__(self, power_mode="BALANCED", skala_a=1.0):
        # Zentrale Wahrheit des Systems (nur der Kernel definiert diese Regeln)
        self.system_kontext = {
            "C": 299792458.0,
            "L_P": 1.616255e-35,
            "M_P": 2.176434e-8,
            "skala_a": skala_a,
            "power_mode": power_mode
        }
        self.untergeordnete_module = []

    def modul_registrieren_und_anlernen(self, modul: SpacetimeSubModule):
        """Bindet ein Modul an und uebergibt ihm die Systemarchitektur."""
        modul.system_regeln_lernen(self.system_kontext)
        self.untergeordnete_module.append(modul)

    def system_modus_aendern(self, neuer_modus):
        """Aendert den Modus zentral und informiert sofort alle untergeordneten Module."""
        print(f"\n[KERNEL] Aendere System-Modus auf '{neuer_modus}' und aktualisiere alle Module...")
        self.system_kontext["power_mode"] = neuer_modus
        for modul in self.untergeordnete_module:
            modul.system_regeln_lernen(self.system_kontext)

    def pipeline_ausfuehren(self, anzahl_knoten):
        print(f"\n[KERNEL] Starte kontrollierte Pipeline fuer {anzahl_knoten:,} 3D-Knoten...")
        daten_paket = {
            "masse": np.full(anzahl_knoten, 5.972e24, dtype=np.float64),
            "pos_xyz": np.full((anzahl_knoten, 3), [6.371e6, 1.5e6, 2.2e6], dtype=np.float64),
            "impuls_xyz": np.full((anzahl_knoten, 3), [465.0, -120.0, 80.0], dtype=np.float64),
            "teilchen_masse": 1.0
        }

        for modul in self.untergeordnete_module:
            daten_paket = modul.ausfuehren(daten_paket)

        res = daten_paket["horizont_ergebnis"]
        print(f"[KERNEL] Pipeline erfolgreich abgeschlossen!")
        print(f"  -> Ortung OK: {daten_paket['ortung_ok']} | Security OK: {daten_paket['security_ok']}")
        print(f"  -> C++ Speed: {res['durchsatz_mps']} Mio. Knoten/s ({res['zeit_ms']} ms)")
        print(f"  -> 2D-Horizont-Siegel: {res['horizont_hash_hex']}")

# ==========================================================
# SYSTEMSTART
# ==========================================================
if __name__ == "__main__":
    print("==================================================================")
    print("SPACETIME MASTER-KERNEL (Zentrale Steuerung & Modul-Anlernung)")
    print("==================================================================\n")

    # 1. Haupt-Kernel starten
    kernel = SpacetimeMasterKernel(power_mode="BALANCED", skala_a=1.0)

    # 2. Untergeordnete Module registrieren (Kernel bringt ihnen das System bei)
    kernel.modul_registrieren_und_anlernen(OrtungsWorker())
    kernel.modul_registrieren_und_anlernen(SecurityWorker())
    kernel.modul_registrieren_und_anlernen(HolografischerShredderWorker())

    # 3. Gesamtsystem ausfuehren
    kernel.pipeline_ausfuehren(anzahl_knoten=2_000_000)

    # 4. Kernel schaltet alle Module zentral in den ECO-Modus um
    kernel.system_modus_aendern("ECO")
    kernel.pipeline_ausfuehren(anzahl_knoten=2_000_000)
