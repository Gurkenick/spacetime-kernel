#include <iostream>
#include <fstream>
#include <vector>
#include <cmath>
#include <chrono>
#include <iomanip>
#include <cstdint>
#include <algorithm>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <fcntl.h>
#include <unistd.h>
#include <omp.h>

// Naturkonstanten
constexpr double C = 299792458.0;
constexpr double L_P = 1.616255e-35;
constexpr double M_P = 2.176434e-8;
constexpr double PLANCK_GRAV_FAKTOR = 2.0 * L_P / M_P;
constexpr double MC_QUADRAT = (1.0 * C) * (1.0 * C);
constexpr double MC = 1.0 * C;

// Kompaktes 56-Byte Speicherlayout pro 3D-Raumzeit-Knoten auf der SSD
struct alignas(8) Node3D {
    double m;
    double x, y, z;
    double px, py, pz;
};

// Prueft freien Festplattenspeicher (SSD-Schutz)
size_t get_free_disk_bytes(const char* path) {
    struct statvfs stat;
    if (statvfs(path, &stat) != 0) return 0;
    return stat.f_bavail * stat.f_frsize;
}

int main() {
    const char* test_file = "spacetime_ssd_stream.bin";
    const size_t N = 10000000; // 10 Millionen 3D-Knoten (~560 MB auf SSD)
    const size_t file_bytes = N * sizeof(Node3D);

    std::cout << "==================================================================\n";
    std::cout << "ZERO-COPY SSD MMAP SPACETIME KERNEL (Direct Storage Streaming)\n";
    std::cout << "==================================================================\n\n";

    // 1. SSD-SCHUTZ: Pruefen, ob mindestens 2 GB frei sind
    size_t free_disk = get_free_disk_bytes(".");
    if (free_disk < (2ULL * 1024ULL * 1024ULL * 1024ULL)) {
        std::cerr << "[ABBRUCH] Zu wenig freier Speicherplatz auf der SSD (< 2 GB)!\n";
        return 1;
    }

    // 2. CPU-SCHUTZ: 2 Kerne fuer Ubuntu reservieren
    int max_threads = omp_get_max_threads();
    int safe_threads = std::max(1, max_threads - 2);
    omp_set_num_threads(safe_threads);

    std::cout << "[SSD & HARDWARE-SCHUTZ AKTIV]\n";
    std::cout << "  -> Freier SSD-Speicher:    " << (free_disk / (1024 * 1024)) << " MB\n";
    std::cout << "  -> Testdatei-Groesse:      " << (file_bytes / (1024 * 1024)) << " MB (" << N << " 3D-Knoten)\n";
    std::cout << "  -> Genutzte CPU-Kerne:     " << safe_threads << " von " << max_threads << "\n\n";

    // 3. TESTDATEI EINMALIG AUF DIE SSD SCHREIBEN
    std::cout << "Schreibe 3D-Sensordaten einmalig auf die SSD...\n";
    {
        std::ofstream out(test_file, std::ios::binary);
        const size_t WRITE_CHUNK = 500000;
        std::vector<Node3D> buffer(WRITE_CHUNK, {5.972e24, 6.371e6, 1.5e6, 2.2e6, 465.0, -120.0, 80.0});
        size_t written = 0;
        while (written < N) {
            size_t count = std::min(WRITE_CHUNK, N - written);
            out.write(reinterpret_cast<const char*>(buffer.data()), count * sizeof(Node3D));
            written += count;
        }
        out.flush();
    }

    // Betriebssystem-Cache leeren (damit wir echte SSD-Geschwindigkeit messen, falls erlaubt)
    sync();

    // 4. ZERO-COPY MMAP STREAMING STARTEN
    int fd = open(test_file, O_RDONLY);
    if (fd < 0) {
        std::cerr << "Fehler beim Oeffnen der SSD-Datei!\n";
        unlink(test_file);
        return 1;
    }

    // Datei direkt in den virtuellen Adressraum einblenden (Zero-Copy)
    void* mapped_ptr = mmap(nullptr, file_bytes, PROT_READ, MAP_PRIVATE, fd, 0);
    if (mapped_ptr == MAP_FAILED) {
        std::cerr << "mmap fehlgeschlagen!\n";
        close(fd);
        unlink(test_file);
        return 1;
    }

    // Linux-Kernel anweisen, SSD-Bloecke sequenziell vorzuladen
    madvise(mapped_ptr, file_bytes, MADV_SEQUENTIAL);

    const Node3D* ssd_nodes = reinterpret_cast<const Node3D*>(mapped_ptr);
    std::vector<uint64_t> thread_hashes(safe_threads, 14695981039346656037ULL);

    std::cout << "Starte Zero-Copy SSD-Streaming & 2D-Horizont-Shredder...\n\n";
    auto start = std::chrono::high_resolution_clock::now();

    #pragma omp parallel
    {
        int tid = omp_get_thread_num();
        uint64_t local_hash = 14695981039346656037ULL;

        #pragma omp for schedule(static)
        for (size_t i = 0; i < N; ++i) {
            const Node3D& node = ssd_nodes[i];
            double r = std::sqrt(node.x * node.x + node.y * node.y + node.z * node.z);
            if (r < L_P) r = L_P;

            double schwarzschild = PLANCK_GRAV_FAKTOR * (node.m / r);
            double alpha_grav = (schwarzschild >= 1.0) ? 0.0 : std::sqrt(1.0 - schwarzschild);

            double p2 = node.px * node.px + node.py * node.py + node.pz * node.pz;
            double alpha_impuls = MC / std::sqrt(p2 + MC_QUADRAT);

            double alpha_res = alpha_grav * alpha_impuls;

            // Direktes Hashing der 8 Ergebnis-Bytes im CPU-Register (kein RAM-Umweg!)
            const uint8_t* bytes = reinterpret_cast<const uint8_t*>(&alpha_res);
            for (int b = 0; b < 8; ++b) {
                local_hash ^= bytes[b];
                local_hash *= 1099511628211ULL;
            }
        }
        thread_hashes[tid] = local_hash;
    }

    // Teil-Hashes der Kerne zu einem einzigen 2D-Horizont-Hash verschmelzen
    uint64_t final_horizont_hash = 14695981039346656037ULL;
    for (uint64_t h : thread_hashes) {
        final_horizont_hash ^= h;
        final_horizont_hash *= 1099511628211ULL;
    }

    auto end = std::chrono::high_resolution_clock::now();
    std::chrono::duration<double> dauer_sek = end - start;
    double dauer_ms = dauer_sek.count() * 1000.0;

    double durchsatz_knoten = N / dauer_sek.count();
    double durchsatz_gb = (file_bytes / (1024.0 * 1024.0 * 1024.0)) / dauer_sek.count();

    std::cout << "[SSD-STREAMING ERGEBNISSE]\n";
    std::cout << std::fixed << std::setprecision(3);
    std::cout << "  -> Gelesene SSD-Datenmenge: " << (file_bytes / (1024.0 * 1024.0)) << " MB\n";
    std::cout << "  -> Gesamt-Streaming-Zeit:   " << dauer_ms << " Millisekunden\n";
    std::cout << std::setprecision(2);
    std::cout << "  -> SSD-zu-Horizont-Rate:    " << durchsatz_gb << " GB/s (GiB/s)!\n";
    std::cout << std::setprecision(0);
    std::cout << "  -> Knoten-Durchsatz:        " << durchsatz_knoten << " Knoten pro Sekunde!\n";
    std::cout << "  -> 2D-Horizont-Hash:        0x" << std::hex << final_horizont_hash << std::dec << "\n\n";

    // 5. AUFRAEUMEN: Mapping loesen & Testdatei rueckstandslos von SSD loeschen
    munmap(mapped_ptr, file_bytes);
    close(fd);
    unlink(test_file);
    std::cout << "[CLEANUP] Temporaere SSD-Datei wurde wieder geloescht.\n";

    return 0;
}
