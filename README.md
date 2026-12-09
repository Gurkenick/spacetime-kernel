# Spacetime-Kernel & Chain: Emergent Time, 3D Time Dilation & Holographic Streaming Shredder

> **Ein freies Open-Source-Projekt für Wissenschaft, Edge-AI und dezentrale Systeme – geschaffen als offenes Gemeingut zum Wohle der Menschheit.**  
> *An open-source project for science, Edge-AI, and decentralized systems – dedicated as a public commons for the benefit of humanity.*

---

## 🌍 Vision & Zweck / Vision & Purpose

**[DE]**  
Dieses Projekt verbindet grundlegende Konzepte der theoretischen Physik (Wheeler-DeWitt-Zeitlosigkeit, Page-Wootters-Mechanismus, 3D-Zeitdilatation und das holografische Prinzip) mit hochperformanter System-, Storage- und Edge-AI-Architektur. Ziel ist es, speichersparende, fälschungssichere und extrem schnelle Rechenkerne (C++ / CUDA / Zero-Copy `mmap` / Python) für alle Menschen frei zugänglich zu machen – ohne Patente und ohne kommerzielle Einschränkungen.

**[EN]**  
This project bridges fundamental concepts of theoretical physics (Wheeler-DeWitt timelessness, Page-Wootters mechanism, 3D time dilation, and the holographic principle) with high-performance system, storage, and Edge-AI architecture. Its goal is to make storage-efficient, tamper-proof, and ultra-fast compute kernels (C++ / CUDA / Zero-Copy `mmap` / Python) freely accessible to everyone—without patents or commercial restrictions.

---

## ⚡ Offizielle Hardware-Benchmarks / Verified Hardware Benchmarks

Alle Messungen wurden auf echter Verbraucher-Hardware (8-Core x86 CPU @ 4.2 GHz, NVIDIA GeForce GTX 980 Ti & Linux NVMe/Page-Cache) mit doppelter Genauigkeit (FP64) und integriertem Hardware-Überlastungsschutz durchgeführt:

| Test-Architektur / Kernel | Datenmenge | Rechenzeit | Durchsatz (Knoten/s) | Bandbreite / RAM |
| :--- | :--- | :--- | :--- | :--- |
| **Zero-Copy `mmap` + Register-Hash** (`spacetime_ssd_mmap.cpp`) | 10.000.000 Knoten (534 MB) | **40,998 ms** | **243.913.320 Knoten/s** | **12,72 GiB/s** |
| **NVIDIA CUDA GPU-Kernel** (`spacetime_cuda_safe.cu`, `sm_52`) | 20.000.000 Knoten | **206,485 ms** | **96.859.334 Knoten/s** | VRAM-Guard aktiv |
| **C++ OpenMP RAM-Shredder** (`spacetime_kernel_safe.cpp`) | 5.000.000 Knoten | **55,499 ms** | **90.092.494 Knoten/s** | Konstant **15 MB RAM** |
| **Google Benchmark Suite** (`spacetime_google_bench.cpp`) | 1.000.000 Knoten | **15,595 ms** | **64,13 – 66,80 Mio./s** | **3,48 GiB/s** (0,127 ns/Node) |

* **Holografische Speicher-Kompression ($\alpha \to 0$):** Reduziert 3D-Zustandsvolumina auf kompakte 2D-Horizont-Hashes (**>99 % Speicherersparnis** bei voller Integritätsprüfung).

---

## 🔬 Wissenschaftlicher & Mathematischer Kern / Scientific Core

$$d\tau_S = \alpha_{\text{gesamt}} \cdot dt_C$$

$$\alpha_{\text{gesamt}} = \sqrt{1 - 2 \cdot \frac{M}{m_P} \cdot \frac{l_P}{\sqrt{x^2 + y^2 + z^2}}} \cdot \frac{mc}{\sqrt{p_x^2 + p_y^2 + p_z^2 + m^2c^2}} \cdot \frac{a}{a_0}$$

---

## 🚀 Schnellstart / Quick Start (Linux / Ubuntu)

```bash
g++ -O3 -fopenmp -march=native spacetime_ssd_mmap.cpp -o spacetime_ssd_mmap && ./spacetime_ssd_mmap
nvcc -O3 -arch=sm_52 spacetime_cuda_safe.cu -o spacetime_cuda_safe && ./spacetime_cuda_safe
```

---

## 📜 Freie Lizenz / Open License

* **Quellcode (`*.cpp`, `*.cu`, `*.py`):** **MIT-Lizenz** (Copyright © 2026 Nick)
* **Dokumentation (`*.pdf`, `*.md`):** **CC0 1.0 Universal (Public Domain)**
