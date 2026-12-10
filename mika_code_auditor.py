import os
import sys
import ast
import json
import time
import secrets

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "01_KERNEL")))
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

from spacetime_master_orchestrator import SpacetimeMasterKernel
from mika_identity_immune import IdentityImmuneSystem

class SourceCodeAuditor:
    """
    Analysiert jede Quellcode-Datei in MIKA_OS mithilfe von Abstract Syntax Trees (AST)
    und Sicherheits-Heuristiken, bewertet den Code und erstellt Optimierungs-Konzepte.
    """
    def __init__(self, kernel: SpacetimeMasterKernel, immun: IdentityImmuneSystem):
        self.kernel = kernel
        self.immun = immun
        self.base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        self.report_path = os.path.join(self.base_dir, "03_GEDAECHTNIS", "code_optimization_plan.json")

    def _pruefe_python_datei(self, pfad: str, dateiname: str) -> dict:
        with open(pfad, "r", encoding="utf-8", errors="ignore") as f:
            quellcode = f.read()

        zeilen = len(quellcode.splitlines())
        bewertung = 100
        befunde = []
        konzepte = []

        # 1. AST-Analyse (Struktur, Funktionen, Fehlerbehandlung)
        try:
            tree = ast.parse(quellcode)
            funktionen = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
            nackte_excepts = [
                node for node in ast.walk(tree)
                if isinstance(node, ast.ExceptHandler) and node.type is None
            ]
            if nackte_excepts:
                bewertung -= 10 * len(nackte_excepts)
                befunde.append(f"{len(nackte_excepts)}x unspezifisches 'except:' ohne Fehlertyp gefunden.")
                konzepte.append("Fehlerbehandlung schaerfen: Spezifische Exceptions (z.B. OSError, ValueError) abfangen und an Forensic-Doc melden.")
        except SyntaxError as e:
            return {"datei": dateiname, "score": 0, "befunde": [f"Syntaxfehler: {e}"], "konzepte": ["Syntax reparieren"]}

        # 2. Sicherheits- & Architektur-Checks
        if "do_GET" in quellcode and "/mode/" in quellcode and "POST" not in quellcode:
            bewertung -= 15
            befunde.append("Zustandsaenderung (Modus-Wechsel) ueber unsicheren HTTP-GET-Link moeglich (CSRF-Risiko).")
            konzepte.append("CSRF-Schutz: Modus-Wechsel und Sonder-Konferenzen auf HTTP-POST mit geheimem Sitzungs-Token umstellen.")

        if "json.dump" in quellcode and "threading" in quellcode and "Lock" not in quellcode:
            bewertung -= 15
            befunde.append("Paralleler Schreibzugriff auf JSON-Gedaechtnis ohne Thread-Lock (Race-Condition-Risiko).")
            konzepte.append("Thread-Sicherheit: Datei-Schreibzugriffe mit 'threading.Lock()' absichern, damit Konferenz-Thread und Web-Cockpit nie gleichzeitig schreiben.")

        if "time.sleep" in quellcode and "04_INTERFACE" in pfad:
            bewertung -= 5
            befunde.append("Blockierendes 'time.sleep' im Interface-Thread erkannt.")
            konzepte.append("Event-Loop: 'threading.Event().wait(60)' nutzen, damit der Hintergrund-Thread beim Beenden sofort sauber stoppt.")

        if not befunde:
            befunde.append("Keine kritischen Maengel festgestellt.")
            konzepte.append("Code entspricht dem Zero-Trust- und Performance-Standard.")

        return {
            "datei": dateiname,
            "zeilen": zeilen,
            "funktionen": len(funktionen),
            "score": max(0, bewertung),
            "befunde": befunde,
            "konzepte": konzepte
        }

    def gesamt_audit_starten(self):
        ausweis = self.immun.identitaet_ausstellen("Code-Auditor-Prime")
        auditor_id = ausweis["boten_id"]

        print("==========================================================================")
        print(f"MIKA QUELLCODE-AUDIT & OPTIMIERUNGS-KONZEPTE | Prüfer: {auditor_id}")
        print("==========================================================================\n")

        gesamt_report = []
        ordner_liste = ["01_KERNEL", "02_MODULE", "04_INTERFACE"]

        for ordner in ordner_liste:
            voll_pfad = os.path.join(self.base_dir, ordner)
            if not os.path.exists(voll_pfad):
                continue
            for datei in sorted(os.listdir(voll_pfad)):
                if datei.endswith(".py"):
                    ergebnis = self._pruefe_python_datei(os.path.join(voll_pfad, datei), f"{ordner}/{datei}")
                    gesamt_report.append(ergebnis)

                    status_tag = "EXZELLENT" if ergebnis["score"] >= 95 else ("OPTIMIERBAR" if ergebnis["score"] >= 80 else "KRITISCH")
                    print(f"[{status_tag:<11} | {ergebnis['score']:>3}/100] {ergebnis['datei']} ({ergebnis['zeilen']} Zeilen)")
                    for b in ergebnis["befunde"]:
                        print(f"   - Befund:  {b}")
                    for k in ergebnis["konzepte"]:
                        print(f"   -> Konzept: {k}")
                    print()

        with open(self.report_path, "w", encoding="utf-8") as f:
            json.dump({
                "zeitstempel": time.strftime("%Y-%m-%d %H:%M:%S"),
                "auditor_id": auditor_id,
                "analysierte_dateien": len(gesamt_report),
                "ergebnisse": gesamt_report
            }, f, indent=2)

        self.immun.identitaet_entziehen(auditor_id, "Quellcode-Audit abgeschlossen")
        print("==========================================================================")
        print(f"Audit-Bericht gespeichert in: {self.report_path}")
        print("==========================================================================")

if __name__ == "__main__":
    kernel = SpacetimeMasterKernel(power_mode="BALANCED")
    immun = IdentityImmuneSystem(kernel)
    auditor = SourceCodeAuditor(kernel, immun)
    auditor.gesamt_audit_starten()
