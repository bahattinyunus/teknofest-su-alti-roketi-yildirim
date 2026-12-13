# YILDIRIM (ARAT) — Otomatik Mühendislik Doğrulama Raporu (OTR / KTR)

- **Takım Adı:** ARAT
- **Proje Adı:** YILDIRIM
- **Yarışma / Kategori:** 2027 TEKNOFEST Su Altı Roket Yarışması (Temel Görev Kategorisi)
- **Rapor Üretim Zamanı:** 2026-12-13 15:20:08 UTC
- **Genel 6-DoF Sertifikasyon Durumu:** **CERTIFIED (4/4)**

---

## 1. Hidrostatik Sephiye, Kütle ve Metasantrik Kararlılık

| Durum / Ortam | Toplam Kütle (kg) | Net Sephiye (N) | BG Marjı (mm) | Statik Trim (°) | Kurtarma Uygunluğu |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Deniz Suyu (1025 kg/m³) — Atış Öncesi | 8.65 | +2.12 | 23.88 | 5.17° | PASS |
| Deniz Suyu (1025 kg/m³) — Atış Sonrası | 8.3 | +5.55 | 24.76 | 17.35° | PASS |
| Tatlı Su Havuzu (1000 kg/m³) — Ön | 8.65 | +0.00 | 23.88 | 5.17° | FAIL |

## 2. Yapısal Dayanım (10 m Basınç Gövdesi & Burkulma Analizi)

| Malzeme (150 mm Çap, 5 mm Et) | Hidrostatik Basınç | von Mises Gerilme | FOS (Akma) | Kritik Burkulma | FOS (Burkulma) | Durum |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| Aluminum 6061-T6 | 1.005 bar | 1.26 MPa | 218.66 | 99.01 bar (985.0 m) | 98.5 | PASSED (SAFE) |
| Cast Acrylic (PMMA) | 1.005 bar | 1.26 MPa | 51.5 | 4.56 bar (45.4 m) | 4.54 | PASSED (SAFE) |

## 3. İtki, Hidrodinamik Sürüklenme ve Kanatçık Performansı (v = 2.5 m/s)

- **Gövde Sürüklenme Kuvveti:** 5.18 N (`Cd_frontal = 0.092`, `Re = 1,904,762`)
- **Seyir Elektriksel İtki Gücü:** 28.71 W (1.94 A @ 14.8 V)
- **Kanatçık (AoA = 10.0°):** Kaldırma = 5.9 N (`Cl = 0.419`), Menteşe Torku = 0.1 kg·cm, Stall = False

## 4. 4S Li-Po Güç Bütçesi, Gerilim Düşümü ve Termal Analiz

| Metrik | Hesaplanan Değer | Sınır / Hedef | Durum |
| :--- | :---: | :---: | :---: |
| Toplam Görev Enerjisi (310.0 s) | 13.729 Wh (927.6 mAh) | ≤ 74.0 Wh | PASS |
| Enerji Rezerv Marjı | 81.45% | ≥ 20.0% | PASS |
| Pik Akım & C-Oranı | 39.9 A (7.98C) | ≤ 30.0C | PASS |
| Görev Sonu Min. Yük Altı Gerilimi | 14.32 V (OCV 16.2 V - Sag 1.88 V) | ≥ 13.2 V | PASS |
| Alüminyum 6061-T6 Pik İç Sıcaklık | 30.72 °C (Kararlı: 48.75 °C) | ≤ 65.0 °C | PASS |
| Dökme Akrilik (PMMA) Pik İç Sıcaklık | 30.87 °C (Kararlı: 53.56 °C) | ≤ 65.0 °C | PASS |

## 5. Su-Hava Faz Geçişi ve Model Roket Balistiği

- **Yunuslama Satha Çıkış (v=2.4 m/s, Pitch=38°):** Çıkış Hızı = 5.11 m/s, Burun Açıklığı = 0.504 m, Fizibilite = **PASS**
- **Model Roket (Estes E12-6, Pitch=42°):** Statik Kararlılık = 1.67 kalibre, TWR = 4.31, Apogee = 33.11 m (@ 3.53 s), Menzil = 389.59 m

## 6. 6-DoF Kapalı Çevrim Görev Sertifikasyonu ve Puan Projeksiyonu

| Senaryo ID | Süre (s) | Maks. X (m) | Derinlik Hatası (m) | Çıkış Pitch (°) | Son Aşama | Durum |
| :--- | :---: | :---: | :---: | :---: | :--- | :---: |
| `nominal_stage_1` | 50.22 | 54.61 | 0.505 | 8.37 | `COMPLETE` | **PASS** |
| `nominal_stage_2` | 16.18 | 34.25 | 0.113 | 41.73 | `ROCKET_LAUNCHED` | **PASS** |
| `cross_current_stress` | 16.58 | 34.67 | 0.115 | 41.37 | `ROCKET_LAUNCHED` | **PASS** |
| `single_fin_jammed_fault` | 16.34 | 34.61 | 0.113 | 42.46 | `ROCKET_LAUNCHED` | **PASS** |

- **Boyut Uyumu & Ebat Bonusu (800×150 mm):** Uyumlu = `True`, Bonus = **+30.0 puan**
- **Tahmini Yarışma Toplam Puanı:** **1031.0 puan** (Ödül Sıralaması Uygunluğu: `True`)
