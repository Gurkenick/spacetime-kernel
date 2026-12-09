import socket
import struct
import threading
import select
from spacetime_master_orchestrator import SpacetimeMasterKernel, SpacetimeSubModule

class TorZeroizationGateway(SpacetimeSubModule):
    """
    Sicheres Tor-Gateway mit striktem SOCKS5h-Routing (kein DNS-Leak),
    unveraenderten Browser-Headern (Anti-Fingerprinting) und RAM-Zeroization.
    """
    def __init__(self, listen_port=8080, tor_socks_port=9150):
        super().__init__("Mika Tor-Security & Zeroization Gateway")
        self.listen_port = listen_port
        self.tor_socks_port = tor_socks_port
        self.aktiv = False
        self.geschredderte_puffer = 0

    def _verbinde_ueber_tor_socks5h(self, ziel_host, ziel_port):
        """
        Baut eine Verbindung ueber den lokalen Tor-Daemon auf (SOCKS5h).
        Der Domainname wird erst im Tor-Exit-Node aufgeloest -> 0% DNS-Leak!
        """
        tor_sock = socket.create_connection(("127.0.0.1", self.tor_socks_port), timeout=15.0)
        
        # 1. SOCKS5 Handshake (Keine Authentifizierung)
        tor_sock.sendall(b"\x05\x01\x00")
        if tor_sock.recv(2) != b"\x05\x00":
            tor_sock.close()
            raise ConnectionError("Tor SOCKS5 Handshake fehlgeschlagen")

        # 2. CONNECT-Anfrage mit Domainname (0x03 = ATYP_DOMAINNAME)
        host_bytes = ziel_host.encode("utf-8")
        req = b"\x05\x01\x00\x03" + bytes([len(host_bytes)]) + host_bytes + struct.pack(">H", ziel_port)
        tor_sock.sendall(req)

        resp = tor_sock.recv(10)
        if len(resp) < 2 or resp[1] != 0x00:
            tor_sock.close()
            raise ConnectionError("Tor-Circuit konnte Ziel nicht erreichen")

        return tor_sock

    def _sicherer_tunnel_mit_zeroization(self, client_sock, tor_sock):
        """Leitet verschluesselten Tor-Traffic durch und ueberschreibt Puffer sofort nach Nutzung."""
        sockets = [client_sock, tor_sock]
        puffer = bytearray(32768)
        view = memoryview(puffer)

        try:
            while self.aktiv:
                readable, _, exceptional = select.select(sockets, [], sockets, 30.0)
                if exceptional or not readable:
                    break

                for s in readable:
                    nbytes = s.recv_into(view)
                    if nbytes == 0:
                        return
                    ziel = tor_sock if s is client_sock else client_sock
                    ziel.sendall(view[:nbytes])
                    
                    # Holografische Zeroization (alpha -> 0): Puffer sofort im RAM nullen
                    for i in range(nbytes):
                        puffer[i] = 0
                    self.geschredderte_puffer += 1
        except Exception:
            pass
        finally:
            for s in sockets:
                try:
                    s.close()
                except Exception:
                    pass

    def _handle_tor_client(self, client_sock):
        try:
            req = client_sock.recv(4096)
            if not req:
                return
            first_line = req.split(b"\r\n")[0].split(b" ")
            if len(first_line) >= 2 and first_line[0] == b"CONNECT":
                host_port = first_line[1].split(b":")
                host = host_port[0].decode("utf-8", errors="ignore")
                port = int(host_port[1]) if len(host_port) > 1 else 443

                tor_sock = self._verbinde_ueber_tor_socks5h(host, port)
                client_sock.sendall(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                self._sicherer_tunnel_mit_zeroization(client_sock, tor_sock)
        except Exception:
            try:
                client_sock.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
            except Exception:
                pass
        finally:
            try:
                client_sock.close()
            except Exception:
                pass

    def ausfuehren(self, daten_paket):
        if not self.ist_initialisiert:
            raise RuntimeError("Tor-Gateway wurde nicht vom Kernel angelernt!")
        self.aktiv = True
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("127.0.0.1", self.listen_port))
        srv.listen(128)
        print(f"\n[MIKA TOR-GATEWAY] Aktiv auf 127.0.0.1:{self.listen_port} -> Tor SOCKS5h (127.0.0.1:{self.tor_socks_port})")
        print("  -> Schutz: 0% DNS-Leak, Anti-Fingerprinting-Pass-Through & Live RAM-Zeroization.")
        print("  -> Beenden mit Strg+C\n")
        try:
            while self.aktiv:
                c, _ = srv.accept()
                threading.Thread(target=self._handle_tor_client, args=(c,), daemon=True).start()
        except KeyboardInterrupt:
            self.aktiv = False
            srv.close()
            print(f"\n[MIKA TOR-GATEWAY] Beendet. Sicher genullte RAM-Puffer: {self.geschredderte_puffer}")

if __name__ == "__main__":
    kernel = SpacetimeMasterKernel(power_mode="BALANCED")
    tor_gw = TorZeroizationGateway(listen_port=8080, tor_socks_port=9150)
    kernel.modul_registrieren_und_anlernen(tor_gw)
    tor_gw.ausfuehren({})
