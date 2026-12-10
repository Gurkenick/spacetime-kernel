import socket
import threading
import time
import select
from spacetime_master_orchestrator import SpacetimeMasterKernel, SpacetimeSubModule

BLOCKED_DOMAINS = {
    b"doubleclick.net", b"google-analytics.com", b"googletagmanager.com",
    b"facebook.net", b"adnxs.com", b"criteo.com", b"taboola.com", b"outbrain.com"
}

class ResilientCommServerWorker(SpacetimeSubModule):
    """
    Fehlertoleranter Kommunikations-Server mit Heartbeat-Ueberwachung,
    Non-Blocking I/O (select), Keep-Alive und automatischer Fehler-Isolierung.
    """
    def __init__(self, host="127.0.0.1", port=8080):
        super().__init__("Mika Resilient Comm-Server (Anti-Crash & Keep-Alive)")
        self.host = host
        self.port = port
        self.aktiv = False
        self.aktive_verbindungen = 0
        self.abgefangene_fehler = 0
        self.blockierte_tracker = 0
        self._lock = threading.Lock()

    def _heartbeat_loop(self):
        """Ueberwacht alle 10 Sekunden die Stabilitaet des Kommunikations-Servers."""
        while self.aktiv:
            time.sleep(10)
            with self._lock:
                conn = self.aktive_verbindungen
                err = self.abgefangene_fehler
                blk = self.blockierte_tracker
            print(f"  [HEARTBEAT-OK] Server stabil | Aktive Leitungen: {conn} | Blockierte Tracker: {blk} | Abgefangene Stoerungen: {err}")

    def _tunnel_stabil(self, client_sock, remote_sock):
        """
        Nutzt select() statt blockierender Threads: Verhindert eingefrorene Verbindungen
        und haelt beide Leitungen mit TCP_KEEPALIVE stabil.
        """
        sockets = [client_sock, remote_sock]
        timeout_sek = 30.0

        try:
            while self.aktiv:
                readable, _, exceptional = select.select(sockets, [], sockets, timeout_sek)
                if exceptional or not readable:
                    break # Sauberes Beenden bei Timeout oder Leitungsabbruch

                for s in readable:
                    data = s.recv(32768)
                    if not data:
                        return
                    ziel = remote_sock if s is client_sock else client_sock
                    ziel.sendall(data)
        except Exception:
            with self._lock:
                self.abgefangene_fehler += 1
        finally:
            for s in sockets:
                try:
                    s.close()
                except Exception:
                    pass

    def _client_verarbeiten(self, client_sock):
        with self._lock:
            self.aktive_verbindungen += 1

        try:
            client_sock.settimeout(5.0)
            client_sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            client_sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)

            request = client_sock.recv(8192)
            if not request:
                return

            first_line = request.split(b"\r\n")[0]
            parts = first_line.split(b" ")
            if len(parts) < 2:
                return

            method, url = parts[0], parts[1]

            # Tracker-Schutz
            for bad in BLOCKED_DOMAINS:
                if bad in url:
                    with self._lock:
                        self.blockierte_tracker += 1
                    client_sock.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\n\r\n")
                    return

            if method == b"CONNECT":
                host_port = url.split(b":")
                host = host_port[0].decode("utf-8", errors="ignore")
                port = int(host_port[1]) if len(host_port) > 1 else 443

                # Automatischer Retry (2 Versuche) bei kurzen WLAN-Aussetzern
                remote_sock = None
                for versuch in range(2):
                    try:
                        remote_sock = socket.create_connection((host, port), timeout=5.0)
                        break
                    except Exception:
                        time.sleep(0.1)

                if not remote_sock:
                    with self._lock:
                        self.abgefangene_fehler += 1
                    client_sock.sendall(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n")
                    return

                remote_sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                remote_sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                client_sock.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")

                # Stabiler Non-Blocking Tunnel
                self._tunnel_stabil(client_sock, remote_sock)

        except Exception:
            with self._lock:
                self.abgefangene_fehler += 1
        finally:
            try:
                client_sock.close()
            except Exception:
                pass
            with self._lock:
                self.aktive_verbindungen -= 1

    def ausfuehren(self, daten_paket):
        if not self.ist_initialisiert:
            raise RuntimeError("Kommunikations-Server wurde nicht vom Kernel angelernt!")

        self.aktiv = True
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((self.host, self.port))
        server.listen(256)

        # Heartbeat-Monitor im Hintergrund starten
        threading.Thread(target=self._heartbeat_loop, daemon=True).start()

        print(f"\n[MIKA RESILIENT SERVER] Aktiv auf {self.host}:{self.port}")
        print("  -> Schutzfunktionen: TCP Keep-Alive, Auto-Retry (WLAN-Schutz), Select-Multiplexing & Heartbeat.")
        print("  -> Beenden mit Strg+C\n")

        try:
            while self.aktiv:
                client_sock, _ = server.accept()
                threading.Thread(target=self._client_verarbeiten, args=(client_sock,), daemon=True).start()
        except KeyboardInterrupt:
            self.aktiv = False
            server.close()
            print("\n[MIKA] Kommunikations-Server kontrolliert heruntergefahren.")

if __name__ == "__main__":
    kernel = SpacetimeMasterKernel(power_mode="BALANCED")
    comm_server = ResilientCommServerWorker(host="127.0.0.1", port=8080)
    kernel.modul_registrieren_und_anlernen(comm_server)
    comm_server.ausfuehren({})
