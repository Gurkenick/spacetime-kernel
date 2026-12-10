import os, sys, hmac, hashlib, secrets, time

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "01_KERNEL")))
from spacetime_master_orchestrator import SpacetimeMasterKernel

class IdentityImmuneSystem:
    def __init__(self, kernel: SpacetimeMasterKernel):
        self.kernel = kernel
        self._kernel_root_secret = secrets.token_bytes(32)
        self.aktive_identitaeten = {}
        self.quarantaene_liste = set()

    def identitaet_ausstellen(self, boten_name: str) -> dict:
        boten_id = f"ID-{secrets.token_hex(4).upper()}"
        signatur = hmac.new(self._kernel_root_secret, f"{boten_id}:{boten_name}".encode(), hashlib.sha256).hexdigest()
        ausweis = {"boten_id": boten_id, "name": boten_name, "signatur": signatur, "ausgestellt_am": time.time()}
        self.aktive_identitaeten[boten_id] = ausweis
        print(f"  [IMMUNSYSTEM] Identitaet ausgestellt -> {boten_name} ({boten_id})")
        return ausweis

    def identitaet_entziehen(self, boten_id: str, grund: str):
        if boten_id in self.aktive_identitaeten:
            name = self.aktive_identitaeten.pop(boten_id)["name"]
            self.quarantaene_liste.add(boten_id)
            print(f"  [QUARANTAENE-ALARM] Identitaet von '{name}' ({boten_id}) entzogen! Grund: {grund}")

    def nachricht_pruefen(self, ausweis: dict, payload_daten: dict) -> bool:
        boten_id = ausweis.get("boten_id", "UNBEKANNT")
        if boten_id in self.quarantaene_liste:
            print(f"  [BLOCKIERT] Bote {boten_id} befindet sich in Quarantaene!")
            return False

        gespeichert = self.aktive_identitaeten.get(boten_id)
        if not gespeichert or not hmac.compare_digest(gespeichert["signatur"], ausweis.get("signatur", "")):
            print(f"  [BLOCKIERT] Ungueltige oder gefaelschte Identitaet ({boten_id}) abgewiesen!")
            return False

        v = payload_daten.get("v_ms", 0.0)
        if v > self.kernel.system_kontext["C"]:
            self.identitaet_entziehen(boten_id, f"Physik-Verletzung (v={v} m/s > c)")
            return False

        print(f"  [VERIFIZIERT] Bote '{gespeichert['name']}' ({boten_id}) akzeptiert.")
        return True

if __name__ == "__main__":
    print("==================================================================")
    print("MIKA IDENTITY IMMUNE SYSTEM (Immunitaet durch Identitaeten)")
    print("==================================================================\n")

    kernel = SpacetimeMasterKernel(power_mode="BALANCED")
    immun = IdentityImmuneSystem(kernel)

    bote_alpha = immun.identitaet_ausstellen("Sensor-Bote-Alpha")
    bote_beta = immun.identitaet_ausstellen("Orbital-Bote-Beta")
    angreifer = {"boten_id": "ID-FAKE01", "name": "Trojaner", "signatur": "0000ffff"}

    print("\n--- TEST 1: Legitimer Bote ---")
    immun.nachricht_pruefen(bote_alpha, {"v_ms": 465.0})

    print("\n--- TEST 2: Fremder Angreifer ohne gueltige Identitaet ---")
    immun.nachricht_pruefen(angreifer, {"v_ms": 100.0})

    print("\n--- TEST 3: Bote-Beta meldet Ueberlicht-Daten (Kompromittierung) ---")
    immun.nachricht_pruefen(bote_beta, {"v_ms": 450_000_000.0})

    print("\n--- TEST 4: Bote-Beta versucht es danach erneut ---")
    immun.nachricht_pruefen(bote_beta, {"v_ms": 120.0})
