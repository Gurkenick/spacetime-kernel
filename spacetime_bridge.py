import ctypes
import os
import numpy as np

# C++ Bibliothek laden
lib_path = os.path.abspath("libspacetime.so")
_lib = ctypes.CDLL(lib_path)

# Argument- und Rueckgabetypen definieren
_lib.py_berechne_alpha.argtypes = [
    ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double,
    ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double, ctypes.c_double
]
_lib.py_berechne_alpha.restype = ctypes.c_double

_lib.py_verarbeite_schwarm_shredder.argtypes = [
    np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS"),
    np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS"),
    np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS"),
    np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS"),
    np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS"),
    np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS"),
    np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS"),
    ctypes.c_size_t, ctypes.c_double, ctypes.c_double, ctypes.c_int,
    ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double)
]
_lib.py_verarbeite_schwarm_shredder.restype = ctypes.c_uint64

def verarbeite_schwarm_in_cpp(m, x, y, z, px, py, pz, teilchen_m=1.0, skala_a=1.0, mode="BALANCED"):
    mode_map = {"ECO": 0, "BALANCED": 1, "TURBO": 2}
    mode_id = mode_map.get(mode.upper(), 1)
    n = len(m)

    out_ms = ctypes.c_double()
    out_mps = ctypes.c_double()

    horizont_hash = _lib.py_verarbeite_schwarm_shredder(
        m, x, y, z, px, py, pz, n, teilchen_m, skala_a, mode_id,
        ctypes.byref(out_ms), ctypes.byref(out_mps)
    )
    return {
        "horizont_hash_hex": hex(horizont_hash),
        "zeit_ms": round(out_ms.value, 2),
        "durchsatz_mps": round(out_mps.value, 2)
    }

if __name__ == "__main__":
    N = 2_000_000 # 2 Millionen Knoten aus Python direkt an C++ uebergeben
    print("==================================================================")
    print(f"STUFE 3 TEST: PYTHON -> C++ BRIDGE ({N:,} 3D-KNOTEN)")
    print("==================================================================\n")

    m = np.full(N, 5.972e24, dtype=np.float64)
    x = np.full(N, 6.371e6, dtype=np.float64)
    y = np.full(N, 1.5e6, dtype=np.float64)
    z = np.full(N, 2.2e6, dtype=np.float64)
    px = np.full(N, 465.0, dtype=np.float64)
    py = np.full(N, -120.0, dtype=np.float64)
    pz = np.full(N, 80.0, dtype=np.float64)

    ergebnis = verarbeite_schwarm_in_cpp(m, x, y, z, px, py, pz, mode="BALANCED")
    print(f"  -> Python-Aufruf Rechenzeit:  {ergebnis['zeit_ms']} ms")
    print(f"  -> Durchsatz aus Python:      {ergebnis['durchsatz_mps']} Mio. Knoten/Sekunde!")
    print(f"  -> 2D-Horizont-Hash:          {ergebnis['horizont_hash_hex']}")
