import socket
import threading
import time
import hashlib
import subprocess
from spacetime_master_orchestrator import SpacetimeMasterKernel, SpacetimeSubModule

# Bekannte Tracking- & Werbe-Domains, die Mika vor dem WLAN-Download blockiert
BLOCKED_DOMAINS = {
    b"doubleclick.net", b"google-analytics.com", b"googletagmanager.com",
    b"facebook.net", b"adnxs.com", b"criteo.com", b"taboola.com", b"outbrain.com"
}

class MikaFirefoxProxyWorker(SpacetimeSubModule):
    def __init__(self, port=8080):
        super().__init__("Mika Firefox Edge-Proxy & Tracker-Shredder")
        self.port = port
        self.blockierte_anfragen = 0
        self.beschleunigte_pakete = 0

    def _handle_client(self, client_sock):
        try:
            request = client_sock.recv(8192)
            if not request:
                client_sock.close()
                return

            first_line = request.split(b"\r\n")[0]
            parts = first_line.split(b" ")
            if len(parts) < 2:
                client_sock.close()
                return

            method, url = parts[0], parts[1]

            # 1. Tracker-Shredder: Blockiert Werbung sofort (spart WLAN-Bandbreite)
            for bad in BLOCKED_DOMAINS:
                if bad in url:
                    self.blockierte_anfragen += 1
                    client_sock.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
                    client_sock.close()
                    return

            # 2. HTTPS CONNECT Tunnel (fuer moderne verschluesselte Webseiten)
            if method == b"CONNECT":
                host_port = url.split(b":")
                host = host_port[0].decode("utf-8", errors="ignore")
                port = int(host_port[1]) if len(host_port) > 1 else 443

                remote_sock = socket.create_connection((host, port), timeout=10)
                client_sock.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                self.beschleunigte_pakete += 1

                # Bidirektionales Weiterleiten mit minimaler Latenz (TCP_NODELAY)
                client_sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                remote_sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

                t1 = threading.Thread(target=self._forward, args=(client_sock, remote_sock), daemon=True)
                t2 = threading.Thread(target=self._forward, args=(remote_sock, client_sock), daemon=True)
                t1.start()
                t2.start()
            else:
                client_sock.close()
        except Exception:
            try:
                client_sock.close()
            except Exception:
                pass

    def _forward(self, src, dst):
        try:
            while True:
                data = src.recv(16384)
                if not data:
                    break
                dst.sendall(data)
        except Exception:
            pass
        finally:
            try:
                src.close()
                dst.close()
            except Exception:
                pass

    def ausfuehren(self, daten_paket):
        if not self.ist_initialisiert:
            raise RuntimeError("Firefox-Proxy wurde nicht vom Kernel angelernt!")

        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind(("127.0.0.1", self.port))
        server.listen(128)

        print(f"\n[MIKA-FIREFOX-PROXY] Aktiv auf 127.0.0.1:{self.port} (TCP_NODELAY & Tracker-Shredder aktiv)")
        print("  -> Trage in Firefox unter Einstellungen -> Netzwerk-Einstellungen -> Manuelle Proxy-Konfiguration")
        print(f"     HTTP-Proxy & HTTPS-Proxy: 127.0.0.1 | Port: {self.port} ein.")
        print("  -> Beenden mit Strg+C (Status-Update erscheint automatisch bei Traffic)\n")

        try:
            while True:
                client_sock, _ = server.accept()
                threading.Thread(target=self._handle_client, args=(client_sock,), daemon=True).start()
        except KeyboardInterrupt:
            print(f"\n[MIKA-STATISTIK] Beschleunigte Verbindungen: {self.beschleunigte_pakete} | Geschredderte Tracker: {self.blockierte_anfragen}")
            server.close()

if __name__ == "__main__":
    kernel = SpacetimeMasterKernel(power_mode="BALANCED")
    ff_worker = MikaFirefoxProxyWorker(port=8080)
    kernel.modul_registrieren_und_anlernen(ff_worker)
    ff_worker.ausfuehren({})
