import ctypes, os, time, numpy as np
from spacetime_master_orchestrator import SpacetimeMasterKernel, SpacetimeSubModule

pool_lib = ctypes.CDLL(os.path.abspath("libspacetime_cuda_pool.so"))
arr_t = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
pool_lib.mika_cuda_pool_init.argtypes = [ctypes.c_size_t]
pool_lib.mika_cuda_pool_init.restype = ctypes.c_int
pool_lib.mika_cuda_pool_run.argtypes = [arr_t, arr_t, arr_t, arr_t, arr_t, arr_t, arr_t, ctypes.c_size_t, ctypes.c_double, ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float)]
pool_lib.mika_cuda_pool_run.restype = ctypes.c_uint64

class CudaPersistentPoolWorker(SpacetimeSubModule):
    def __init__(self, max_knoten=10_000_000):
        super().__init__("CUDA Persistent VRAM-Pool Worker")
        if pool_lib.mika_cuda_pool_init(max_knoten) != 1:
            raise RuntimeError("VRAM-Pool konnte nicht initialisiert werden!")

    def ausfuehren(self, paket):
        n = len(paket["masse"])
        pos, imp = paket["pos_xyz"], paket["impuls_xyz"]
        s0, s1 = ctypes.c_float(), ctypes.c_float()
        t0 = time.perf_counter()
        h = pool_lib.mika_cuda_pool_run(
            paket["masse"], np.ascontiguousarray(pos[:,0]), np.ascontiguousarray(pos[:,1]), np.ascontiguousarray(pos[:,2]),
            np.ascontiguousarray(imp[:,0]), np.ascontiguousarray(imp[:,1]), np.ascontiguousarray(imp[:,2]),
            n, self.system_regeln["skala_a"], ctypes.byref(s0), ctypes.byref(s1)
        )
        ms = (time.perf_counter() - t0) * 1000.0
        paket["pool_report"] = {"s0": round(s0.value, 3), "s1": round(s1.value, 3), "drift": round(abs(s0.value - s1.value), 3), "ms": round(ms, 2), "mps": round((n / (ms/1000.0))/1e6, 2)}
        return paket

    def schliessen(self):
        pool_lib.mika_cuda_pool_free()

if __name__ == "__main__":
    kernel = SpacetimeMasterKernel(power_mode="TURBO", skala_a=1.0)
    worker = CudaPersistentPoolWorker(max_knoten=10_000_000)
    kernel.modul_registrieren_und_anlernen(worker)

    N = 10_000_000
    paket = {"masse": np.full(N, 5.972e24), "pos_xyz": np.full((N,3), [6.371e6, 1.5e6, 2.2e6]), "impuls_xyz": np.full((N,3), [465.0, -120.0, 80.0])}

    # 3 schnelle Durchlaeufe hintereinander im warmen VRAM-Pool
    for run in range(1, 4):
        rep = worker.ausfuehren(paket)["pool_report"]
        print(f"[MIKA VRAM-POOL RUN #{run}] Zeit: {rep['ms']} ms | Durchsatz: {rep['mps']} Mio./s | Stream-Drift: {rep['drift']} ms")

    worker.schliessen()
