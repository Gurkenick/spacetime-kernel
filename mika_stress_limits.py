import socket, time, subprocess, statistics
from concurrent.futures import ThreadPoolExecutor

HOST, PORT = "127.0.0.1", 8080

def get_ram_mb():
    try:
        pid = subprocess.check_output(["pgrep", "-f", "mika_resilient_server.py"], text=True).strip().splitlines()[0]
        with open(f"/proc/{pid}/status") as f:
            for line in f:
                if line.startswith("VmRSS:"):
                    return round(int(line.split()[1]) / 1024.0, 2)
    except Exception:
        pass
    return 0.0

def sende_paket(_):
    t0 = time.perf_counter()
    try:
        s = socket.create_connection((HOST, PORT), timeout=2.0)
        s.sendall(b"CONNECT doubleclick.net:443 HTTP/1.1\r\nHost: doubleclick.net:443\r\n\r\n")
        resp = s.recv(128)
        s.close()
        return (b"403" in resp, (time.perf_counter() - t0) * 1000.0)
    except Exception:
        return (False, (time.perf_counter() - t0) * 1000.0)

def stufe_testen(name, anfragen, clients):
    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=clients) as ex:
        res = list(ex.map(sende_paket, range(anfragen)))
    sek = time.perf_counter() - t0

    lats = [r[1] for r in res if r[0]]
    ok = len(lats)
    err = anfragen - ok
    rps = ok / sek
    p50 = statistics.median(lats) if lats else 0.0
    p99 = sorted(lats)[int(len(lats) * 0.99)] if len(lats) > 10 else p50
    ram = get_ram_mb()

    print(f"[{name}] ({clients} parallele Leitungen | {anfragen} Pakete)")
    print(f"  -> Durchsatz:    {rps:,.0f} Anfragen/Sekunde")
    print(f"  -> Latenz (P50): {p50:.2f} ms | Worst-Case (P99): {p99:.2f} ms")
    print(f"  -> Erfolg:       {(ok/anfragen)*100:.1f}% (Abgelehnt/Limit: {err}) | Dienst-RAM: {ram} MB\n")
    return {"rps": rps, "p50": p50, "p99": p99, "err": err, "ram": ram}

if __name__ == "__main__":
    print("==================================================================")
    print("MIKA SERVER LEISTUNGS- & GRENZBEREICHS-BENCHMARK (127.0.0.1:8080)")
    print("==================================================================\n")
    r1 = stufe_testen("STUFE 1: NORMALBETRIEB", 1000, 10)
    r2 = stufe_testen("STUFE 2: HOHE LAST", 3000, 64)
    r3 = stufe_testen("STUFE 3: GRENZBEREICH", 5000, 250)
    print(f"[FAZIT] Max. RAM unter Volllast: {max(r1['ram'], r2['ram'], r3['ram'])} MB | Max. Durchsatz: {max(r1['rps'], r2['rps'], r3['rps']):,.0f} Req/s")
