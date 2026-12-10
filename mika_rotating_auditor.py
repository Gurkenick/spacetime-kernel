import os
import sys
import json
import time
import secrets

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "01_KERNEL")))
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from spacetime_master_orchestrator import SpacetimeMasterKernel
from mika_identity_immune import IdentityImmuneSystem
from mika_adaptive_table import AdaptiveRoutingTableWorker

class RotatingSystemAuditor:
    """
    Waehlt in festen Intervallen einen neuen, kurzlebigen Auditor-Agenten,
    der Arbeitsablaeufe, Sicherheit und Performance des Gesamtsystems prueft
    und konkrete Verbesserungen beschliesst.
    """
    def __init__(self, kernel: SpacetimeMasterKernel, immun: IdentityImmuneSystem, adapt: AdaptiveRoutingTableWorker):
        self.kernel = kernel
        self.immun = immun
        self.adapt = adapt
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "03_GEDAECHTNIS"))
        self.vault_path = os.path.join(base_dir, "forensic_vault.json")
        self.protokoll_path = os.path.join(base_dir, "audit_protocols.json")
        self.kandidaten_pool = ["Auditor-Vega", "Auditor-Sirius", "Auditor-Altair", "Auditor-Rigel", "Auditor-Lyra"]

    def _lade_json(self, pfad):
        if os.path.exists(pfad):
            try:
                with open(pfad, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def _speichere_protokoll(self, eintrag):
        liste = self._lade_json(self.protokoll_path)
        liste.append(eintrag)
        with open(self.protokoll_path, "w", encoding="utf-8") as f:
            json.dump(liste, f, indent=2)

    def system_konferenz_abhalten(self):
        # 1. Zufallswahl eines neuen Auditors + Vergabe einer Einweg-Identitaet
        gewaehlter_name = secrets.choice(self.kandidaten_pool)
        ausweis = self.immun.identitaet_ausstellen(gewaehlter_name)
        auditor_id = ausweis["boten_id"]

        print(f"\n==================================================================")
        print(f"SYSTEM-KONFERENZ EROEFFNET | Vorsitz: {gewaehlter_name} ({auditor_id})")
        print(f"==================================================================")

        # 2. Pruefung von Sicherheit (Forensic-Doc Akten) & Performance (Adaptions-Tabelle)
        akten = self._lade_json(self.vault_path)
        spoofing_faelle = sum(1 for a in akten if "Spoofing" in a.get("todesursache", ""))
        ttl_faelle = sum(1 for a in akten if "TTL" in a.get("todesursache", ""))

        empfehlungen = []
        aktueller_modus = self.kernel.system_kontext["power_mode"]

        # Sicherheits-Check
        if spoofing_faelle > 0:
            empfehlungen.append(f"Sicherheit: {spoofing_faelle} Spoofing-Vorfaelle im Tresor -> Strikte Lichtgeschwindigkeits-Pruefung (v <= c) bestaetigt.")
        else:
            empfehlungen.append("Sicherheit: Keine kritischen Angriffe im Tresor -> Standard-Ueberwachung aktiv.")

        # Ablauf- & Takt-Check
        if ttl_faelle > 0:
            empfehlungen.append(f"Ablauf: {ttl_faelle} TTL-Timeouts erkannt -> Empfehle Puffer-Erweiterung auf langsamen Funkkanaelen.")
        
        # Performance-Optimierung: Falls zu viele Kanaele stark gedrosselt sind, auf BALANCED wechseln
        gedrosselte_kanaele = [k for k, v in self.adapt.tabelle.items() if v.get("shred_faktor", 1) > 10]
        if len(gedrosselte_kanaele) >= 2 and aktueller_modus == "ECO":
            self.kernel.system_modus_aendern("BALANCED")
            empfehlungen.append("Performance: Mehrere langsame Kanaele erkannt -> Modus automatisch von ECO auf BALANCED erhoeht.")
        else:
            empfehlungen.append(f"Performance: System-Takt ({aktueller_modus}) laeuft stabil und synchron.")

        # 3. Protokoll unterzeichnen & im Langzeitgedaechtnis speichern
        protokoll = {
            "konferenz_id": f"CONF-{secrets.token_hex(3).upper()}",
            "zeitstempel": time.strftime("%Y-%m-%d %H:%M:%S"),
            "auditor": f"{gewaehlter_name} ({auditor_id})",
            "gepruefte_akten": len(akten),
            "beschluesse": empfehlungen
        }
        self._speichere_protokoll(protokoll)

        for e in empfehlungen:
            print(f"  -> [BESCHLUSS] {e}")

        # 4. Amtszeit beenden & Identitaet wieder entziehen (Rotation)
        self.immun.identitaet_entziehen(auditor_id, "Konferenz beendet (Regulaere Amtszeit-Rotation)")
        print(f"==================================================================\n")
        return protokoll

if __name__ == "__main__":
    kernel = SpacetimeMasterKernel(power_mode="ECO")
    immun = IdentityImmuneSystem(kernel)
    adapt = AdaptiveRoutingTableWorker()
    kernel.modul_registrieren_und_anlernen(adapt)

    konferenz_manager = RotatingSystemAuditor(kernel, immun, adapt)

    # Simuliert 2 aufeinanderfolgende Konferenzen mit jeweils neu gewaehltem Vorsitz
    konferenz_manager.system_konferenz_abhalten()
    time.sleep(1)
    konferenz_manager.system_konferenz_abhalten()
