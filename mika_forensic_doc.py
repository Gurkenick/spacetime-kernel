import os
import sys
import json
import time
import hashlib
import secrets

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "01_KERNEL")))
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from spacetime_master_orchestrator import SpacetimeMasterKernel
from mika_identity_immune import IdentityImmuneSystem

class ForensicDocVault:
    """
    Der 'Forensic-Doc' im Trupp: Isoliert ausgefallene oder kompromittierte Boten,
    konserviert einen schreibgeschuetzten Obduktions-Hash im Langzeitgedaechtnis
    und nullt alle aktiven Datenreste im RAM (Zeroization).
    """
    def __init__(self, vault_datei=None):
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "03_GEDAECHTNIS"))
        os.makedirs(base_dir, exist_ok=True)
        self.vault_datei = vault_datei or os.path.join(base_dir, "forensic_vault.json")
        self.akten = self._lade_akten()

    def _lade_akten(self):
        if os.path.exists(self.vault_datei):
            try:
                with open(self.vault_datei, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _speichere_akten(self):
        with open(self.vault_datei, "w", encoding="utf-8") as f:
            json.dump(self.akten, f, indent=2)

    def obduktion_und_versiegelung(self, immun_system: IdentityImmuneSystem, boten_ausweis: dict, roher_puffer: bytearray, ursache: str):
        """
        1. Entzieht dem Boten sofort die Identitaet beim Immunsystem.
        2. Erstellt einen unumkehrbaren Obduktions-Hash des letzten Zustands.
        3. Nullt den aktiven Arbeitsspeicher vollstaendig (Ansteckungsschutz).
        """
        boten_id = boten_ausweis.get("boten_id", "UNBEKANNT")
        boten_name = boten_ausweis.get("name", "Unbekannter-Bote")

        # Schritt 1: Identitaet sofort sperren (Quarantaene)
        immun_system.identitaet_entziehen(boten_id, ursache)

        # Schritt 2: Forensischen Beweis-Hash des letzten Speicherzustands sichern
        zustand_hash = hashlib.sha256(roher_puffer).hexdigest()
        fall_id = f"CASE-{secrets.token_hex(3).upper()}"

        # Gegenmassnahme fuer den restlichen Trupp ableiten
        if "Physik-Verletzung" in ursache or "Spoofing" in ursache:
            schutzmassnahme = "Sensor-Toleranz verschaerfen & Quell-Knoten blockieren"
        elif "TTL" in ursache or "Timeout" in ursache:
            schutzmassnahme = "TTL-Zeitfenster in Adaptions-Tabelle pruefen"
        else:
            schutzmassnahme = "Standard-Isolation & Identitaets-Rotation"

        obduktions_akte = {
            "fall_id": fall_id,
            "zeitstempel": time.strftime("%Y-%m-%d %H:%M:%S"),
            "boten_id": boten_id,
            "boten_name": boten_name,
            "todesursache": ursache,
            "forensik_hash_2d": zustand_hash,
            "trupp_schutzmassnahme": schutzmassnahme
        }

        # Schritt 3: Aktiven Arbeitsspeicher des Boten komplett nullen (Zeroization)
        for i in range(len(roher_puffer)):
            roher_puffer[i] = 0

        self.akten.append(obduktions_akte)
        self._speichere_akten()

        print(f"  [FORENSIC-DOC | {fall_id}] Bote '{boten_name}' ({boten_id}) versiegelt.")
        print(f"    -> Ursache:         {ursache}")
        print(f"    -> Obduktions-Hash: 0x{zustand_hash[:24]}...")
        print(f"    -> Speicher-Status: Aktiver RAM genullt (0x00) | Schutz: {schutzmassnahme}\n")
        return obduktions_akte

if __name__ == "__main__":
    print("==================================================================")
    print("MIKA FORENSIC-DOC & QUARANTAENE-TRESOR (Obduktion & Zeroization)")
    print("==================================================================\n")

    kernel = SpacetimeMasterKernel(power_mode="BALANCED")
    immun = IdentityImmuneSystem(kernel)
    doc = ForensicDocVault()

    # Zwei Boten werden entsendet
    bote_1 = immun.identitaet_ausstellen("Aufklaerer-Bote-01")
    bote_2 = immun.identitaet_ausstellen("Relais-Bote-02")

    # Simulierter Speicherinhalt beider Boten vor dem Ausfall
    puffer_1 = bytearray(b"SENSORDATEN_KORRUPT_GESCHWINDIGKEIT_450000000_MS")
    puffer_2 = bytearray(b"TOR_HANDSHAKE_TIMEOUT_NACH_250_MS")

    print("\n--- VORFALL 1: Kompromittierung durch Spoofing-Signal ---")
    doc.obduktion_und_versiegelung(immun, bote_1, puffer_1, "Physik-Verletzung: GPS-Spoofing (v > c)")

    print("--- VORFALL 2: Zeitueberschreitung am Horizont ---")
    doc.obduktion_und_versiegelung(immun, bote_2, puffer_2, "TTL-Verfall: Lebensdauer ueberschritten")

    print(f"[TRESOR-STATUS] Gespeicherte Obduktions-Akten in MIKA_OS: {len(doc.akten)}")
    print(f"[RAM-CHECK]     Puffer-1 nach Zeroization: {set(puffer_1)} (Komplett genullt!)")
