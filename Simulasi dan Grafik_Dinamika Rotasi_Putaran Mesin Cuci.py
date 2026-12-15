""" 
SIMULASI DINAMIKA ROTASI TABUNG MESIN CUCI - REVISI

Satu berkas dibuat untuk tiap massa referensi (3, 5, atau 7 kg), tetapi
setiap GUI menampilkan perbandingan ketiga massa secara terkontrol.

Model mengikuti persamaan pada paper:
    omega = 2*pi*N/60
    I_total = (m_tabung + m_beban)*r**2
    a_s = omega**2*r
    G = a_s/g
    F_s = m_beban*a_s
    F_unb = m_beban*omega**2*e
    E_k = 0.5*I_total*omega**2
    omega(t) = (tau_m/b)*(1 - exp(-b*t/I_total))
    tau_c = I_total/b

Input r dan e pada GUI menggunakan cm sesuai Tabel I pada draft paper,
kemudian dikonversi ke meter (SI) oleh program.

Dependensi:
    pip install numpy matplotlib

GNUplot:
    Instal GNUplot dan tambahkan gnuplot.exe ke PATH, atau pilih lokasi
    gnuplot.exe melalui kolom Lokasi GNUplot pada GUI. Program tetap dapat
    digunakan dengan Matplotlib ketika GNUplot belum tersedia.

Jalankan:
    python simulasi_mesin_cuci_3kg_revisi.py
"""

from __future__ import annotations

import csv
import math
import os
import shutil
import subprocess
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, Iterable, List, Optional

import numpy as np
import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk


# -----------------------------------------------------------------------------
# KONSTANTA MODEL
# -----------------------------------------------------------------------------
MASSA_REFERENSI_KG = 3.0  # versi file: 3, 5, atau 7 kg
VARIASI_MASSA_KG = (3.0, 5.0, 7.0)
RPM_UJI = np.array([400.0, 800.0, 1200.0], dtype=float)
RPM_KONTINU = np.linspace(0.0, 1200.0, 121)  # 121 titik, interval 10 RPM
VARIASI_JARI_JARI_M = (0.20, 0.25, 0.30)
G = 9.81

# Parameter awal representatif/asumsi model; dapat diubah dari GUI.
DEFAULT_RADIUS_CM = 25.0
DEFAULT_DRUM_MASS_KG = 4.0
DEFAULT_ECCENTRICITY_CM = 1.0
DEFAULT_B = 0.05  # N.m.s/rad
# Dipilih agar omega tunak awal = 1200 RPM (tau_m / b).
DEFAULT_TAU_M = DEFAULT_B * (2.0 * math.pi * 1200.0 / 60.0)
# Garis referensi ilustratif, bukan standar keselamatan universal.
DEFAULT_FUNB_REFERENCE_N = 100.0

MASS_COLORS = {
    3.0: "#1f77b4",
    5.0: "#ff7f0e",
    7.0: "#2ca02c",
}
RADIUS_COLORS = {
    0.20: "#9467bd",
    0.25: "#d62728",
    0.30: "#17becf",
}


# -----------------------------------------------------------------------------
# FUNGSI PERHITUNGAN
# -----------------------------------------------------------------------------
def hitung_besaran_rotasi(
    rpm_values: Iterable[float],
    radius_m: float,
    massa_tabung_kg: float,
    massa_pakaian_kg: float,
    eksentrisitas_m: float,
) -> Dict[str, np.ndarray | float]:
    """Menghitung besaran dinamika rotasi untuk satu massa pakaian."""
    rpm = np.asarray(rpm_values, dtype=float)
    omega = 2.0 * np.pi * rpm / 60.0
    momen_inersia = (massa_tabung_kg + massa_pakaian_kg) * radius_m**2
    percepatan_sentripetal = omega**2 * radius_m
    g_factor = percepatan_sentripetal / G
    gaya_efektif = massa_pakaian_kg * percepatan_sentripetal
    gaya_unbalance = massa_pakaian_kg * omega**2 * eksentrisitas_m
    energi_rotasi = 0.5 * momen_inersia * omega**2

    return {
        "rpm": rpm,
        "omega": omega,
        "I_total": float(momen_inersia),
        "as": percepatan_sentripetal,
        "G": g_factor,
        "Fs": gaya_efektif,
        "Funb": gaya_unbalance,
        "Ek": energi_rotasi,
    }


def hitung_respons_transien(
    massa_pakaian_kg: float,
    massa_tabung_kg: float,
    radius_m: float,
    tau_motor_nm: float,
    redaman_b: float,
    waktu_s: np.ndarray,
) -> Dict[str, np.ndarray | float]:
    """Respons kecepatan sudut untuk torsi motor konstan dan b > 0."""
    i_total = (massa_tabung_kg + massa_pakaian_kg) * radius_m**2
    tau_c = i_total / redaman_b
    omega_tunak = tau_motor_nm / redaman_b
    omega_t = omega_tunak * (1.0 - np.exp(-waktu_s / tau_c))
    return {
        "I_total": float(i_total),
        "tau_c": float(tau_c),
        "omega_tunak": float(omega_tunak),
        "omega": omega_t,
    }


def bangun_data_simulasi(
    radius_cm: float,
    massa_tabung_kg: float,
    eksentrisitas_cm: float,
    tau_motor_nm: float,
    redaman_b: float,
) -> Dict[str, object]:
    """Membangun seluruh data kontinu, titik uji, variasi radius, dan transien."""
    radius_m = radius_cm / 100.0
    eksentrisitas_m = eksentrisitas_cm / 100.0

    steady = {}
    for massa in VARIASI_MASSA_KG:
        steady[massa] = hitung_besaran_rotasi(
            RPM_KONTINU, radius_m, massa_tabung_kg, massa, eksentrisitas_m
        )

    radius_data = {}
    omega_fine = 2.0 * np.pi * RPM_KONTINU / 60.0
    for radius_variasi in VARIASI_JARI_JARI_M:
        acc = omega_fine**2 * radius_variasi
        radius_data[radius_variasi] = {"as": acc, "G": acc / G}

    tau_c_values = {
        massa: ((massa_tabung_kg + massa) * radius_m**2) / redaman_b
        for massa in VARIASI_MASSA_KG
    }
    # Lima konstanta waktu untuk massa terbesar membuat seluruh kurva mendekati
    # kondisi tunak tanpa memotong bagian respons awal.
    waktu_akhir = 5.0 * max(tau_c_values.values())
    waktu = np.linspace(0.0, waktu_akhir, 301)
    transient = {}
    for massa in VARIASI_MASSA_KG:
        transient[massa] = hitung_respons_transien(
            massa, massa_tabung_kg, radius_m, tau_motor_nm, redaman_b, waktu
        )

    return {
        "radius_cm": radius_cm,
        "radius_m": radius_m,
        "massa_tabung_kg": massa_tabung_kg,
        "eksentrisitas_cm": eksentrisitas_cm,
        "eksentrisitas_m": eksentrisitas_m,
        "tau_motor_nm": tau_motor_nm,
        "redaman_b": redaman_b,
        "rpm_kontinu": RPM_KONTINU.copy(),
        "rpm_uji": RPM_UJI.copy(),
        "steady": steady,
        "radius_data": radius_data,
        "waktu": waktu,
        "transient": transient,
    }


# -----------------------------------------------------------------------------
# EKSPOR CSV DAN PEMBANGKIT SKRIP GNUplot
# -----------------------------------------------------------------------------
def _kolom_kurva(data: Dict[str, object]) -> tuple[List[str], List[np.ndarray]]:
    """Susunan kolom tetap yang dipakai CSV dan skrip GNUplot."""
    headers = ["RPM"]
    columns = [np.asarray(data["rpm_kontinu"], dtype=float)]

    for metric, prefix in (("Fs", "Fs"), ("Ek", "Ek"), ("Funb", "Funb")):
        for massa in VARIASI_MASSA_KG:
            headers.append(f"{prefix}_{int(massa)}kg")
            columns.append(np.asarray(data["steady"][massa][metric], dtype=float))

    for radius in VARIASI_JARI_JARI_M:
        headers.append(f"as_r{int(radius * 100):03d}m")
        columns.append(np.asarray(data["radius_data"][radius]["as"], dtype=float))
    for radius in VARIASI_JARI_JARI_M:
        headers.append(f"G_r{int(radius * 100):03d}m")
        columns.append(np.asarray(data["radius_data"][radius]["G"], dtype=float))
    return headers, columns


def tulis_csv_simulasi(folder: Path, data: Dict[str, object]) -> List[Path]:
    """Menulis data kurva kontinu, titik uji, dan respons transien."""
    folder.mkdir(parents=True, exist_ok=True)
    headers, columns = _kolom_kurva(data)
    paths: List[Path] = []

    for filename, indices in (
        ("kurva_parameter_kontinu.csv", range(len(data["rpm_kontinu"]))),
        ("titik_uji_400_800_1200rpm.csv", [
            int(np.argmin(np.abs(data["rpm_kontinu"] - rpm))) for rpm in RPM_UJI
        ]),
    ):
        path = folder / filename
        with path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerow(headers)
            for index in indices:
                writer.writerow([float(column[index]) for column in columns])
        paths.append(path)

    transient_path = folder / "respons_transien_omega.csv"
    with transient_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["waktu_s"] + [f"omega_{int(m)}kg_rad_s" for m in VARIASI_MASSA_KG])
        for index, waktu in enumerate(data["waktu"]):
            writer.writerow(
                [float(waktu)]
                + [float(data["transient"][massa]["omega"][index]) for massa in VARIASI_MASSA_KG]
            )
    paths.append(transient_path)

    ringkasan_path = folder / "ringkasan_titik_uji.csv"
    with ringkasan_path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow([
            "massa_pakaian_kg", "RPM", "omega_rad_s", "I_total_kg_m2",
            "as_m_s2", "G_factor", "Fs_N", "Ek_J", "Funb_N"
        ])
        for massa in VARIASI_MASSA_KG:
            result = hitung_besaran_rotasi(
                RPM_UJI, data["radius_m"], data["massa_tabung_kg"], massa,
                data["eksentrisitas_m"]
            )
            for i in range(len(RPM_UJI)):
                writer.writerow([
                    massa, float(RPM_UJI[i]), float(result["omega"][i]),
                    float(result["I_total"]), float(result["as"][i]),
                    float(result["G"][i]), float(result["Fs"][i]),
                    float(result["Ek"][i]), float(result["Funb"][i]),
                ])
    paths.append(ringkasan_path)
    return paths


def _plot_gnuplot_metric(
    csv_curve: str,
    csv_points: str,
    columns: List[int],
    y_label: str,
    title: str,
    colors: Dict[float, str],
    threshold: Optional[float] = None,
) -> str:
    """Membuat plot kurva dan marker titik uji tanpa label angka."""
    parts: List[str] = []
    for massa, column in zip(VARIASI_MASSA_KG, columns):
        color = colors[massa]
        parts.append(
            f'"{csv_curve}" every ::1 using 1:{column} with lines lw 2.4 '
            f'lc rgb "{color}" title "{int(massa)} kg"'
        )
        parts.append(
            f'"{csv_points}" every ::1 using 1:{column} with points pt 7 ps 0.9 '
            f'lc rgb "{color}" notitle'
        )

    if threshold is not None:
        parts.append('NaN with lines dt 2 lw 1.6 lc rgb "#555555" title "Garis referensi"')
    command = "plot " + (", " + chr(92) + "\n     ").join(parts)
    return command


def buat_skrip_gnuplot(
    folder: Path,
    data: Dict[str, object],
    funb_reference_n: float,
) -> Path:
    """Membuat file .gnuplot yang menghasilkan lima grafik PNG."""
    fs_cols = [2, 3, 4]
    ek_cols = [5, 6, 7]
    funb_cols = [8, 9, 10]
    as_cols = [11, 12, 13]

    as_max = max(float(np.max(data["radius_data"][r]["as"])) for r in VARIASI_JARI_JARI_M) * 1.08
    g_max = as_max / G
    omega_ss = data["tau_motor_nm"] / data["redaman_b"]

    radius_parts = []
    for radius, column in zip(VARIASI_JARI_JARI_M, as_cols):
        color = RADIUS_COLORS[radius]
        radius_parts.append(
            f'"kurva_parameter_kontinu.csv" every ::1 using 1:{column} '
            f'with lines lw 2.4 lc rgb "{color}" title "r = {radius:.2f} m"'
        )
        radius_parts.append(
            f'"titik_uji_400_800_1200rpm.csv" every ::1 using 1:{column} '
            f'with points pt 7 ps 0.8 lc rgb "{color}" notitle'
        )
    radius_plot = "plot " + ", \\\n     ".join(radius_parts)

    transient_parts = [
        '"respons_transien_omega.csv" every ::1 using 1:2 with lines lw 2.4 lc rgb "#1f77b4" title "3 kg"',
        '"respons_transien_omega.csv" every ::1 using 1:3 with lines lw 2.4 lc rgb "#ff7f0e" title "5 kg"',
        '"respons_transien_omega.csv" every ::1 using 1:4 with lines lw 2.4 lc rgb "#2ca02c" title "7 kg"',
    ]
    transient_plot = "plot " + ", \\\n     ".join(transient_parts)

    lines = [
        "# Dibangkitkan oleh program Python simulasi dinamika rotasi mesin cuci.",
        'set datafile separator ","',
        'set terminal pngcairo size 1500,900 enhanced font "Arial,10"',
        "set grid back lc rgb '#d9d9d9' lw 1",
        "set border linewidth 1.2",
        "set key outside right center",
        "set xrange [0:1200]",
        'set xlabel "Kecepatan putaran (RPM)"',
        "set xtics (0, 400, 800, 1200)",
        "set tics out",
        "",
        'set output "01_gaya_sentrifugal_Fs.png"',
        'set title "Gaya sentrifugal efektif terhadap RPM - perbandingan massa"',
        'set ylabel "Gaya efektif Fs (N)"',
        _plot_gnuplot_metric("kurva_parameter_kontinu.csv", "titik_uji_400_800_1200rpm.csv", fs_cols, "Gaya (N)", "Fs", MASS_COLORS),
        "unset output",
        "",
        'set output "02_energi_kinetik_rotasi_Ek.png"',
        'set title "Energi kinetik rotasi terhadap RPM - perbandingan massa"',
        'set ylabel "Energi kinetik rotasi Ek (J)"',
        _plot_gnuplot_metric("kurva_parameter_kontinu.csv", "titik_uji_400_800_1200rpm.csv", ek_cols, "Energi (J)", "Ek", MASS_COLORS),
        "unset output",
        "",
        'set output "03_gaya_unbalance_Funb.png"',
        'set title "Gaya akibat unbalance terhadap RPM - perbandingan massa"',
        'set ylabel "Gaya unbalance Funb (N)"',
        f'set arrow 1 from graph 0, first {funb_reference_n:.10g} to graph 1, first {funb_reference_n:.10g} nohead dt 2 lw 1.8 lc rgb "#555555"',
        _plot_gnuplot_metric("kurva_parameter_kontinu.csv", "titik_uji_400_800_1200rpm.csv", funb_cols, "Gaya (N)", "Funb", MASS_COLORS, funb_reference_n),
        "unset arrow 1",
        "unset output",
        "",
        'set output "04_percepatan_sentripetal_dan_G.png"',
        'set title "Percepatan sentripetal dan Faktor-G terhadap RPM"',
        'set ylabel "Percepatan sentripetal as (m/s^2)"',
        'set y2label "Faktor-G = as/g"',
        "set y2tics auto",
        f"set yrange [0:{as_max:.10g}]",
        f"set y2range [0:{g_max:.10g}]",
        f'set arrow 2 from graph 0, first {G} to graph 1, first {G} nohead dt 2 lw 1.8 lc rgb "#555555"',
        radius_plot,
        "unset arrow 2",
        "unset y2tics",
        "unset y2label",
        "set autoscale y",
        "set autoscale y2",
        "unset output",
        "",
        "set autoscale x",
        "set xtics auto",
        'set output "05_respons_transien_omega.png"',
        'set title "Respons transien kecepatan sudut untuk variasi massa"',
        'set xlabel "Waktu t (s)"',
        'set ylabel "Kecepatan sudut omega (rad/s)"',
        'set key outside right center',
        f'set arrow 3 from graph 0, first {omega_ss:.10g} to graph 1, first {omega_ss:.10g} nohead dt 2 lw 1.8 lc rgb "#555555"',
        transient_plot,
        "unset arrow 3",
        "unset output",
        "",
        "# Tampilkan grafik interaktif pada aplikasi GNUplot (jendela terpisah).",
        'set terminal windows 0 title "Simulasi Dinamika Rotasi - Grafik Perbandingan"',
        "set output",
        "set grid back lc rgb '#d9d9d9' lw 1",
        "set border linewidth 1.2",
        "set key outside right center",
        "set xrange [0:1200]",
        'set xlabel "Kecepatan putaran (RPM)"',
        "set xtics (0, 400, 800, 1200)",
        "set multiplot layout 2,2 title 'Perbandingan massa 3, 5, 7 kg dan variasi jari-jari tabung'",
        'set title "Gaya sentrifugal efektif"',
        'set ylabel "Gaya efektif Fs (N)"',
        _plot_gnuplot_metric("kurva_parameter_kontinu.csv", "titik_uji_400_800_1200rpm.csv", fs_cols, "Gaya (N)", "Fs", MASS_COLORS),
        'set title "Energi kinetik rotasi"',
        'set ylabel "Energi kinetik Ek (J)"',
        _plot_gnuplot_metric("kurva_parameter_kontinu.csv", "titik_uji_400_800_1200rpm.csv", ek_cols, "Energi (J)", "Ek", MASS_COLORS),
        'set title "Gaya akibat unbalance"',
        'set ylabel "Gaya unbalance Funb (N)"',
        f'set arrow 1 from graph 0, first {funb_reference_n:.10g} to graph 1, first {funb_reference_n:.10g} nohead dt 2 lw 1.8 lc rgb "#555555"',
        _plot_gnuplot_metric("kurva_parameter_kontinu.csv", "titik_uji_400_800_1200rpm.csv", funb_cols, "Gaya (N)", "Funb", MASS_COLORS, funb_reference_n),
        "unset arrow 1",
        'set title "Percepatan sentripetal dan Faktor-G"',
        'set ylabel "Percepatan sentripetal as (m/s^2)"',
        "set y2tics auto",
        f"set yrange [0:{as_max:.10g}]",
        f"set y2range [0:{g_max:.10g}]",
        f'set arrow 2 from graph 0, first {G} to graph 1, first {G} nohead dt 2 lw 1.8 lc rgb "#555555"',
        radius_plot,
        "unset arrow 2",
        "unset y2tics",
        "unset multiplot",
        "",
        'set terminal windows 1 title "Simulasi Dinamika Rotasi - Respons Transien"',
        "set autoscale x",
        "set autoscale y",
        'set title "Respons transien kecepatan sudut untuk variasi massa"',
        'set xlabel "Waktu t (s)"',
        'set ylabel "Kecepatan sudut omega (rad/s)"',
        "set key outside right center",
        f'set arrow 3 from graph 0, first {omega_ss:.10g} to graph 1, first {omega_ss:.10g} nohead dt 2 lw 1.8 lc rgb "#555555"',
        transient_plot,
        "unset arrow 3",
        "",
    ]
    script_path = folder / "plot_simulasi.gnuplot"
    script_path.write_text("\n".join(lines), encoding="utf-8")
    return script_path


def cari_gnuplot() -> str:
    """Mencari executable GNUplot dari PATH, ENV, atau lokasi Windows umum."""
    env_path = os.environ.get("GNUPLOT_PATH", "").strip().strip('"')
    if env_path and Path(env_path).is_file():
        return env_path
    if env_path:
        found = shutil.which(env_path)
        if found:
            return found

    found = shutil.which("gnuplot")
    if found:
        return found

    if os.name == "nt":
        candidates = [
            r"C:\Program Files\gnuplot\bin\wgnuplot.exe",
            r"C:\Program Files\gnuplot\bin\gnuplot.exe",
            r"C:\Program Files (x86)\gnuplot\bin\wgnuplot.exe",
            r"C:\Program Files (x86)\gnuplot\bin\gnuplot.exe",
        ]
        for candidate in candidates:
            if Path(candidate).is_file():
                return candidate
    return ""


# -----------------------------------------------------------------------------
# GUI TKINTER + MATPLOTLIB + GNUplot
# -----------------------------------------------------------------------------
class WashingMachineApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(
            f"Simulasi Dinamika Rotasi Mesin Cuci - Perbandingan 3, 5, 7 kg | File referensi {MASSA_REFERENSI_KG:g} kg"
        )
        self.root.geometry("1420x980")
        self.root.minsize(1120, 820)
        self.data: Optional[Dict[str, object]] = None
        self.gnuplot_var = tk.StringVar(value=cari_gnuplot())
        self._build_ui()
        self.run_simulation()
        # Buka GNUplot otomatis setelah GUI Python tampil.
        self.root.after(1200, self._auto_launch_gnuplot)

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=10)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 8))
        ttk.Label(
            header,
            text="SIMULASI DINAMIKA ROTASI TABUNG MESIN CUCI",
            font=("Segoe UI", 16, "bold"),
        ).pack(anchor="w")
        ttk.Label(
            header,
            text=(
                f"Perbandingan massa pakaian 3, 5, dan 7 kg | versi file referensi {MASSA_REFERENSI_KG:g} kg "
                "| kurva kontinu 0-1200 RPM"
            ),
            font=("Segoe UI", 10),
        ).pack(anchor="w", pady=(2, 0))

        controls = ttk.LabelFrame(outer, text="Parameter model (r dan e diinput dalam cm sesuai Tabel I paper)", padding=9)
        controls.pack(fill="x", pady=(0, 8))
        self.radius_var = tk.StringVar(value=str(DEFAULT_RADIUS_CM))
        self.drum_mass_var = tk.StringVar(value=str(DEFAULT_DRUM_MASS_KG))
        self.ecc_var = tk.StringVar(value=str(DEFAULT_ECCENTRICITY_CM))
        self.torque_var = tk.StringVar(value=f"{DEFAULT_TAU_M:.6f}")
        self.damping_var = tk.StringVar(value=str(DEFAULT_B))
        self.funb_limit_var = tk.StringVar(value=str(DEFAULT_FUNB_REFERENCE_N))

        self._add_entry(controls, "Jari-jari tabung r (cm)", self.radius_var, 0, 0)
        self._add_entry(controls, "Massa tabung kosong mt (kg)", self.drum_mass_var, 1, 0)
        self._add_entry(controls, "Eksentrisitas e (cm)", self.ecc_var, 2, 0)
        self._add_entry(controls, "Torsi motor tau_m (N.m)", self.torque_var, 0, 1)
        self._add_entry(controls, "Redaman b (N.m.s/rad)", self.damping_var, 1, 1)
        self._add_entry(controls, "Garis referensi Funb (N)", self.funb_limit_var, 2, 1)

        button_frame = ttk.Frame(controls)
        button_frame.grid(row=0, column=3, rowspan=2, sticky="nsew", padx=(14, 2))
        ttk.Button(button_frame, text="Jalankan simulasi", command=self.run_simulation).pack(fill="x", pady=2)
        ttk.Button(button_frame, text="Simpan data CSV", command=self.save_csv).pack(fill="x", pady=2)
        ttk.Button(button_frame, text="Simpan grafik Matplotlib", command=self.save_matplotlib_plots).pack(fill="x", pady=2)
        ttk.Button(button_frame, text="Ekspor & jalankan GNUplot", command=self.run_gnuplot).pack(fill="x", pady=2)

        gnuplot_frame = ttk.Frame(outer)
        gnuplot_frame.pack(fill="x", pady=(0, 8))
        ttk.Label(gnuplot_frame, text="Lokasi GNUplot:").pack(side="left")
        ttk.Entry(gnuplot_frame, textvariable=self.gnuplot_var).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(gnuplot_frame, text="Browse...", command=self.browse_gnuplot).pack(side="left")

        note_text = (
            "Catatan: nilai awal adalah parameter representatif/asumsi model, bukan data pengukuran unit tertentu. "
            "Garis Funb adalah referensi ilustratif yang dapat diubah, bukan batas aman universal. "
            "Funb merupakan gaya model; ambang keselamatan getaran aktual harus mengacu pada spesifikasi sensor/OOB "
            "atau hasil pengujian sistem. Fs juga bukan pengukuran langsung volume air yang keluar dari kain."
        )
        ttk.Label(outer, text=note_text, wraplength=1350, foreground="#555555").pack(anchor="w", pady=(0, 8))

        self.notebook = ttk.Notebook(outer)
        self.notebook.pack(fill="both", expand=True)
        self._build_steady_tab()
        self._build_transient_tab()
        self._build_table_tab()

    @staticmethod
    def _add_entry(parent, label: str, variable: tk.StringVar, column: int, row: int) -> None:
        cell = ttk.Frame(parent)
        cell.grid(row=row, column=column, sticky="w", padx=5, pady=3)
        ttk.Label(cell, text=label).pack(anchor="w")
        ttk.Entry(cell, textvariable=variable, width=19).pack(anchor="w", pady=(2, 0))

    def _build_steady_tab(self) -> None:
        tab = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(tab, text="Perbandingan kuasi-tunak")
        self.figure_steady = Figure(figsize=(13.0, 7.5), dpi=90)
        self.axes = self.figure_steady.subplots(2, 2)
        self.canvas_steady = FigureCanvasTkAgg(self.figure_steady, master=tab)
        self.canvas_steady.get_tk_widget().pack(fill="both", expand=True)
        toolbar = ttk.Frame(tab)
        toolbar.pack(fill="x")
        NavigationToolbar2Tk(self.canvas_steady, toolbar).update()

    def _build_transient_tab(self) -> None:
        tab = ttk.Frame(self.notebook, padding=6)
        self.notebook.add(tab, text="Respons transien")
        self.figure_transient = Figure(figsize=(12.5, 6.4), dpi=95)
        self.ax_transient = self.figure_transient.add_subplot(111)
        self.canvas_transient = FigureCanvasTkAgg(self.figure_transient, master=tab)
        self.canvas_transient.get_tk_widget().pack(fill="both", expand=True)
        toolbar = ttk.Frame(tab)
        toolbar.pack(fill="x")
        NavigationToolbar2Tk(self.canvas_transient, toolbar).update()
        self.transient_summary = ttk.Label(tab, text="", foreground="#444444")
        self.transient_summary.pack(anchor="w", padx=6, pady=(5, 2))

    def _build_table_tab(self) -> None:
        tab = ttk.Frame(self.notebook, padding=8)
        self.notebook.add(tab, text="Tabel titik uji")
        columns = ("mass", "rpm", "omega", "inertia", "acc", "gforce", "fs", "ek", "funb")
        self.table = ttk.Treeview(tab, columns=columns, show="headings", height=12)
        headings = {
            "mass": "Massa (kg)", "rpm": "RPM", "omega": "omega (rad/s)",
            "inertia": "I_total (kg.m2)", "acc": "as (m/s2)", "gforce": "Faktor-G",
            "fs": "Fs (N)", "ek": "Ek (J)", "funb": "Funb (N)",
        }
        widths = {
            "mass": 105, "rpm": 95, "omega": 130, "inertia": 135,
            "acc": 130, "gforce": 110, "fs": 130, "ek": 140, "funb": 130,
        }
        for column in columns:
            self.table.heading(column, text=headings[column])
            self.table.column(column, width=widths[column], anchor="center")
        yscroll = ttk.Scrollbar(tab, orient="vertical", command=self.table.yview)
        xscroll = ttk.Scrollbar(tab, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        xscroll.grid(row=1, column=0, sticky="ew")
        tab.rowconfigure(0, weight=1)
        tab.columnconfigure(0, weight=1)
        ttk.Label(
            tab,
            text="Tabel menampilkan seluruh kombinasi massa 3, 5, 7 kg pada RPM uji 400, 800, dan 1200.",
            foreground="#555555",
        ).grid(row=2, column=0, sticky="w", pady=(8, 0))

    def run_simulation(self) -> None:
        try:
            radius_cm = float(self.radius_var.get())
            drum_mass = float(self.drum_mass_var.get())
            eccentricity_cm = float(self.ecc_var.get())
            torque = float(self.torque_var.get())
            damping = float(self.damping_var.get())
            funb_reference = float(self.funb_limit_var.get())

            if radius_cm <= 0:
                raise ValueError("Jari-jari tabung harus lebih besar dari 0 cm.")
            if drum_mass < 0 or eccentricity_cm < 0:
                raise ValueError("Massa tabung dan eksentrisitas tidak boleh negatif.")
            if torque <= 0:
                raise ValueError("Torsi motor tau_m harus lebih besar dari 0 N.m.")
            if damping <= 0:
                raise ValueError("Koefisien redaman b harus lebih besar dari 0 agar tau_c = I_total/b terdefinisi.")
            if funb_reference < 0:
                raise ValueError("Garis referensi Funb tidak boleh negatif.")

            self.data = bangun_data_simulasi(radius_cm, drum_mass, eccentricity_cm, torque, damping)
            self._draw_steady_graphs(funb_reference)
            self._draw_transient_graph()
            self._fill_table()
        except ValueError as exc:
            messagebox.showerror("Input tidak valid", str(exc))

    @staticmethod
    def _annotate_test_points(ax, x_values: np.ndarray, y_values: np.ndarray, color: str, series_index: int) -> None:
        for x, y in zip(x_values, y_values):
            # Marker titik uji tetap ditampilkan tanpa angka label.
            ax.scatter([x], [y], color=color, s=23, zorder=4, edgecolors="white", linewidths=0.45)

    def _draw_steady_graphs(self, funb_reference: float) -> None:
        assert self.data is not None
        rpm = self.data["rpm_kontinu"]
        rpm_test = self.data["rpm_uji"]
        ax_fs, ax_ek, ax_funb, ax_acc = self.axes.flat

        plot_specs = [
            (ax_fs, "Fs", "Gaya sentrifugal efektif", "Gaya efektif Fs (N)"),
            (ax_ek, "Ek", "Energi kinetik rotasi", "Energi kinetik Ek (J)"),
            (ax_funb, "Funb", "Gaya akibat unbalance", "Gaya unbalance Funb (N)"),
        ]
        for ax, metric, title, ylabel in plot_specs:
            ax.clear()
            for index, massa in enumerate(VARIASI_MASSA_KG):
                values = self.data["steady"][massa][metric]
                width = 2.7 if massa == MASSA_REFERENSI_KG else 1.9
                ax.plot(
                    rpm, values, color=MASS_COLORS[massa], linewidth=width,
                    label=f"{int(massa)} kg" + (" (referensi file)" if massa == MASSA_REFERENSI_KG else ""),
                )
                sampled = np.interp(rpm_test, rpm, values)
                self._annotate_test_points(ax, rpm_test, sampled, MASS_COLORS[massa], index)
            if metric == "Funb":
                ax.axhline(
                    funb_reference, color="#555555", linestyle="--", linewidth=1.5,
                    label=f"Garis referensi = {funb_reference:g} N",
                )
            ax.set_title(title, fontsize=10, fontweight="bold")
            ax.set_xlabel("Kecepatan putaran (RPM)")
            ax.set_ylabel(ylabel)
            ax.set_xlim(0, 1200)
            ax.set_xticks([0, 400, 800, 1200])
            ax.grid(True, alpha=0.28)
            ax.legend(fontsize=7.5, loc="best")

        # Grafik percepatan sentripetal dengan sumbu sekunder Faktor-G.
        ax_acc.clear()
        for index, radius in enumerate(VARIASI_JARI_JARI_M):
            values = self.data["radius_data"][radius]["as"]
            ax_acc.plot(
                rpm, values, color=RADIUS_COLORS[radius], linewidth=2.1,
                label=f"r = {radius:.2f} m",
            )
            sampled = np.interp(rpm_test, rpm, values)
            self._annotate_test_points(ax_acc, rpm_test, sampled, RADIUS_COLORS[radius], index)
        ax_acc.axhline(G, color="#555555", linestyle="--", linewidth=1.5, label="as = g = 9,81 m/s2 (G = 1)")
        ax_acc.set_title("Percepatan sentripetal dan Faktor-G", fontsize=10, fontweight="bold")
        ax_acc.set_xlabel("Kecepatan putaran (RPM)")
        ax_acc.set_ylabel("Percepatan sentripetal as (m/s2)")
        ax_acc.set_xlim(0, 1200)
        ax_acc.set_xticks([0, 400, 800, 1200])
        ax_acc.grid(True, alpha=0.28)
        ax_acc.legend(fontsize=7.3, loc="best")
        if getattr(self, "ax_g", None) is None:
            self.ax_g = ax_acc.twinx()
        else:
            self.ax_g.clear()
        y_min, y_max = ax_acc.get_ylim()
        self.ax_g.set_ylim(y_min / G, y_max / G)
        self.ax_g.set_ylabel("Faktor-G = as/g", rotation=270, labelpad=14)
        self.ax_g.yaxis.set_label_position("right")
        self.ax_g.yaxis.tick_right()
        ax_acc.yaxis.set_label_position("left")
        ax_acc.yaxis.tick_left()
        # Axes kembar berbagi sumbu-X; tetapkan ticks setelah ax_g.clear().
        ax_acc.set_xticks([0, 400, 800, 1200])
        self.ax_g.axhline(1.0, color="#555555", linestyle=":", linewidth=0.8, alpha=0.6)

        self.figure_steady.suptitle(
            "Perbandingan massa 3, 5, 7 kg dan variasi jari-jari tabung",
            fontsize=12, fontweight="bold",
        )
        self.figure_steady.tight_layout(pad=3.0, h_pad=3.0, w_pad=3.0, rect=(0, 0, 1, 0.95))
        self.canvas_steady.draw()

    def _draw_transient_graph(self) -> None:
        assert self.data is not None
        ax = self.ax_transient
        ax.clear()
        waktu = self.data["waktu"]
        for massa in VARIASI_MASSA_KG:
            result = self.data["transient"][massa]
            label = f"{int(massa)} kg (tau_c = {result['tau_c']:.2f} s)"
            width = 2.7 if massa == MASSA_REFERENSI_KG else 2.0
            ax.plot(waktu, result["omega"], color=MASS_COLORS[massa], linewidth=width, label=label)
        omega_tunak = self.data["tau_motor_nm"] / self.data["redaman_b"]
        ax.axhline(omega_tunak, color="#555555", linestyle="--", linewidth=1.5,
                   label=f"Kecepatan sudut tunak = {omega_tunak:.2f} rad/s")
        ax.set_title("Respons transien kecepatan sudut untuk variasi massa pakaian", fontweight="bold")
        ax.set_xlabel("Waktu t (s)")
        ax.set_ylabel("Kecepatan sudut omega(t) (rad/s)")
        ax.grid(True, alpha=0.3)
        ax.legend(loc="best")
        self.figure_transient.tight_layout(pad=2.5)
        self.canvas_transient.draw()

        summary = [
            f"tau_m = {self.data['tau_motor_nm']:.4g} N.m",
            f"b = {self.data['redaman_b']:.4g} N.m.s/rad",
            f"omega_tunak = tau_m/b = {omega_tunak:.3f} rad/s",
            "|",
        ]
        for massa in VARIASI_MASSA_KG:
            summary.append(f"tau_c({int(massa)} kg) = {self.data['transient'][massa]['tau_c']:.3f} s")
        self.transient_summary.configure(text="    ".join(summary))

    def _fill_table(self) -> None:
        assert self.data is not None
        for item in self.table.get_children():
            self.table.delete(item)
        for massa in VARIASI_MASSA_KG:
            result = hitung_besaran_rotasi(
                RPM_UJI, self.data["radius_m"], self.data["massa_tabung_kg"],
                massa, self.data["eksentrisitas_m"],
            )
            for index, rpm in enumerate(RPM_UJI):
                values = (
                    f"{massa:.0f}", f"{rpm:.0f}", f"{result['omega'][index]:.3f}",
                    f"{result['I_total']:.4f}", f"{result['as'][index]:.3f}",
                    f"{result['G'][index]:.3f}", f"{result['Fs'][index]:.3f}",
                    f"{result['Ek'][index]:.3f}", f"{result['Funb'][index]:.3f}",
                )
                tag = "reference" if massa == MASSA_REFERENSI_KG else "normal"
                self.table.insert("", "end", values=values, tags=(tag,))
        self.table.tag_configure("reference", background="#eaf2f8")

    def save_csv(self) -> None:
        if self.data is None:
            return
        folder_name = filedialog.askdirectory(title="Pilih folder untuk menyimpan data CSV")
        if not folder_name:
            return
        try:
            paths = tulis_csv_simulasi(Path(folder_name), self.data)
            messagebox.showinfo(
                "Data berhasil disimpan",
                "Empat file CSV telah dibuat:\n" + "\n".join(path.name for path in paths)
                + f"\n\nFolder: {folder_name}",
            )
        except OSError as exc:
            messagebox.showerror("Gagal menyimpan CSV", str(exc))

    def save_matplotlib_plots(self) -> None:
        if self.data is None:
            return
        folder_name = filedialog.askdirectory(title="Pilih folder untuk menyimpan grafik Matplotlib")
        if not folder_name:
            return
        folder = Path(folder_name)
        try:
            steady_path = folder / "grafik_perbandingan_parameter_matplotlib.png"
            transient_path = folder / "grafik_respons_transien_matplotlib.png"
            self.figure_steady.savefig(steady_path, dpi=240, bbox_inches="tight")
            self.figure_transient.savefig(transient_path, dpi=240, bbox_inches="tight")
            messagebox.showinfo(
                "Grafik berhasil disimpan",
                f"{steady_path.name}\n{transient_path.name}\n\nFolder: {folder}",
            )
        except OSError as exc:
            messagebox.showerror("Gagal menyimpan grafik", str(exc))

    def browse_gnuplot(self) -> None:
        selected = filedialog.askopenfilename(
            title="Pilih executable GNUplot",
            filetypes=[("GNUplot executable", "gnuplot.exe"), ("Executable", "*.exe"), ("All files", "*.*")],
        )
        if selected:
            self.gnuplot_var.set(selected)

    def _auto_launch_gnuplot(self) -> None:
        """Ekspor data dan buka jendela grafik GNUplot secara otomatis."""
        if self.data is None:
            return

        executable = self.gnuplot_var.get().strip().strip('"') or cari_gnuplot()
        if executable and not Path(executable).is_file():
            executable = shutil.which(executable) or ""

        if not executable:
            messagebox.showwarning(
                "GNUplot belum ditemukan",
                "GUI Python sudah terbuka, tetapi GNUplot belum ditemukan. "
                "Pilih lokasi gnuplot.exe atau wgnuplot.exe melalui Browse, "
                "lalu tekan tombol Ekspor & jalankan GNUplot."
            )
            return

        folder = Path(__file__).resolve().parent / f"hasil_gnuplot_{MASSA_REFERENSI_KG:g}kg"
        try:
            csv_paths = tulis_csv_simulasi(folder, self.data)
            script_path = buat_skrip_gnuplot(folder, self.data, float(self.funb_limit_var.get()))
            subprocess.Popen(
                [executable, script_path.name],
                cwd=str(folder),
                creationflags=(subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0),
            )
        except (OSError, ValueError) as exc:
            messagebox.showerror("GNUplot gagal dibuka", str(exc))
            return

    def run_gnuplot(self) -> None:
        if self.data is None:
            return
        folder_name = filedialog.askdirectory(title="Pilih folder keluaran GNUplot")
        if not folder_name:
            return
        folder = Path(folder_name)
        try:
            csv_paths = tulis_csv_simulasi(folder, self.data)
            script_path = buat_skrip_gnuplot(folder, self.data, float(self.funb_limit_var.get()))
        except (OSError, ValueError) as exc:
            messagebox.showerror("Gagal menyiapkan GNUplot", str(exc))
            return

        executable = self.gnuplot_var.get().strip().strip('"') or cari_gnuplot()
        if executable and not Path(executable).is_file():
            executable = shutil.which(executable) or ""

        if not executable:
            messagebox.showwarning(
                "GNUplot belum ditemukan",
                "File CSV dan skrip GNUplot sudah dibuat, tetapi executable GNUplot belum ditemukan.\n\n"
                f"Skrip: {script_path}\n\n"
                "Instal GNUplot, tambahkan folder bin ke PATH, atau gunakan Browse untuk memilih gnuplot.exe. "
                "Setelah itu tekan tombol Ekspor & jalankan GNUplot kembali.",
            )
            return

        try:
            subprocess.Popen(
                [executable, script_path.name],
                cwd=str(folder),
                creationflags=(subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0),
            )
        except OSError as exc:
            messagebox.showerror(
                "GNUplot gagal dijalankan",
                f"CSV dan skrip sudah dibuat di:\n{folder}\n\nDetail: {exc}",
            )
            return

        png_names = [
            "01_gaya_sentrifugal_Fs.png",
            "02_energi_kinetik_rotasi_Ek.png",
            "03_gaya_unbalance_Funb.png",
            "04_percepatan_sentripetal_dan_G.png",
            "05_respons_transien_omega.png",
        ]
        messagebox.showinfo(
            "GNUplot dibuka",
            "Aplikasi GNUplot sudah dijalankan pada jendela terpisah.\n\n"
            "Lima grafik PNG juga akan disimpan oleh skrip GNUplot di folder keluaran.\n\n"
            + f"CSV: {len(csv_paths)} file\nSkrip: {script_path.name}\nFolder: {folder}",
        )

def main() -> None:
    root = tk.Tk()
    WashingMachineApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
