# 📊 Mühendislik Analiz ve Simülasyon Araçları (Analysis)

<div align="center">
  <img src="../media/diagrams/rocket_ballistics_and_hull_safety.svg" alt="Roket Balistiği ve Basınç Gövdesi Emniyet Analizi" width="100%">
</div>

Bu dizin, otonom su altı roketi için hidrodinamik direnç hesaplamaları, itki-motor eşleşmesi, su altı basınç gövdesi dayanım analizleri ve kontrol kanatçığı polar modellemelerini içerir.

---

## 📁 Analiz Modülleri

### 1. `propulsion/thrust_drag_matching.py`
* **ITTC-1957 Sürtünme Hattı:** Torpido geometrisi için Reynolds sayısı, ıslak alan ve form faktörü hesabı.
* **İtki-Direnç Eşleşmesi:** $0.5 - 4.0\text{ m/s}$ hız aralığında gereken pervane itkisi ($T$) ve motor gücü ($P_{elec}$).
* **Görev Enerji Bütçesi:** 4S Li-Po bataryanın 50m ve 100m seyirlerde tükettiği kapasite (mAh ve %).

```bash
python analysis/propulsion/thrust_drag_matching.py
```

---

### 2. `structural/pressure_hull_thickness.py`
* **Hidrostatik Gerilme Hesabı:** Hedeflenen derinliklerde ($10\text{m} - 30\text{m}$) gövde üzerindeki çevre (*hoop*) ve eksenel (*longitudinal*) gerilmeler, von Mises eşdeğer gerilmesi.
* **Elastik Burkulma ve Çökme Basıncı ($P_{cr}$):** Silindirik denizaltı gövdeleri için Southwell/Windenburg formülü.
* **Malzeme Kıyaslaması:** Döküm Akrilik (PMMA), Polikarbonat ve 6061-T6 Alüminyum emniyet katsayıları ($FOS_{yield}$ ve $FOS_{buckling}$).

```bash
python analysis/structural/pressure_hull_thickness.py
```

---

### 3. `cfd/fin_lift_drag_polar.py`
* **Simetrik Kanatçık Polarları (NACA 0012/0015):** Hücum açısına göre kaldırma ($C_L$) ve sürüklenme ($C_D$) katsayıları.
* **Stall Açısı Tespiti:** $14^\circ - 16^\circ$ üzeri akış ayrılması simülasyonu.
* **Servo Menteşe Torku:** Maksimum seyir hızında kontrol yüzeyini tutmak için servonun üretmesi gereken tork ($kg\cdot cm$) hesabı.

```bash
python analysis/cfd/fin_lift_drag_polar.py
```

---

### 4. `ballistics/water_exit_and_rocket_trajectory.py`
* **Su-Hava Faz Geçişi (Yunuslama):** Serbest su yüzeyini $\ge 30^\circ$ yunuslama açısıyla terk etmek için gereken minimum yaklaşma hızı, ilave kütle ayrılması ve burun çıkış yüksekliği analizi.
* **Model Roket Balistik Yörüngesi:** Estes D12/E12/F15 ve Cesaroni G54 motor profilleri için değişken kütleli yanma, atmosferik sürüklenme, rüzgar sürüklenmesi, apogee ve menzil hesabı.
* **Statik Stabilite Marjı:** CP-CG arası kalibre cinsinden kararlılık doğrulaması.

```bash
python analysis/ballistics/water_exit_and_rocket_trajectory.py
```

---

### 5. `scoring/competition_score_calculator.py`
* **2026 V1.6 Resmi Puanlama Modeli:** Rapor (270), Ebat Bonusu ($\le 800\text{ mm} \times 150\text{ mm} \rightarrow +30$), Aşama 1 (300, baraj 150) ve Aşama 2 (400 + $<80$ süre bonusu, ödül barajı 300) hesaplamaları.

```bash
python analysis/scoring/competition_score_calculator.py
```

---

### 6. `hydrostatics/buoyancy_and_trim.py`
* **Kütle & CG/CB Bütçesi:** Bileşen bazlı kuru kütle, deniz suyu (1025 kg/m³) / tatlı su (1000 kg/m³) kaldırma kuvveti ve net sephiye hesabı.
* **Metasantrik Kararlılık ($\overline{BG}$):** Statik trim açısı, roket ateşleme öncesi/sonrası sephiye değişimi ve hedef pozitif sephiye için balast önerisi.

```bash
python analysis/hydrostatics/buoyancy_and_trim.py
```

---

### 7. `power/power_and_thermal_budget.py`
* **TEKNOFEST Faz Bazlı Güç ve Enerji Bütçesi:** 60 sn hareketsiz hazırlık beklemesi (STM32F407VG, ESP32-S3, BNO055, MS5837, Maestro, boşta ESC), 10 sn akustik uyarı/buzzer, Aşama 1 (3 dk otonom seyir + $180^\circ$ dönüş, aktif X-Rudder servoları + ana BLDC motor) ve Aşama 2 (1 dk seyir + yunuslama + mekanik kapak servosu + ateşleyici MOSFET darbesi).
* **4S Li-Po Batarya, C-Oranı ve Gerilim Çökmesi (Voltage Sag):** Toplam enerji/kapasite tüketimi, yedek enerji marjı (%), tepe C-oranı kontrolü ve iç direnç (ESR) kaynaklı yük altı gerilim çökmesinin emniyetli kesim gerilimi üzerinde kaldığının doğrulanması.
* **Sızdırmaz Tüp İçi Termal Yükselme:** 6061-T6 Alüminyum ve Döküm Akrilik (PMMA) basınç gövdeleri için çevre suya taşınımlı/iletimli ısı transferi ile geçici (*transient*) ve kararlı durum (*steady-state*) iç sıcaklık yükselmesi analizi.

```bash
python analysis/power/power_and_thermal_budget.py
```
