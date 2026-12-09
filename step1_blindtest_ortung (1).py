import math
import random

# ==========================================================
# 0. UNVERAENDERTER KERN: DEINE ZEITDILATATIONS-FORMEL
# ==========================================================
C = 299792458.0          # Lichtgeschwindigkeit (m/s)
L_P = 1.616255e-35       # Planck-Laenge (m)
M_P = 2.176434e-8        # Planck-Masse (kg)

def berechne_alpha_gesamt(masse_kg, sensor_xyz, quelle_xyz, impuls_xyz, masseteilchen_kg, skala_a=1.0):
    """
    Deine urspruengliche Zeitdilatationsformel (unveraendert als Forschungsgegenstand).
    """
    dx = sensor_xyz[0] - quelle_xyz[0]
    dy = sensor_xyz[1] - quelle_xyz[1]
    dz = sensor_xyz[2] - quelle_xyz[2]
    r = max(math.sqrt(dx**2 + dy**2 + dz**2), L_P)

    schwarzschild_term = 2.0 * (masse_kg / M_P) * (L_P / r)
    if schwarzschild_term >= 1.0:
        return 0.0
    alpha_grav = math.sqrt(1.0 - schwarzschild_term)

    px, py, pz = impuls_xyz
    p_quadrat = px**2 + py**2 + pz**2
    if masseteilchen_kg > 0:
        mc = masseteilchen_kg * C
        alpha_impuls = mc / math.sqrt(p_quadrat + (mc**2))
    else:
        alpha_impuls = 1.0

    return alpha_grav * alpha_impuls * skala_a

# ==========================================================
# 1. BLACKBOX "NATUR" (ERZEUGT UNBEKANNTE POSITION & RAUSCHEN)
# ==========================================================
class NaturBlackbox:
    """
    Kapselt die wahre Position, sodass der Ortungs-Algorithmus
    keinerlei Zugriff darauf hat (echter Blindtest).
    """
    def __init__(self, masse_kg, impuls_xyz, masseteilchen_kg, skala_a=1.0, rausch_pegel_rel=1e-13):
        self.__geheime_pos = (
            random.uniform(-15000.0, 15000.0),
            random.uniform(-15000.0, 15000.0),
            random.uniform(1000.0, 15000.0)
        )
        self.masse_kg = masse_kg
        self.impuls_xyz = impuls_xyz
        self.masseteilchen_kg = masseteilchen_kg
        self.skala_a = skala_a
        self.rausch_pegel_rel = rausch_pegel_rel

    def messe_uhr_an_sensor(self, sensor_xyz):
        exaktes_alpha = berechne_alpha_gesamt(
            self.masse_kg, sensor_xyz, self.__geheime_pos,
            self.impuls_xyz, self.masseteilchen_kg, self.skala_a
        )
        # Realistisches Gausssches Messrauschen hinzufuegen
        rauschen = random.gauss(0.0, self.rausch_pegel_rel)
        return min(exaktes_alpha + rauschen, 0.999999999999999)

    def pruefe_ergebnis(self, geschaetzte_pos):
        dx = self.__geheime_pos[0] - geschaetzte_pos[0]
        dy = self.__geheime_pos[1] - geschaetzte_pos[1]
        dz = self.__geheime_pos[2] - geschaetzte_pos[2]
        fehler_meter = math.sqrt(dx**2 + dy**2 + dz**2)
        return self.__geheime_pos, fehler_meter

# ==========================================================
# 2. UNABHAENGIGER ORTUNGS-ALGORITHMUS (KENNT NUR SENSORWERTE)
# ==========================================================
def abstand_aus_alpha(alpha_gemessen, masse_kg, impuls_xyz, masseteilchen_kg, skala_a=1.0):
    px, py, pz = impuls_xyz
    p_quadrat = px**2 + py**2 + pz**2
    if masseteilchen_kg > 0:
        mc = masseteilchen_kg * C
        alpha_impuls = mc / math.sqrt(p_quadrat + (mc**2))
    else:
        alpha_impuls = 1.0

    alpha_grav = alpha_gemessen / (alpha_impuls * skala_a)
    if alpha_grav >= 1.0:
        return 1e12  # Fallback bei extremem Rauschen
    return (2.0 * (masse_kg / M_P) * L_P) / (1.0 - alpha_grav**2)

def schaetze_3d_position_robust(sensoren, abstaende):
    """
    Nutzt ueberbestimmte Trilateration (Methode der kleinsten Quadrate / Least Squares)
    mit mehr als 4 Sensoren, um Messrauschen aktiv herauszufiltern.
    """
    p1 = sensoren[0]
    r1 = abstaende[0]

    A = []
    b = []
    for i in range(1, len(sensoren)):
        xi, yi, zi = sensoren[i]
        ri = abstaende[i]
        A.append([2 * (xi - p1[0]), 2 * (yi - p1[1]), 2 * (zi - p1[2])])
        b.append((r1**2 - ri**2) - (p1[0]**2 - xi**2) - (p1[1]**2 - yi**2) - (p1[2]**2 - zi**2))

    # Normalengleichung (A^T * A) * x = A^T * b aufbauen
    ATA = [[sum(A[k][i] * A[k][j] for k in range(len(A))) for j in range(3)] for i in range(3)]
    ATb = [sum(A[k][i] * b[k] for k in range(len(A))) for i in range(3)]

    # Gauss-Elimination fuer 3x3 Normalengleichung
    for i in range(3):
        pivot = ATA[i][i]
        for j in range(i, 3):
            ATA[i][j] /= pivot
        ATb[i] /= pivot
        for k in range(3):
            if k != i:
                faktor = ATA[k][i]
                for j in range(i, 3):
                    ATA[k][j] -= faktor * ATA[i][j]
                ATb[k] -= faktor * ATb[i]

    return (ATb[0], ATb[1], ATb[2])

# ==========================================================
# 3. DURCHFUEHRUNG DES BLINDTESTS (10 ZUFALLS-DURCHLAEUFE)
# ==========================================================
if __name__ == "__main__":
    print("==================================================================")
    print("SCHRITT 1: UNABHAENGIGER 3D-ORTUNGS-BLINDTEST MIT MESSRAUSCHEN")
    print("==================================================================\n")

    # 6 raeumlich verteilte Sensoren (fuer robuste Fehlerkompensation)
    sensoren = [
        (-20000.0, -20000.0, 0.0),
        ( 20000.0, -20000.0, 5000.0),
        (-20000.0,  20000.0, 10000.0),
        ( 20000.0,  20000.0, 15000.0),
        (     0.0,      0.0, 25000.0),
        ( 10000.0, -10000.0, -5000.0)
    ]

    masse_test = 5.972e24
    impuls_test = (100.0, 50.0, 25.0)
    teilchen_masse = 1.0

    # Testreihe A: Ideal (ohne Rauschen) vs. Testreihe B: Realistisch (mit Atomuhr-Rauschen)
    for modus, rauschen in [("OHNE Rauschen (Kontrolltest)", 0.0), ("MIT Messrauschen (Sigma = 1e-14)", 1e-14)]:
        print(f"--- Modus: {modus} ---")
        gesamt_fehler = 0.0
        durchlaeufe = 5

        for lauf in range(1, durchlaeufe + 1):
            # Blackbox erzeugt geheime Zufallsposition
            natur = NaturBlackbox(masse_test, impuls_test, teilchen_masse, rausch_pegel_rel=rauschen)

            # Ortungs-System misst NUR verrauschte alpha-Werte an den Sensoren
            gemessene_radien = []
            for s in sensoren:
                alpha_s = natur.messe_uhr_an_sensor(s)
                r_s = abstand_aus_alpha(alpha_s, masse_test, impuls_test, teilchen_masse)
                gemessene_radien.append(r_s)

            # Unabhaengige Schaetzung der 3D-Position
            geschaetzt = schaetze_3d_position_robust(sensoren, gemessene_radien)
            wahr, fehler_m = natur.pruefe_ergebnis(geschaetzt)
            gesamt_fehler += fehler_m

            print(f"  Lauf {lauf}: Wahre Pos = ({wahr[0]:8.1f}, {wahr[1]:8.1f}, {wahr[2]:8.1f}) | "
                  f"Geschaetzt = ({geschaetzt[0]:8.1f}, {geschaetzt[1]:8.1f}, {geschaetzt[2]:8.1f}) | "
                  f"Fehler = {fehler_m:.4f} m")

        print(f"--> Durchschnittlicher Ortungsfehler: {gesamt_fehler / durchlaeufe:.4f} Meter\n")
