# Dibangkitkan oleh program Python simulasi dinamika rotasi mesin cuci.
set datafile separator ","
set terminal pngcairo size 1500,900 enhanced font "Arial,10"
set grid back lc rgb '#d9d9d9' lw 1
set border linewidth 1.2
set key outside right center
set xrange [0:1200]
set xlabel "Kecepatan putaran (RPM)"
set xtics (0, 400, 800, 1200)
set tics out

set output "01_gaya_sentrifugal_Fs.png"
set title "Gaya sentrifugal efektif terhadap RPM - perbandingan massa"
set ylabel "Gaya efektif Fs (N)"
plot "kurva_parameter_kontinu.csv" every ::1 using 1:2 with lines lw 2.4 lc rgb "#1f77b4" title "3 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:2 with points pt 7 ps 0.9 lc rgb "#1f77b4" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:3 with lines lw 2.4 lc rgb "#ff7f0e" title "5 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:3 with points pt 7 ps 0.9 lc rgb "#ff7f0e" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:4 with lines lw 2.4 lc rgb "#2ca02c" title "7 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:4 with points pt 7 ps 0.9 lc rgb "#2ca02c" notitle
unset output

set output "02_energi_kinetik_rotasi_Ek.png"
set title "Energi kinetik rotasi terhadap RPM - perbandingan massa"
set ylabel "Energi kinetik rotasi Ek (J)"
plot "kurva_parameter_kontinu.csv" every ::1 using 1:5 with lines lw 2.4 lc rgb "#1f77b4" title "3 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:5 with points pt 7 ps 0.9 lc rgb "#1f77b4" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:6 with lines lw 2.4 lc rgb "#ff7f0e" title "5 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:6 with points pt 7 ps 0.9 lc rgb "#ff7f0e" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:7 with lines lw 2.4 lc rgb "#2ca02c" title "7 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:7 with points pt 7 ps 0.9 lc rgb "#2ca02c" notitle
unset output

set output "03_gaya_unbalance_Funb.png"
set title "Gaya akibat unbalance terhadap RPM - perbandingan massa"
set ylabel "Gaya unbalance Funb (N)"
set arrow 1 from graph 0, first 100 to graph 1, first 100 nohead dt 2 lw 1.8 lc rgb "#555555"
plot "kurva_parameter_kontinu.csv" every ::1 using 1:8 with lines lw 2.4 lc rgb "#1f77b4" title "3 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:8 with points pt 7 ps 0.9 lc rgb "#1f77b4" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:9 with lines lw 2.4 lc rgb "#ff7f0e" title "5 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:9 with points pt 7 ps 0.9 lc rgb "#ff7f0e" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:10 with lines lw 2.4 lc rgb "#2ca02c" title "7 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:10 with points pt 7 ps 0.9 lc rgb "#2ca02c" notitle, \
     NaN with lines dt 2 lw 1.6 lc rgb "#555555" title "Garis referensi"
unset arrow 1
unset output

set output "04_percepatan_sentripetal_dan_G.png"
set title "Percepatan sentripetal dan Faktor-G terhadap RPM"
set ylabel "Percepatan sentripetal as (m/s^2)"
set y2label "Faktor-G = as/g"
set y2tics auto
set yrange [0:5116.402922]
set y2range [0:521.5497372]
set arrow 2 from graph 0, first 9.81 to graph 1, first 9.81 nohead dt 2 lw 1.8 lc rgb "#555555"
plot "kurva_parameter_kontinu.csv" every ::1 using 1:11 with lines lw 2.4 lc rgb "#9467bd" title "r = 0.20 m", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:11 with points pt 7 ps 0.8 lc rgb "#9467bd" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:12 with lines lw 2.4 lc rgb "#d62728" title "r = 0.25 m", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:12 with points pt 7 ps 0.8 lc rgb "#d62728" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:13 with lines lw 2.4 lc rgb "#17becf" title "r = 0.30 m", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:13 with points pt 7 ps 0.8 lc rgb "#17becf" notitle
unset arrow 2
unset y2tics
unset y2label
set autoscale y
set autoscale y2
unset output

set autoscale x
set xtics auto
set output "05_respons_transien_omega.png"
set title "Respons transien kecepatan sudut untuk variasi massa"
set xlabel "Waktu t (s)"
set ylabel "Kecepatan sudut omega (rad/s)"
set key outside right center
set arrow 3 from graph 0, first 125.6637 to graph 1, first 125.6637 nohead dt 2 lw 1.8 lc rgb "#555555"
plot "respons_transien_omega.csv" every ::1 using 1:2 with lines lw 2.4 lc rgb "#1f77b4" title "3 kg", \
     "respons_transien_omega.csv" every ::1 using 1:3 with lines lw 2.4 lc rgb "#ff7f0e" title "5 kg", \
     "respons_transien_omega.csv" every ::1 using 1:4 with lines lw 2.4 lc rgb "#2ca02c" title "7 kg"
unset arrow 3
unset output

# Tampilkan grafik interaktif pada aplikasi GNUplot (jendela terpisah).
set terminal windows 0 title "Simulasi Dinamika Rotasi - Grafik Perbandingan"
set output
set grid back lc rgb '#d9d9d9' lw 1
set border linewidth 1.2
set key outside right center
set xrange [0:1200]
set xlabel "Kecepatan putaran (RPM)"
set xtics (0, 400, 800, 1200)
set multiplot layout 2,2 title 'Perbandingan massa 3, 5, 7 kg dan variasi jari-jari tabung'
set title "Gaya sentrifugal efektif"
set ylabel "Gaya efektif Fs (N)"
plot "kurva_parameter_kontinu.csv" every ::1 using 1:2 with lines lw 2.4 lc rgb "#1f77b4" title "3 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:2 with points pt 7 ps 0.9 lc rgb "#1f77b4" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:3 with lines lw 2.4 lc rgb "#ff7f0e" title "5 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:3 with points pt 7 ps 0.9 lc rgb "#ff7f0e" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:4 with lines lw 2.4 lc rgb "#2ca02c" title "7 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:4 with points pt 7 ps 0.9 lc rgb "#2ca02c" notitle
set title "Energi kinetik rotasi"
set ylabel "Energi kinetik Ek (J)"
plot "kurva_parameter_kontinu.csv" every ::1 using 1:5 with lines lw 2.4 lc rgb "#1f77b4" title "3 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:5 with points pt 7 ps 0.9 lc rgb "#1f77b4" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:6 with lines lw 2.4 lc rgb "#ff7f0e" title "5 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:6 with points pt 7 ps 0.9 lc rgb "#ff7f0e" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:7 with lines lw 2.4 lc rgb "#2ca02c" title "7 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:7 with points pt 7 ps 0.9 lc rgb "#2ca02c" notitle
set title "Gaya akibat unbalance"
set ylabel "Gaya unbalance Funb (N)"
set arrow 1 from graph 0, first 100 to graph 1, first 100 nohead dt 2 lw 1.8 lc rgb "#555555"
plot "kurva_parameter_kontinu.csv" every ::1 using 1:8 with lines lw 2.4 lc rgb "#1f77b4" title "3 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:8 with points pt 7 ps 0.9 lc rgb "#1f77b4" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:9 with lines lw 2.4 lc rgb "#ff7f0e" title "5 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:9 with points pt 7 ps 0.9 lc rgb "#ff7f0e" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:10 with lines lw 2.4 lc rgb "#2ca02c" title "7 kg", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:10 with points pt 7 ps 0.9 lc rgb "#2ca02c" notitle, \
     NaN with lines dt 2 lw 1.6 lc rgb "#555555" title "Garis referensi"
unset arrow 1
set title "Percepatan sentripetal dan Faktor-G"
set ylabel "Percepatan sentripetal as (m/s^2)"
set y2tics auto
set yrange [0:5116.402922]
set y2range [0:521.5497372]
set arrow 2 from graph 0, first 9.81 to graph 1, first 9.81 nohead dt 2 lw 1.8 lc rgb "#555555"
plot "kurva_parameter_kontinu.csv" every ::1 using 1:11 with lines lw 2.4 lc rgb "#9467bd" title "r = 0.20 m", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:11 with points pt 7 ps 0.8 lc rgb "#9467bd" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:12 with lines lw 2.4 lc rgb "#d62728" title "r = 0.25 m", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:12 with points pt 7 ps 0.8 lc rgb "#d62728" notitle, \
     "kurva_parameter_kontinu.csv" every ::1 using 1:13 with lines lw 2.4 lc rgb "#17becf" title "r = 0.30 m", \
     "titik_uji_400_800_1200rpm.csv" every ::1 using 1:13 with points pt 7 ps 0.8 lc rgb "#17becf" notitle
unset arrow 2
unset y2tics
unset multiplot

set terminal windows 1 title "Simulasi Dinamika Rotasi - Respons Transien"
set autoscale x
set autoscale y
set title "Respons transien kecepatan sudut untuk variasi massa"
set xlabel "Waktu t (s)"
set ylabel "Kecepatan sudut omega (rad/s)"
set key outside right center
set arrow 3 from graph 0, first 125.6637 to graph 1, first 125.6637 nohead dt 2 lw 1.8 lc rgb "#555555"
plot "respons_transien_omega.csv" every ::1 using 1:2 with lines lw 2.4 lc rgb "#1f77b4" title "3 kg", \
     "respons_transien_omega.csv" every ::1 using 1:3 with lines lw 2.4 lc rgb "#ff7f0e" title "5 kg", \
     "respons_transien_omega.csv" every ::1 using 1:4 with lines lw 2.4 lc rgb "#2ca02c" title "7 kg"
unset arrow 3
