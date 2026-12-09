import ctypes, os, time, numpy as np
from spacetime_master_orchestrator import SpacetimeMasterKernel, SpacetimeSubModule

cuda_lib = ctypes.CDLL(os.path.abspath("libspacetime_cuda.so"))
arr_t = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
cuda_lib.mika_cuda_dual_stream_sync.argtypes = [arr_t, arr_t, arr_t, arr_t, arr_t, arr_t, arr_t, ctypes.c_size_t, ctypes.c_double, ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_int)]
cuda_lib.mika_cuda_dual_stream_sync.restype = ctypes.c_uint64

class CudaMultiStreamWorker(SpacetimeSubModule):
    def __init__(self):
        super().__init__("Hardware CUDA Multi-Stream GPU-Worker")

    def ausfuehren(self, paket):
        n = len(paket["masse"])
        pos, imp = paket["pos_xyz"], paket["impuls_xyz"]
        s0, s1, cnt = ctypes.c_float(), ctypes.c_float(), ctypes.c_int()
        t0 = time.perf_counter()
        h = cuda_lib.mika_cuda_dual_stream_sync(
            paket["masse"], np.ascontiguousarray(pos[:,0]), np.ascontiguousarray(pos[:,1]), np.ascontiguousarray(pos[:,2]),
            np.ascontiguousarray(imp[:,0]), np.ascontiguousarray(imp[:,1]), np.ascontiguousarray(imp[:,2]),
            n, self.system_regeln["skala_a"], ctypes.byref(s0), ctypes.byref(s1), ctypes.byref(cnt)
        )
        ms = (time.perf_counter() - t0) * 1000.0
        paket["cuda_report"] = {"gpus": cnt.value, "s0": round(s0.value, 3), "s1": round(s1.value, 3), "drift": round(abs(s0.value - s1.value), 3), "ms": round(ms, 2), "mps": round((n / (ms/1000.0))/1e6, 2), "hash": hex(h)}
        return paket

if __name__ == "__main__":
    kernel = SpacetimeMasterKernel(power_mode="TURBO", skala_a=1.0)
    worker = CudaMultiStreamWorker()
    kernel.modul_registrieren_und_anlernen(worker)
    N = 10_000_000
    print(f"\n[MIKA] Sende {N:,} 3D-Knoten an 2 parallele CUDA-Hardware-Streams...")
    res = worker.ausfuehren({"masse": np.full(N, 5.972e24), "pos_xyz": np.full((N,3), [6.371e6, 1.5e6, 2.2e6]), "impuls_xyz": np.full((N,3), [465.0, -120.0, 80.0])})["cuda_report"]
    print(f"[MIKA CUDA-TELEMETRIE] GPUs: {res['gpus']} | Stream 0: {res['s0']} ms | Stream 1: {res['s1']} ms | Drift: {res['drift']} ms | Durchsatz: {res['mps']} Mio./s | Hash: {res['hash']}")
