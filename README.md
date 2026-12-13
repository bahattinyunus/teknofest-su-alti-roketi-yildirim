<div align="center">
  <img src="media/brand/yildirim_hero_banner.jpg" alt="YILDIRIM — ARAT Takımı Otonom Su Altı Roketi" width="100%">
  <br><br>
  <img src="media/brand/logo.png" alt="ARAT / YILDIRIM Logo" width="112">

  # ⚡ YILDIRIM — OTONOM SU ALTI ROKETİ
  ### **ARAT Takımı &nbsp;|&nbsp; 2027 TEKNOFEST Su Altı Roket Yarışması (Temel Görev Kategorisi)**
  *Tam Otonom Torpido Formlu Su Altı Roketi, 6-DoF Kapalı Çevrim Simülasyon, C++17 Güvenlik Kilidi ve Açık Kaynak Mühendislik Platformu*

  <br>

  [![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=for-the-badge)](LICENSE)
  [![CI Pipeline](https://github.com/bahattinyunus/teknofest-su-alti-roketi-yildirim/actions/workflows/ci.yml/badge.svg)](https://github.com/bahattinyunus/teknofest-su-alti-roketi-yildirim/actions/workflows/ci.yml)
  [![Unit Tests](https://img.shields.io/badge/Unit%20Tests-93%2F93%20PASS-10B981?style=for-the-badge)](#-hızlı-başlangıç-simülasyon-ve-doğrulama-komutları)
  [![6-DoF Certification](https://img.shields.io/badge/6--DoF%20Certifier-4%2F4%20CERTIFIED-06B6D4?style=for-the-badge)](#-6-dof-kapalı-çevrim-simülasyon-ve-görev-sertifikasyonu)

  [![MCU](https://img.shields.io/badge/MCU-STM32F407VG%20%28168%20MHz%20M4F%29-0B3D91?style=flat-square&logo=stmicroelectronics)](electronics/pinout.md)
  [![RTOS](https://img.shields.io/badge/RTOS-FreeRTOS%20%2B%20DMA%20Gatekeeper-00A98F?style=flat-square)](docs/ENGINEERING_ANATOMY.md)
  [![Safety](https://img.shields.io/badge/Safety-C%2B%2B17%20Zero--Alloc%20Interlock-EF4444?style=flat-square)](firmware/include/mission/safe_to_arm.hpp)
  [![Filter](https://img.shields.io/badge/GNC-ESKF%20%2B%20Gain--Scheduled%20PID-F97316?style=flat-square)](src/navigation/yildirim_gnc.py)
  [![FOTA](https://img.shields.io/badge/FOTA%20%26%20Blackbox-ESP32--S3%208MB%20PSRAM-E11D48?style=flat-square)](firmware/esp32_s3_firmware/main/main.c)
  [![Power](https://img.shields.io/badge/4S%20Li--Po%20Reserve-81.5%25%20%2814.32V%20Min%29-22C55E?style=flat-square)](analysis/power/power_and_thermal_budget.py)
  [![Hull](https://img.shields.io/badge/Myring%20Hull-800%20%C3%97%20150%20mm%20%28%2B30%20Bonus%29-3B82F6?style=flat-square)](design/MECHANICAL_DESIGN_GUIDE.md)

  <br>

  <p>
    <a href="#-yönetici-özeti-ve-teknik-kimlik-kartı">Genel Bakış</a> &nbsp;&bull;&nbsp;
    <a href="#-4-katmanlı-uçtan-uca-sistem-mimarisi">Sistem Mimarisi</a> &nbsp;&bull;&nbsp;
    <a href="#-görev-profilleri-ve-teknofest-şartname-uyumu">Görev Profilleri</a> &nbsp;&bull;&nbsp;
    <a href="#-yildirim-gnc-sensör-sağlığı-ve-x-rudder-kontrolü">GNC &amp; X-Rudder</a> &nbsp;&bull;&nbsp;
    <a href="#-su-hava-faz-geçişi-hidrostatik-denge-ve-balistik-roket-ateşleme">Faz Geçişi</a> &nbsp;&bull;&nbsp;
    <a href="#-gömülü-c17-güvenlik-kilidi-ve-donanım-topolojisi">C++17 Safety &amp; PCB</a> &nbsp;&bull;&nbsp;
    <a href="#-6-dof-kapalı-çevrim-simülasyon-ve-görev-sertifikasyonu">6-DoF Sertifikasyon</a> &nbsp;&bull;&nbsp;
    <a href="#-4s-li-po-güç-bütçesi-ve-termal-analiz">Güç &amp; Termal</a> &nbsp;&bull;&nbsp;
    <a href="#-yer-kontrol-i̇stasyonu-gcs-ve-kara-kutu-analizi">GCS &amp; CLI</a> &nbsp;&bull;&nbsp;
    <a href="#-hızlı-başlangıç-simülasyon-ve-doğrulama-komutları">Hızlı Başlangıç</a>
  </p>

  ---

  > **YILDIRIM**, **ARAT Takımı** tarafından **2027 TEKNOFEST & ROKETSAN Su Altı Roket Yarışması (Temel Görev Kategorisi)** için geliştirilen; düşük sürüklenmeli Myring torpido gövdesi, hıza uyarlamalı GNC kontrol mimarisi, arıza toleranslı X-Rudder kanatçık kontrolü, sıfır dinamik bellek tahsisli C++17 güvenlik kilidi ve kablosuz FOTA/Kara Kutu altyapısını tek çatı altında birleştiren **yerli, millî ve açık kaynaklı** bir su altı roket platformudur.
</div>

---

## 📑 İçindekiler

1. [Yönetici Özeti ve Teknik Kimlik Kartı](#-yönetici-özeti-ve-teknik-kimlik-kartı)
2. [4 Katmanlı Uçtan Uca Sistem Mimarisi](#-4-katmanlı-uçtan-uca-sistem-mimarisi)
3. [Görev Profilleri ve TEKNOFEST Şartname Uyumu](#-görev-profilleri-ve-teknofest-şartname-uyumu)
4. [YILDIRIM GNC, Sensör Sağlığı ve X-Rudder Kontrolü](#-yildirim-gnc-sensör-sağlığı-ve-x-rudder-kontrolü)
5. [Su-Hava Faz Geçişi, Hidrostatik Denge ve Balistik Roket Ateşleme](#-su-hava-faz-geçişi-hidrostatik-denge-ve-balistik-roket-ateşleme)
6. [Gömülü C++17 Güvenlik Kilidi ve Donanım Topolojisi](#-gömülü-c17-güvenlik-kilidi-ve-donanım-topolojisi)
7. [FOTA Kablosuz Güncelleme, Kara Kutu ve Modern Araç Zinciri](#-fota-kablosuz-güncelleme-kara-kutu-ve-modern-araç-zinciri)
8. [6-DoF Kapalı Çevrim Simülasyon ve Görev Sertifikasyonu](#-6-dof-kapalı-çevrim-simülasyon-ve-görev-sertifikasyonu)
9. [4S Li-Po Güç Bütçesi ve Termal Analiz](#-4s-li-po-güç-bütçesi-ve-termal-analiz)
10. [Yer Kontrol İstasyonu (GCS) ve Kara Kutu Analizi](#-yer-kontrol-i̇stasyonu-gcs-ve-kara-kutu-analizi)
11. [Rakip Analizi, Sistem Matrisi ve Açık Kaynak Kütüphanesi](#-rakip-analizi-sistem-matrisi-ve-açık-kaynak-kütüphanesi)
12. [Proje Dizin Yapısı ve Hızlı Başlangıç](#-proje-dizin-yapısı)
13. [Mühendislik Karnesi (Do's & Don'ts), Lisans ve Takım Künyesi](#-mühendislik-karnesi-tüm-takımlar-için-dos--donts)

---

## 🎯 Yönetici Özeti ve Teknik Kimlik Kartı

Su altı roketi mühendisliği; geleneksel havuz ROV'larından, 6–8 iticili açık çerçeveli AUV'lerden ve klasik atmosferik model roketlerden köklü biçimde ayrılan çok disiplinli bir sahadır. **Hovering (yerinde askıda kalma) yasaktır**, yan itici bulunmaz ve araç yalnızca ileri hızının yarattığı hidrodinamik basınç altında kuyruktaki **4 aktif kontrol kanatçığı** ile yönlendirilir; görev sonunda ise su-hava faz geçişini **yunuslama (*pitch-up*)** manevrasıyla yırtarak kuru haznesindeki model roketi otonom ateşler.

| Mühendislik Parametresi | YILDIRIM Referans Tasarımı | Doğrulama / Modül |
| :--- | :--- | :--- |
| **Takım & Proje Kimliği** | **ARAT Takımı** — **YILDIRIM** (2027 TEKNOFEST Temel Görev) | [BASVURU_2027_YILDIRIM.md](docs/reports/BASVURU_2027_YILDIRIM.md) |
| **Gövde Formu & Ebatlar** | Myring Torpido Gövde — **$800\text{ mm}$ Boy $\times 150\text{ mm}$ Çap** ($+30$ Ebat Bonusu) | [MECHANICAL_DESIGN_GUIDE.md](design/MECHANICAL_DESIGN_GUIDE.md) |
| **Basınç & Sızdırmazlık** | $10\text{ m}$ derinlik ($2\text{ bar}$), Çift Viton O-Ring, IP68, $FOS \ge 1.5$ | [pressure_hull_thickness.py](analysis/structural/pressure_hull_thickness.py) |
| **İtki & Hidrodinamik** | Net torku dengeleyen kuyruk itkisi ($v_{seyir} \approx 2.0\text{–}3.5\text{ m/s}$, $C_d \approx 0.15\text{–}0.22$) | [thrust_drag_matching.py](analysis/propulsion/thrust_drag_matching.py) |
| **Kontrol Yüzeyleri** | 4x **X-Rudder (X)** Aktif Kanatçık (Tek kanatçık arızasına dayanıklı tahsis) | [control_allocation.hpp](firmware/include/navigation/control_allocation.hpp) |
| **Ana Uçuş Bilgisayarı** | **STM32F407VG** (168 MHz ARM Cortex-M4F, Donanımsal FPU, FreeRTOS + DMA) | [ENGINEERING_ANATOMY.md](docs/ENGINEERING_ANATOMY.md) |
| **Seyrüsefer & GNC Yığını** | Zero-Allocation C++ Template **ESKF** + ILOS Güdüm + Hıza Uyarlamalı PID (`1/v_x²`) | [yildirim_gnc.py](src/navigation/yildirim_gnc.py) |
| **Emniyet Kilidi (Firmware)** | C++17 `constexpr`/`noexcept` **`yildirim::SafetyInterlock`** (60sn kilit, 10sn pinger, zarf kontrolü) | [safe_to_arm.hpp](firmware/include/mission/safe_to_arm.hpp) |
| **Kablosuz Bakım & Kayıt** | **ESP32-S3** Wi-Fi FOTA (128B CRC-16) + 8MB PSRAM Yüksek Frekanslı Kara Kutu | [fota_protocol.py](src/gcs/fota_protocol.py) |
| **Enerji & Gerilim Marjı** | 4S 5000 mAh Li-Po — **$13.73\text{ Wh}$** tüketim, **%81.5 rezerv**, **$14.32\text{ V}$** min. pik gerilim | [power_and_thermal_budget.py](analysis/power/power_and_thermal_budget.py) |
| **Sızdırmaz Tüp Termal Marjı** | $25^\circ\text{C}$ suda pik iç sıcaklık **$30.72^\circ\text{C}$** (Al-6061) / **$30.87^\circ\text{C}$** (Akrilik) | [power_and_thermal_budget.py](analysis/power/power_and_thermal_budget.py) |
| **Doğrulama & Kalite** | **4/4 CERTIFIED** (6-DoF Görev Sertifikasyonu) + **93/93 Birim Testi PASS** + C++ Host Test | [yildirim_mission_certifier.py](sim/yildirim_mission_certifier.py) |

### 📚 Çekirdek Mühendislik Dokümantasyonu
- 📝 **2027 Başvuru Dosyası (ARAT — YILDIRIM):** [docs/reports/BASVURU_2027_YILDIRIM.md](docs/reports/BASVURU_2027_YILDIRIM.md)
- 📊 **Otomatik OTR/KTR Mühendislik Doğrulama Raporu:** [docs/reports/YILDIRIM_ENGINEERING_VERIFICATION_REPORT.md](docs/reports/YILDIRIM_ENGINEERING_VERIFICATION_REPORT.md)
- 🧠 **Şampiyon Roketin Mühendislik Anatomisi (Vaka Analizi):** [docs/ENGINEERING_ANATOMY.md](docs/ENGINEERING_ANATOMY.md)
- 🔍 **Rakip Takımlar & Yarışma Stratejisi:** [docs/COMPETITOR_ANALYSIS_2026.md](docs/COMPETITOR_ANALYSIS_2026.md)
- 🌐 **110+ Doğrulanmış Mühendislik Kaynağı ve Datasheet Kütüphanesi:** [docs/OPEN_SOURCE_RESOURCES_AND_LINKS.md](docs/OPEN_SOURCE_RESOURCES_AND_LINKS.md)

---

## 🏗️ 4 Katmanlı Uçtan Uca Sistem Mimarisi

YILDIRIM'ın yazılım ve donanım mimarisi, sensör okumasından satha çıkışlı roket ateşlemesine kadar **tam zamanlama determinizmi**, **sıfır heap tahsisi (zero-allocation)** ve **tek nokta arıza toleransı** ilkeleriyle 4 katman halinde yapılandırılmıştır:

<div align="center">
  <img src="media/diagrams/yildirim_system_architecture.svg" alt="YILDIRIM 4 Katmanlı Sistem Mimarisi" width="100%">
  <br>
  <em>YILDIRIM 4 Katmanlı Aviyonik, GNC, C++17 Emniyet Kilidi, FOTA ve 6-DoF Doğrulama Mimarisi</em>
</div>

<br>

<div align="center">
  <img src="media/brand/auv_rocket_cutaway.jpg" alt="800mm x 150mm Myring Su Altı Roketi Teknik Kesit Mimarisi" width="100%">
  <br>
  <em>800 mm × 150 mm Myring Torpido Gövde Kesiti: Kuru Model Roket Haznesi, STM32F407 + ESP32-S3 Aviyonik, Balast Trim ve X-Rudder Kuyruk Grubu</em>
</div>

### Mimari Katmanların Sorumluluk Dağılımı
- **Katman 1 — Algılama & Saha Dayanıklılığı:** `BNO055` 9-DoF mutlak yönelim IMU, `MS5837` yüksek çözünürlüklü derinlik/basınç sensörü, TDoA hidrofon dizisi, 4S batarya akım/gerilim ölçümü ve donanımsal E-Stop. Tuzlu su veya EMI kaynaklı I2C hat kilitlenmelerinde **9-Clock Bus Lock Recovery**, yazılım katmanında ise **`SensorHealthMonitor`** ile aykırı değer reddi ve donmuş sensör algılaması devrededir.
- **Katman 2 — Gerçek Zamanlı Uçuş Çekirdeği (`STM32F407VG` + FreeRTOS):** CMSIS-DSP hızlandırmalı Zero-Allocation C++ Template **ESKF**, Integral Line-of-Sight (**ILOS**) yörünge güdümü, hıza uyarlamalı ($1/v_x^2$) **Gain-Scheduled PID**, tek kanatçık arızasına dayanıklı **X-Rudder Kontrol Tahsis Matrisi** ve **`yildirim::SafetyInterlock`**.
- **Katman 3 — İzole Eyleyici & Faydalı Yük Katmanı:** `DMA Gatekeeper Task` üzerinden `Pololu Maestro` UART-PWM denetleyicisine atomik komut aktarımı, 4 adet X-Rudder kanatçık servosu, net torku sıfırlayan BLDC kuyruk itkisi, enerjik maddesiz mekanik kapak servosu ve çift kilitli MOSFET roket ateşleme sürücüsü.
- **Katman 4 — FOTA, Kara Kutu & Doğrulama:** Gövde sızdırmazlığı bozulmadan `ESP32-S3` üzerinden 128-byte CRC-16 parçalı kablosuz yazılım güncelleme (FOTA), 8MB PSRAM yüksek frekanslı kara kutu kaydı, canlı Web GCS paneli, ön uçuş/uçuş sonu CLI aracı ve 6-DoF kapalı çevrim sertifikasyon hattı.

---

## 🎯 Görev Profilleri ve TEKNOFEST Şartname Uyumu

ROKETSAN yürütücülüğündeki **Su Altı Roket Yarışması**; kapsül atım ve torpido dinamiğine dayalı, yüksek emniyet ve disiplinler arası senkronizasyon gerektiren iki ana görev aşamasından oluşur:

```mermaid
flowchart TD
    subgraph "Aşama 1: Otonom Seyir & Geri Dönüş (300 Puan / 3 dk)"
        G1_A["Başlangıç (2m Derinlik + 60sn Kilit + 10sn Pinger)"] -->|10m Düz Seyir → Süre Başlar| G1_B["50m+ Otonom Seyir"]
        G1_B -->|ILOS + X-Rudder 180° Dönüş| G1_C["10m Bitiş Çizgisine Dönüş"]
        G1_C -->|Motor Kes + Pozitif Sephiye| G1_D["Yüzeye Çıkış & Kurtarma (90 Puan)"]
    end

    subgraph "Aşama 2: Yunuslama & Model Roket Ateşleme (400 + 80 Bonus Puan / 1 dk)"
        G2_A["30m Kıyıya Dik Otonom Seyir"] -->|Güvenli Atış Bölgesi| G2_B["Dinamik Yunuslama (> +30° Pitch)"]
        G2_B -->|Satha Güvenli Çıkış ≤ 0.15m| G2_C["Enerjik Maddesiz Mekanik Kapak Açma"]
        G2_C -->|C++17 SafetyInterlock Onayı| G2_D["Model Roket Otonom Ateşleme + Sızdırmazlık 🚀"]
    end
```

### Kritik Teknik ve Güvenlik Kısıtları Uyum Matrisi

| Kısıt Alanı | Yarışma Şartnamesi Gereksinimi | YILDIRIM Mühendislik Çözümü |
| :--- | :--- | :--- |
| **Ebat & Bonus (30 Puan)** | Maks. $1000\times200\text{ mm}$; **Boy $\le 800\text{ mm}$ (+15)** ve **Çap $\le 150\text{ mm}$ (+15)** | $800\text{ mm} \times 150\text{ mm}$ Myring gövde (**tam +30 bonus puan**) |
| **Basınç & Sızdırmazlık** | $10\text{ m}$ derinlik, $FOS \ge 1.5$, IP68 dış bağlantılar, 3D plastiğe diş yasağı | Çift Viton O-Ring, metal helicoil/insert, denizcilik epoksisi |
| **Pervane & Fiziksel Güvenlik** | $12\text{ mm}$ test çubuğu geçmeyen pervane ızgarası, ayrı Enerjilendirme ve E-Stop ($50\times50\text{ mm}$ kırmızı etiket) | Akış optimize nozul/ızgara + donanımsal kesici E-Stop hattı |
| **Zamanlama & Akustik Uyarı** | Enerjilendirmeden **en az 60 sn sonra** motor aktivasyonu; hareketten **10 sn önce** pinger/buzzer | `yildirim::SafetyInterlock` içinde donanımsal/yazılımsal zorunlu kilit |
| **Kapak & Ateşleme Güvenliği** | Enerjik maddesiz mekanik kapak ayırma; su altında ateşleme imkânsızlığı | Yaylı servo mandal + çok koşullu `Safe-to-Arm` bitmask doğrulaması |
| **Puanlama Yapısı** | Rapor & Teknik (**270**) + Ebat (**30**) + Aşama 1 (**300**, baraj 150) + Aşama 2 (**400** + 80 süre bonusu) | [competition_score_calculator.py](analysis/scoring/competition_score_calculator.py) ile otomatik takip |

---

## 🧭 YILDIRIM GNC, Sensör Sağlığı ve X-Rudder Kontrolü

### 1. Hıza Uyarlamalı Kanatçık Kontrolü ve Sensör Sağlığı ([`yildirim_gnc.py`](src/navigation/yildirim_gnc.py))

Torpido formlu araçlarda kanatçıkların ürettiği hidrodinamik kaldırma kuvveti ileri hızın karesiyle orantılıdır:

$$L = \frac{1}{2} \rho v_x^2 A_{fin} C_L(\alpha)$$

Araç dururken ($v_x = 0$) kontrol momenti sıfırdır; sabit kazançlı PID ise düşük hızda tepkisiz kalıp yüksek hızda salınıma girer. **YILDIRIM GNC yığını** bu fiziksel kısıtı üç katmanlı olarak çözer:

- **`GainScheduledFinController`:** Hidrodinamik kazanç ölçeğini $k(v_x) = \operatorname{clamp}\!\left((v_{ref}/\max(v_x, v_{min}))^2,\; k_{min},\; k_{max}\right)$ bağıntısıyla sürekli uyarlar; koşullu integral (*anti-windup*), $\pm 180^\circ$ en kısa yol yaw sarmalama ve pitch/yaw/roll açısal hız sönümlemesi uygular.
- **`SensorHealthMonitor`:** `BNO055` IMU ve `MS5837` derinlik sensörü akışında `NaN/Inf` reddi, fiziksel aralık denetimi, inovasyon geçitli aykırı değer (*outlier*) reddi, donmuş sensör (*stuck-sensor*) algılama ve eşzamanlı sensör kilitlenmesinde **I2C Bus Lock** teşhisi yaparak güvenli son geçerli durumu korur.
- **`YildirimGuidanceStack`:** Derinlik-pitch dış çevrimini, sensör sağlığı monitörünü ve hız planlamalı iç kontrolcüyü birleştirir; derinlik sensörü arızasında güvenli pitch yedeğine, kritik IMU/I2C hatasında ise kanatçıkları sıfırlayan **Safe Mode**'a geçer.
- **ILOS Güdüm & Akustik Yönelim:** Akıntı sürüklenmesini (*crab angle*) bastıran Integral Line-of-Sight ([los_guidance.py](src/navigation/los_guidance.py)) ve Mackenzie ses hızı + TDoA akustik pinger yönelim kestirimi ([acoustic_homing.py](src/navigation/acoustic_homing.py)).

### 2. Torpido Hidrodinamiği: Haç (+) vs X-Rudder (X) Konfigürasyonu

<div align="center">
  <img src="media/diagrams/x_rudder_vs_cruciform.svg" alt="Haç (+) vs X-Rudder (X) Kontrol Kanatçığı Mimarisi" width="100%">
</div>

```text
       HAÇ (+) KONFİGÜRASYONU                 X-RUDDER (X) KONFİGÜRASYONU (YILDIRIM)

               [Fin 1] (Üst Dümen)               \ (Fin 1)     / (Fin 2)
                 |                                \           /
    [Fin 3] ---- + ---- [Fin 4]                     \       /
    (Yatay)      |      (Yatay)                       \   /
               [Fin 2] (Alt Dümen)                      X
                                                      /   \
                                                    /       \
                                                  /           \
                                                / (Fin 3)     \ (Fin 4)
```

| Özellik | Haç (+) Konfigürasyonu | X-Rudder (X) — YILDIRIM Tercihi |
| :--- | :--- | :--- |
| **Eksen Bağımsızlığı** | Tamamen bağımsız (Yatay → Pitch, Dikey → Yaw) | Kuple (Her kanatçık hem Pitch hem Yaw momenti üretir) |
| **Maksimum Manevra Otoritesi** | Yalnızca 2 kanatçık ilgili eksende tork üretir | **4 kanatçığın tamamı** tek eksende tork üretir (**+%40 tork**) |
| **Sürüklenme & Alan Tasarrufu** | Daha büyük kanatçık alanı ($C_d$ artışı) | **%10–15 daha küçük** kanatçıkla eşdeğer manevra |
| **Tek Kanatçık Arıza Toleransı** | Dikey kanatçık sıkışırsa dümen hakimiyeti biter | **1 kanatçık kilitlense dahi** kalan 3 kanatçık görevi tamamlar |
| **Sığ Su / Taban Çarpma Riski** | Yüksek (Alt dikey fin doğrudan tabana bakar) | **Düşük** (Diyagonal yerleşim sayesinde alt eksen korunur) |

Sanal kontrol momentlerinin ($\tau_{pitch}, \tau_{yaw}, \tau_{roll}$) dört kanatçık sapma açısına ($\delta_1, \delta_2, \delta_3, \delta_4$) aktarımı kontrol dağıtım matrisi ile gerçekleştirilir:

$$\begin{bmatrix} \delta_1 \\ \delta_2 \\ \delta_3 \\ \delta_4 \end{bmatrix} = \frac{1}{\sqrt{2}} \begin{bmatrix} 1 & -1 & 1 \\ 1 & 1 & -1 \\ -1 & -1 & -1 \\ -1 & 1 & 1 \end{bmatrix} \begin{bmatrix} \tau_{pitch} \\ \tau_{yaw} \\ \tau_{roll} \end{bmatrix}$$

---

## 🚀 Su-Hava Faz Geçişi, Hidrostatik Denge ve Balistik Roket Ateşleme

<div align="center">
  <img src="media/brand/yildirim_mission_breach.jpg" alt="YILDIRIM Aşama-2 Yunuslama Su-Hava Faz Geçişi ve Model Roket Fırlatılışı" width="49%">
  <img src="media/brand/stage2_yunuslama_launch.jpg" alt="Aşama-2 Yunuslama Teknik Faz Geçişi ve Ateşleme Sekansı" width="49%">
  <br>
  <em>Sol: YILDIRIM Yunuslama (+40° Pitch) ile Satha Çıkış ve Model Roket Fırlatma Görselleştirmesi &nbsp;|&nbsp; Sağ: Su-Hava Faz Geçişi Teknik Sekansı</em>
</div>

Yarışmanın en kritik etabı olan **Görev 2 (Yunuslama ve Model Roket Ateşleme)**, hidrodinamik faz geçişi ile atmosferik roket balistiğinin kesiştiği noktadır:

```mermaid
sequenceDiagram
    participant YILDIRIM as YILDIRIM Su Altı Roketi
    participant INTERLOCK as C++17 SafetyInterlock
    participant KAPAK as Mekanik Kapak
    participant ROKET as Model Roket Motoru

    Note over YILDIRIM: 30m Su Altı Seyri (1.5m Derinlik, v ≥ 2.0 m/s)
    YILDIRIM->>YILDIRIM: X-Rudder Finleri Pitch-Up (+25°) — Yunuslama Başlar
    Note over YILDIRIM: Yüzey Gerilimi Yırtılır & Burun Su Sathını Terk Eder (Pitch ~41.7°)
    YILDIRIM->>YILDIRIM: Ana BLDC Motor Durdurulur
    YILDIRIM->>KAPAK: Enerjik Maddesiz Yaylı Kapak Mandalı Açılır
    YILDIRIM->>INTERLOCK: Derinlik ≤ 0.15m | Pitch ≥ 30° | |Roll| ≤ 20° | Kapak Açık | Vbat ≥ 13.2V
    INTERLOCK-->>YILDIRIM: SAFE_TO_ARM = TRUE (Fault Mask: 0x0000)
    YILDIRIM->>ROKET: MOSFET Ateşleyiciye 8A Darbe (E-Match)
    ROKET->>ROKET: Katı Yakıt Ateşlenir — Roket Gökyüzüne Yükselir! 🚀
```

### Kritik Fiziksel Denge Denklemleri
1. **Hidrostatik Metasantrik Stabilite ($z_{CB} < z_{CG}$):**
   $$M_{restoring} = \rho_{su} \cdot V \cdot g \cdot \overline{BG} \cdot \sin(\theta)$$
   Pozitif sephiye sayesinde motor enerjisi kesildiğinde araç kendiliğinden yüzeye çıkar; roket fırlatıldıktan sonra azalan kütle sephiyeyi daha da artırarak güvenli kurtarma sağlar ([buoyancy_and_trim.py](analysis/hydrostatics/buoyancy_and_trim.py)).
2. **Su-Hava Faz Geçişi & Balistik Stabilite:**
   Yüzey gerilimi ve ilave kütle (*added mass*) ayrılmasında geri tepmeyi önlemek için yunuslamaya $v_x \ge 1.8\text{ m/s}$ momentumuyla girilir. Çıkış sonrası model roketin apogee yüksekliği ve CG/CP statik kararlılık marjı [water_exit_and_rocket_trajectory.py](analysis/ballistics/water_exit_and_rocket_trajectory.py) ile doğrulanır.

<div align="center">
  <img src="media/diagrams/rocket_ballistics_and_hull_safety.svg" alt="Aşama-2 Model Roket Balistik Yörüngeleri ve 10m Basınç Gövdesi Emniyet Katsayıları" width="100%">
</div>

---

## 🛡️ Gömülü C++17 Güvenlik Kilidi ve Donanım Topolojisi

### 1. Sıfır Dinamik Bellek Tahsisli `yildirim::SafetyInterlock` ([`safe_to_arm.hpp`](firmware/include/mission/safe_to_arm.hpp))

Uçuş yazılımındaki motor ve ateşleme yetkilendirmesi; derleme zamanında doğrulanabilir (`constexpr`), istisna fırlatmayan (`noexcept`) ve her engelleme sebebini 16-bit bitmask (`InterlockFault`) olarak kara kutuya raporlayan **C++17 gömülü emniyet motoru** tarafından denetlenir:

| Emniyet Koşulu | Eşik Değer | Engellediği Aksiyon | Arıza Kodu (`InterlockFault`) |
| :--- | :--- | :--- | :--- |
| **Enerjilendirme Kilidi** | `elapsed_since_power_on_ms >= 60000` | Motor & Ateşleme | `LOCKOUT_60S_ACTIVE` |
| **Akustik Pinger Uyarısı** | `pinger_active_ms >= 10000` | Motor & Ateşleme | `PINGER_WARNING_INCOMPLETE` |
| **Acil Durdurma (E-Stop)** | `estop_pressed == false` | Motor & Ateşleme | `ESTOP_ACTIVE` |
| **Satha Çıkış Derinliği** | `depth_m <= 0.15f` | Yalnızca Ateşleme | `DEPTH_TOO_DEEP` |
| **Yunuslama Pitch Açısı** | `pitch_deg >= 30.0f` | Yalnızca Ateşleme | `PITCH_INSUFFICIENT` |
| **Roll Kararlılık Zarfı** | `|roll_deg| <= 20.0f` | Yalnızca Ateşleme | `ROLL_EXCESSIVE` |
| **Mekanik Kapak Onayı** | `hatch_open == true` | Yalnızca Ateşleme | `HATCH_NOT_OPEN` |
| **Batarya Gerilim Alt Sınırı** | `battery_voltage_v >= 13.2f` | Yalnızca Ateşleme | `LOW_BATTERY` |
| **Sensör Geçerliliği** | `isfinite(depth, pitch, roll, Vbat)` | Ateşleme (Fail-Safe) | `INVALID_SENSOR_DATA` |

### 2. FreeRTOS Görev Öncelik ve Zamanlama Mimarisi

| FreeRTOS Görevi | Öncelik | Periyot / Tetikleme | Sorumluluk |
| :--- | :---: | :---: | :--- |
| `vSoftwareWatchdogTask` | **6 (En Yüksek)** | $100\text{ ms}$ | Tüm kritik görevlerin yaşam sinyallerini denetler; kilitlenmede failsafe tetikler |
| `vGatekeeperTask` | **5** | Queue Event-Driven | UART DMA hattının tekil sahibi; thread-safe Maestro & ESP32 paket aktarımı |
| `vSensorIOTask` | **4** | $50\text{ Hz}$ ($20\text{ ms}$) | I2C1 DMA ile BNO055 + MS5837 okuma, 9-clock kurtarma ve ESKF güncellemesi |
| `vMissionExecutionTask` | **3** | $20\text{ Hz}$ ($50\text{ ms}$) | Sonlu Durum Makinesi (FSM), ILOS güdüm, X-Rudder tahsisi ve `SafetyInterlock` |

### 3. Marin Aviyonik PCB ve Basınç Gövdesi Donanım Topolojisi

<div align="center">
  <img src="media/brand/marine_avionics_pcb_stack.jpg" alt="4 Katmanlı Marin Aviyonik PCB Yığını ve Akrilik Basınç Gövdesi" width="49%">
  <img src="media/brand/subsea_pressure_hull_exploded.jpg" alt="150mm Çift O-Ring Basınç Gövdesi Patlatılmış CAD Görünümü" width="49%">
  <br>
  <em>Sol: Basınç tüpü içi 4 katmanlı marin PCB yığını (STM32F407 + ESP32-S3 + IMU) &nbsp;|&nbsp; Sağ: Çift Viton O-Ring ve WetLink penetratörlü alüminyum kapak patlatılmış CAD</em>
</div>

<br>

<div align="center">
  <img src="media/diagrams/stm32_freertos_fota_architecture.svg" alt="STM32F407 FreeRTOS ESP32-S3 FOTA ve Güvenlik Mimarisi" width="100%">
</div>

```mermaid
graph TD
    subgraph "Güç Katmanı (4S 5000mAh Li-Po)"
        BATT[4S Li-Po Batarya] --> BMS[BMS & Akım/Gerilim Sensörü]
        BMS --> REG_5V[5V İzole Buck / LDO]
        BMS --> REG_PWR[ESC, Servo & Ateşleme Güç Rayı]
    end

    subgraph "YILDIRIM Uçuş Kontrol Kartı (4 Katmanlı Marin PCB)"
        STM32[STM32F407VG — 168 MHz ARM Cortex-M4F]
        ESP32[ESP32-S3 — Wi-Fi FOTA & 8MB PSRAM Blackbox]
        IMU[BNO055 9-DoF IMU]
        PRESS[MS5837-30BA Derinlik / Basınç]
        MAESTRO[Pololu Maestro UART-PWM]
        REDUNDANT[Yedek UART / I2C / SWD / USB DFU]
    end

    subgraph "Eyleyiciler & Faydalı Yük"
        SERVOS[4x X-Rudder Kanatçık Servoları]
        BLDC[Kuyruk BLDC Motor & ESC]
        HATCH[Enerjik Maddesiz Kapak Servosu]
        IGNITER[Safe-to-Arm MOSFET Roket Ateşleyici]
    end

    REG_5V --> STM32
    REG_5V --> ESP32
    ESP32 <-->|USART6 & nRESET| STM32
    STM32 <-->|I2C1 DMA + 9-Clock Recovery| IMU
    STM32 <-->|I2C1 DMA + 9-Clock Recovery| PRESS
    STM32 -->|UART1 DMA / Gatekeeper Queue| MAESTRO
    MAESTRO --> SERVOS
    MAESTRO --> BLDC
    STM32 --> HATCH
    STM32 --> IGNITER
```

> Detaylı pin haritası, malzeme listesi ve PCB yerleşim kuralları: [electronics/pinout.md](electronics/pinout.md) &middot; [electronics/BOM.md](electronics/BOM.md) &middot; [electronics/pcb/PCB_DESIGN_AND_MANUFACTURING_GUIDE.md](electronics/pcb/PCB_DESIGN_AND_MANUFACTURING_GUIDE.md)

---

## 📡 FOTA Kablosuz Güncelleme, Kara Kutu ve Modern Araç Zinciri

Saha ve havuz testlerinde gövde O-Ring sızdırmazlığını bozmadan saniyeler içinde yeni yazılım yükleyen **ESP32-S3 → STM32F407 FOTA** akışı:

```mermaid
sequenceDiagram
    participant PC as Mühendislik İstasyonu
    participant ESP as ESP32-S3 (SoftAP & Web Server)
    participant STM as STM32F407VG (Custom Bootloader)

    PC->>ESP: Wi-Fi üzerinden yeni .bin yükle (flash_fota.py)
    ESP->>ESP: CRC-16 / CRC-32 Bütünlük Doğrulaması
    ESP->>STM: nRESET pini LOW (Donanımsal Reset)
    STM->>STM: 0x08000000 Custom Bootloader Başlat
    ESP->>STM: 0x7F Senkronizasyon Baytı (USART6)
    loop 128-Byte Parçalar + CRC-16
        ESP->>STM: 128 Byte Payload Paketi
        STM->>STM: Flash Belleğe Yaz (0x08010000+)
        STM-->>ESP: ACK (0x06) veya Hatalı Pakette NACK Yeniden İletim
    end
    STM->>STM: VTOR Kaydır → 0x08010000 Ana Uygulamaya Zıpla
```

### Modern Gömülü Geliştirme Ortamı (`VS Code + CMake + Ninja`)
- **Derleyici:** ARM GNU Toolchain (`arm-none-eabi-gcc` / `g++`)
- **Derleme Sistemi:** CMake + Ninja (artımlı derlemede 3x hız artışı)
- **Statik Analiz & Intellisense:** Clangd (`compile_commands.json`) + `Cortex-Debug` SVD canlı register izleme
- **Gerçek Zamanlı Profilleme:** Segger SystemView & RTT ile ISR jitter ve context-switch analizi

```bash
cd firmware
cmake -B build -G Ninja -DTARGET_HARDWARE=PCB
ninja -C build
```

---

## 🌊 6-DoF Kapalı Çevrim Simülasyon ve Görev Sertifikasyonu

Uluslararası denizcilik standardı olan **Fossen (2011)** doğrusal olmayan 6 serbestlik dereceli (Surge, Sway, Heave, Roll, Pitch, Yaw) hareket denklemleri RK4 integratörü, ilave kütle ($\mathbf{M}_A$), Coriolis-merkezcil matrisi ($\mathbf{C}(\mathbf{\nu})$), doğrusal/kuadratik sönümleme ($\mathbf{D}(\mathbf{\nu})$), kanatçık stall modeli ve dış akıntı bozucularıyla modellenmiştir:

$$\mathbf{M}_{total} \dot{\mathbf{\nu}} + \mathbf{C}(\mathbf{\nu})\mathbf{\nu} + \mathbf{D}(\mathbf{\nu})\mathbf{\nu} + \mathbf{g}(\mathbf{\eta}) = \mathbf{\tau}_{itki} + \mathbf{\tau}_{X\text{-}Rudder}$$

<div align="center">
  <img src="media/diagrams/stage1_stage2_6dof_trajectory.svg" alt="Kapalı Çevrim 6-DoF Aşama-1 ve Aşama-2 Görev Yörüngeleri" width="100%">
</div>

### ✅ YILDIRIM Deterministik 6-DoF Görev Sertifikasyon Sonuçları ([`yildirim_mission_certifier.py`](sim/yildirim_mission_certifier.py))

| Sertifikasyon Senaryosu | Koşul / Bozucular | Süre | Maks. X | Derinlik Hatası | Çıkış Pitch / Son Durum | Sonuç |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`nominal_stage_1`** | 50m seyir + 180° dönüş + geri dönüş | `50.22 s` | `54.61 m` | `0.505 m` | `COMPLETE` (Satha çıkış) | ✅ **PASS** |
| **`nominal_stage_2`** | 30m seyir + yunuslama + roket ateşleme | `16.18 s` | `34.25 m` | `0.113 m` | `41.73°` → `ROCKET_LAUNCHED` | ✅ **PASS** |
| **`cross_current_stress`** | $0.22\text{ m/s}$ sürekli yan akıntı | `16.58 s` | `34.67 m` | `0.115 m` (`0.28 m` y sapma) | `41.37°` → `ROCKET_LAUNCHED` | ✅ **PASS** |
| **`single_fin_jammed_fault`** | **Fin 0 tamamen sıkışmış** (3 kanatçık aktif) | `16.34 s` | `34.61 m` | `0.113 m` | `42.46°` → `ROCKET_LAUNCHED` | ✅ **PASS** |

> **Genel Sertifikasyon Durumu:** `CERTIFIED (4/4 Scenarios Passed)` — Çoklu rastgele akıntı, itki sapması ve kanatçık arızası kombinasyonları ayrıca [monte_carlo_runner.py](sim/monte_carlo_runner.py) ile doğrulanır.

---

## 🔋 4S Li-Po Güç Bütçesi ve Termal Analiz

[analysis/power/power_and_thermal_budget.py](analysis/power/power_and_thermal_budget.py) modülü, YILDIRIM'ın tüm yarışma fazlarındaki elektriksel yükünü, batarya iç direnci ($47.0\text{ m}\Omega$) kaynaklı pik gerilim düşümünü ve sızdırmaz basınç tüpünün su içi soğutma dengesini hesaplar:

### Görev Fazlarına Göre Enerji Bütçesi (4S 5000 mAh Li-Po — $74.0\text{ Wh}$)

| Görev Fazı | Süre | Ortalama Güç | Pik Güç | Tüketilen Enerji |
| :--- | :---: | :---: | :---: | :---: |
| **1. Zorunlu Enerjilendirme Beklemesi** (STM32 + ESP32 + Sensörler + Idle ESC) | `60 s` | `2.81 W` | `3.55 W` | `0.05 Wh` |
| **2. Hareket Öncesi Akustik Pinger Uyarısı** | `10 s` | `8.81 W` | `9.55 W` | `0.02 Wh` |
| **3. Aşama 1 — Otonom Seyir & 180° Dönüş** (BLDC + 4x X-Rudder Servo) | `180 s` | `191.32 W` | `362.92 W` | `9.57 Wh` |
| **4. Aşama 2 — Seyir, Yunuslama, Kapak & 8A Ateşleme Darbesi** | `60 s` | `245.51 W` | `590.58 W` | `4.09 Wh` |
| **TOPLAM GÖREV (310 s)** | **`310 s`** | — | **`39.90 A` (7.98C)** | **`13.73 Wh` (`927.6 mAh`)** |

- **Enerji Rezerv Marjı:** **%81.5** (Minimum %20 hedefinin 4 katı üzerinde → **PASS**)
- **Görev Sonu Pik Gerilim Düşümü:** $16.20\text{ V}$ (OCV) $- 1.88\text{ V}$ (ESR düşümü) = **$14.32\text{ V}$** ($13.20\text{ V}$ emniyet alt sınırının $+1.12\text{ V}$ üzerinde → **PASS**)

### Sızdırmaz Basınç Tüpü Termal Analizi ($T_{su} = 25^\circ\text{C}$, Limit: $65^\circ\text{C}$)

| Gövde Malzemesi | Seyir Termal Direnci ($R_{th}$) | Görev İçi Pik Sıcaklık | Kararlı Hal Sıcaklığı | Termal Emniyet Marjı | Durum |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **6061-T6 Alüminyum** | `0.634 K/W` | **`30.72 °C`** (`+5.72 °C`) | `48.75 °C` | **`34.28 °C`** | ✅ **PASS** |
| **Dökme Akrilik (PMMA)** | `0.763 K/W` | **`30.87 °C`** (`+5.87 °C`) | `53.56 °C` | **`34.13 °C`** | ✅ **PASS** |

---

## 🖥️ Yer Kontrol İstasyonu (GCS) ve Kara Kutu Analizi

YILDIRIM; sıfır harici bağımlılıkla çalışan gerçek zamanlı Web GCS paneli ve otomatik uçuş öncesi / uçuş sonrası analiz CLI'ı ile sahada saniyeler içinde karar alınmasını sağlar:

- **Canlı Web GCS ([`src/gcs/dashboard.py`](src/gcs/dashboard.py)):**
  - $50\text{ Hz}$ HTML5 Canvas **Yapay Ufuk (ADI)**, manyetik pusula ve canlı derinlik profili.
  - 4 kanatçık sapma açısı ($\delta_1\text{–}\delta_4$) + BLDC motor PWM monitörü.
  - Canlı **`YILDIRIM Pre-Flight Readiness`** (`GO / CAUTION / NO-GO`) ve **`Safe-to-Arm Interlock`** kontrol paneli.
  - `--6dof` bayrağıyla doğrudan kapalı çevrim 6-DoF fizik motoruna bağlanabilme.
- **Ön Uçuş Kontrolü & Kara Kutu Analiz CLI'ı ([`src/gcs/preflight_and_analyzer.py`](src/gcs/preflight_and_analyzer.py)):**
  - **`PreflightChecker`:** 4S batarya gerilimi ($\ge 14.8\text{ V}$), FreeRTOS CPU yükü ($< 65\%$), yüzey derinlik ofseti, yatay tutum toleransı, E-Stop ve 60 sn kilit zamanlayıcısını otomatik denetler.
  - **`FlightDebriefAnalyzer`:** Kara kutu kayıtlarından maksimum derinlik, minimum batarya gerilimi, çıkış pitch açısı, kanatçık doyum yüzdesi (`fin_saturation_pct`), anomali bayrakları ve **Markdown/JSON uçuş sonu raporu** üretir.

---

## 🔍 Rakip Analizi, Sistem Matrisi ve Açık Kaynak Kütüphanesi

### Karşılaştırmalı Sistem Mimarisi Matrisi

| Kriter | ⚡ YILDIRIM (TEKNOFEST Su Altı Roketi) | Klasik RoboSub AUV | SAUVC Robotları | Endüstriyel ROV |
| :--- | :--- | :--- | :--- | :--- |
| **Gövde Formu** | **Myring Torpido (Eksenel Simetrik)** | Açık İskelet (Box-frame) | Kompakt Kutu / Katamaran | Ağır Çerçeve & Şamandıra |
| **İtki & Yönelim** | **Kuyruk BLDC + 4x X-Rudder Fin** | 6–8x Vektörel İtici | 4–6x İtici | 4–8x Kablolu İtici |
| **Sürtünme Katsayısı ($C_d$)** | **$0.15\text{ – }0.22$ (Ultra Düşük)** | $0.80\text{ – }1.30$ | $0.60\text{ – }0.90$ | $1.00\text{ – }1.50$ |
| **Hovering (Askıda Kalma)** | **YASAK ($v_x=0$ iken kontrol yok)** | Var (6-DoF Tam) | Var | Var (Sürekli Güç) |
| **Seyir Hızı** | **$2.0\text{ – }3.5\text{ m/s}$ (Yüksek Hız)** | $0.5\text{ – }1.2\text{ m/s}$ | $0.4\text{ – }0.8\text{ m/s}$ | $0.5\text{ – }1.5\text{ m/s}$ |
| **Faz Geçişi & Faydalı Yük** | **Yunuslama + Kuru Hazneli Model Roket** | Pnömatik Torpido / Marker | Top Bırakma | Manipülatör |
| **Uçuş Bilgisayarı & Determinizm** | **STM32F407VG (FreeRTOS, µs düzeyi)** | Jetson/NUC (Linux, ms) | Raspberry Pi (ms) | Topside PC / PLC |
| **Saha Bakımı** | **Wi-Fi FOTA (Sızdırmazlık Açmadan)** | Ethernet / SSH | Wi-Fi / SSH | Fiber / Bakır Tether |

<details>
<summary><strong>🌐 Ulusal/Küresel Rakip Takımlar ve 30+ Açık Kaynak Referans Deposu (Genişletmek için tıklayın)</strong></summary>

#### 🇹🇷 Ulusal Yarışmalar ve Öne Çıkan Türk Takımları
- **TEKNOFEST & ROKETSAN Su Altı Roket Yarışması:** **İTÜ Sungur** (*Hayalet*, 2026 Türkiye 1.si), **BELUGA FoF** (*SEDASEF*, En Özgün Tasarım), **KGM Kuara SAR** (*Mavzer V2.0*), **BTÜ MATRO** (*Zemheri*), **GAÜN *Tulpar***, **SARATECH**, **Genç Kalyon SAR**, **Kapsül Mavi Roket**, **Falcon SAR**. *(Detaylar: [docs/COMPETITOR_ANALYSIS_2026.md](docs/COMPETITOR_ANALYSIS_2026.md))*
- **TEKNOFEST İnsansız Su Altı Sistemleri (İSS):** *Kapsül Raclab Nova*, *Kılavuz Aura AUV*, *Taluy Dynamics*, **İTÜ AUV**, **İTÜ ROV**, **YTÜ Velaryon**, **ODTÜ**.

#### 💻 Küresel & Ulusal Açık Kaynak Referans Depoları
- **Torpido 6-DoF & GNC:** [cybergalactic/PythonVehicleSimulator](https://github.com/cybergalactic/PythonVehicleSimulator), [FossenHandbook](https://github.com/cybergalactic/FossenHandbook), [smarc-project](https://github.com/smarc-project) (KTH SAM/Lolo), [MBARI LRAUV](https://github.com/mbari-org), [MOOS-IvP](https://github.com/moos-ivp), [COLA2](https://github.com/udg-cirs).
- **STM32 Uçuş Bilgisayarı, ESKF & Roket Balistiği:** [catsystems/cats-embedded](https://github.com/catsystems/cats-embedded), [AltusMetrum/altos](https://github.com/AltusMetrum/altos), [PX4/PX4-ECL](https://github.com/PX4/PX4-ECL), [RocketPy](https://github.com/RocketPy-Team/RocketPy), [OpenRocket](https://github.com/OpenRocket/openrocket).
- **Fizik Simülatörleri & Akustik:** [stonefish](https://github.com/patrykcieslak/stonefish), [BYU-HoloOcean](https://github.com/BYU-HoloOcean), [dave](https://github.com/Field-Robotics-Lab/dave), [itu-auv/teknofest-simulator](https://github.com/itu-auv/teknofest-simulator), [aqua_localization](https://github.com/rsasaki0109/aqua_localization), [HAL-Hydrophone](https://github.com/JohnZacharyNash/HAL-Hydrophone-Acoustic-Localisation).
- **Tüm 110+ Doğrulanmış Kaynak:** [docs/OPEN_SOURCE_RESOURCES_AND_LINKS.md](docs/OPEN_SOURCE_RESOURCES_AND_LINKS.md)

</details>

---

## 📂 Proje Dizin Yapısı

```text
teknofest_su_alti_roket/  (ARAT — YILDIRIM 2027)
├── .github/workflows/ci.yml              # Python (93 test + CLI smoke) & C/C++ Host Test CI hattı
├── docs/
│   ├── ENGINEERING_ANATOMY.md            # Aviyonik, FreeRTOS, DMA ve I2C Kurtarma Mühendislik Anatomisi
│   ├── COMPETITOR_ANALYSIS_2026.md       # Ulusal & Uluslararası Rakip Takım Analizi
│   ├── OPEN_SOURCE_RESOURCES_AND_LINKS.md# 110+ Doğrulanmış Datasheet, Makale ve GitHub Kütüphanesi
│   ├── specs/                            # Resmi Yarışma Şartnameleri
│   └── reports/
│       ├── BASVURU_2027_YILDIRIM.md      # 2027 TEKNOFEST Başvuru Formu Metinleri & Teknik Özet
│       ├── YILDIRIM_ENGINEERING_VERIFICATION_REPORT.md # Otomatik OTR/KTR Mühendislik Doğrulama Raporu
│       ├── OTR/OTR_SABLONU.md            # ARAT — YILDIRIM Ön Tasarım Raporu Şablonu
│       ├── KTR/KTR_SABLONU.md            # ARAT — YILDIRIM Kritik Tasarım Raporu Şablonu
│       └── Final/TEST_VE_FINAL_RAPOR_SABLONU.md
├── firmware/                             # STM32F407VG + FreeRTOS + ESP32-S3 Üretim Kodu
│   ├── include/mission/safe_to_arm.hpp   # C++17 Zero-Alloc yildirim::SafetyInterlock Motoru
│   ├── include/navigation/               # ESKF, PID, X-Rudder Tahsis & gain_scheduler.hpp
│   ├── include/drivers/                  # OS-Agnostic BNO055 & MS5837 + 9-Clock I2C Recovery
│   ├── src/                              # Gatekeeper Task, Software Watchdog, Mission Manager, Bootloader
│   └── esp32_s3_firmware/                # ESP32-S3 Wi-Fi FOTA Web Sunucusu & PSRAM Blackbox
├── src/
│   ├── embedded/main.py                  # YILDIRIM 2027 Non-Blocking Görev FSM'i (60sn Kilit & Pinger)
│   ├── navigation/
│   │   ├── yildirim_gnc.py               # Hıza Uyarlamalı PID (1/v_x²), SensorHealthMonitor & GuidanceStack
│   │   ├── los_guidance.py               # Integral LOS Güdüm, Arıza Toleranslı X-Rudder & Interlock
│   │   ├── acoustic_homing.py            # Mackenzie Ses Hızı & Hidrofon TDoA Yönelim Kestirimi
│   │   └── kalman.py & pid_controller.py # Temel Kalman Filtresi ve PID Referans Modülleri
│   └── gcs/
│       ├── dashboard.py                  # Canlı Web GCS (--6dof) & YILDIRIM Pre-Flight Readiness Paneli
│       ├── preflight_and_analyzer.py     # 6 Maddelik PreflightChecker & Blackbox FlightDebriefAnalyzer CLI
│       ├── blackbox_sim_exporter.py      # 6-DoF → İkili Kara Kutu (<IffffBB) → Debrief Uçtan Uca Hattı
│       ├── fota_protocol.py              # 128-Byte CRC-16-CCITT FOTA Çerçeveleme & Kurtarma Protokolü
│       └── blackbox_parser.py & telemetry.py
├── sim/
│   ├── yildirim_mission_certifier.py     # 4 Senaryolu Deterministik 6-DoF Sertifikasyon Süiti (4/4 PASS)
│   ├── closed_loop_6dof_sim.py           # Kapalı Çevrim 6-DoF SIL Simülatörü (ILOS + X-Rudder + Interlock)
│   ├── six_dof_dynamics.py               # Fossen (2011) 6-DoF Doğrusal Olmayan Hidrodinamik Modeli
│   ├── monte_carlo_runner.py             # Akıntı, İtki Sapması & Arıza Monte Carlo Gürbüzlük Süiti
│   └── mission_simulator.py              # Aşama 1 & Aşama 2 Hızlı Kinematik Görev Simülatörü
├── analysis/
│   ├── power/power_and_thermal_budget.py # 4S Li-Po Enerji, ESR Gerilim Düşümü & Termal Yükselme Analizi
│   ├── hydrostatics/buoyancy_and_trim.py # Sephiye, CG/CB Metasantrik Kararlılık & Balast Trim
│   ├── ballistics/water_exit_and_rocket_trajectory.py # Su-Hava Faz Geçişi & Model Roket Balistiği
│   ├── structural/pressure_hull_thickness.py          # 10m Basınç Gövdesi Gerilme & Burkulma Analizi
│   ├── propulsion/thrust_drag_matching.py             # İtki-Sürüklenme Eşleşmesi
│   ├── cfd/fin_lift_drag_polar.py                     # NACA 0012/0015 Kanatçık Poları & Servo Torku
│   └── scoring/competition_score_calculator.py        # TEKNOFEST Resmi Puanlama & Ebat Bonusu Hesaplayıcı
├── electronics/                          # BOM, Pinout, Güç İzolasyonu ve 4 Katmanlı Marin PCB Kılavuzu
├── design/                               # Myring Gövde Geometrisi, O-Ring ve Kuru Roket Haznesi Tasarımı
├── scripts/                              # build_firmware.py, flash_fota.py, generate_design_report.py
├── media/                                # Nano Banana 16:9 Render'ları, CAD Görselleri & Mühendislik SVG'leri
└── tests/                                # 93 Python Birim Testi + C++17 Firmware Host Testleri (100% Pass)
```

---

## 💻 Hızlı Başlangıç: Simülasyon ve Doğrulama Komutları

Tüm Python simülasyon, analiz ve GCS araçları **sıfır harici bağımlılıkla** (yalnızca Python standart kütüphanesi) çalışır:

```bash
# 1. Tüm Python birim testlerini çalıştırma (93/93 PASS)
python -m unittest discover tests -v

# 2. YILDIRIM 6-DoF Deterministik Görev Sertifikasyonu (4/4 CERTIFIED)
python sim/yildirim_mission_certifier.py

# 3. 4S Li-Po Güç Bütçesi, ESR Gerilim Düşümü ve Sızdırmaz Tüp Termal Analizi
python analysis/power/power_and_thermal_budget.py

# 4. Ön Uçuş Hazırlık Kontrolü, 6-DoF Kara Kutu Hattı ve Gömülü FSM CLI
python src/gcs/preflight_and_analyzer.py --demo
python src/gcs/blackbox_sim_exporter.py --stage 2
python src/embedded/main.py --stage 2 --fast

# 5. Otomatik OTR/KTR Mühendislik Doğrulama Raporu Üretimi
python scripts/generate_design_report.py --write-default

# 6. Canlı Web GCS Telemetri Paneli (http://localhost:8080) — gerçek 6-DoF fizik için --6dof
python src/gcs/dashboard.py --6dof

# 6. Diğer Mühendislik Analiz ve Simülasyon Modülleri
python sim/closed_loop_6dof_sim.py
python sim/monte_carlo_runner.py
python analysis/hydrostatics/buoyancy_and_trim.py
python analysis/ballistics/water_exit_and_rocket_trajectory.py
python analysis/structural/pressure_hull_thickness.py
python analysis/propulsion/thrust_drag_matching.py
python analysis/cfd/fin_lift_drag_polar.py
python analysis/scoring/competition_score_calculator.py
python src/navigation/acoustic_homing.py
```

---

## 🏆 Mühendislik Karnesi (Tüm Takımlar İçin Do's & Don'ts)

| ✅ Yapılması Gerekenler (Do's) | ❌ Kaçınılması Gerekenler (Don'ts) |
| :--- | :--- |
| **Sensör Birleştirme:** Tüm sensörleri tek IO task'ında toplayıp lock-free/queue yapısıyla dağıtmak. | **Over-Tasking:** Her sensör için ayrı FreeRTOS task'ı açıp işlemciyi context-switch yüküne boğmak. |
| **Zero-Allocation C++:** ESKF, PID ve `SafetyInterlock` katmanlarında dinamik heap (`malloc`/`new`) kullanmamak. | **Heap Fragmentation:** Gerçek zamanlı kontrol döngülerinde `std::vector`/dinamik bellek ayırmak. |
| **I2C 9-Clock Kurtarma:** Tuzlu su/EMI kaynaklı hat kilitlenmelerinde donanımsal SCL kurtarma eklemek. | **Bloklayan HAL Çağrıları:** `HAL_I2C_Mem_Read` ile zaman aşımı olmadan ana görev döngüsünü kilitlemek. |
| **Hıza Uyarlamalı Kontrol:** Fin otoritesini $1/v_x^2$ ölçeğiyle planlayıp anti-windup uygulamak. | **Sabit Kazanç Varsayımı:** Havuz hızında ayarlanan sabit PID ile yüksek hızda yunuslama yapmak. |
| **Donanımsal Zaman Ölçümü:** Gerçek `dt` değerini donanımsal timer ile ölçmek ve Watchdog ile izlemek. | **Sabit `vTaskDelay` Güveni:** `dt`'nin her döngüde kusursuz sabit kaldığını varsaymak. |

---

## 🤝 Katkıda Bulunma ve Lisans

Bu açık kaynaklı depo; **ARAT Takımı**'nın **YILDIRIM** 2027 Su Altı Roketi mühendislik altyapısını barındırmanın yanı sıra su altı otonomisi ve roket teknolojileri üzerine çalışan tüm takımların, öğrencilerin ve araştırmacıların ortak gelişimine açıktır. Katkıda bulunmak için Pull Request açabilir veya Issue başlatabilirsiniz.

Bu proje **[MIT Lisansı](LICENSE)** altında lisanslanmıştır.

---

<div align="center">
  <b>Designed for Reliability, Engineered for the Deep.</b><br>
  <b>ARAT Takımı — YILDIRIM</b> &nbsp;|&nbsp; Tüm <b>TEKNOFEST &amp; ROKETSAN Su Altı Roketi</b> Takımlarına Başarılar Dileriz! 🚀🌊
</div>

<h3 align="center">TEKNOFEST Projesi</h3>

---

<!-- ARAT-DYNAMICS-BRAND -->
<div align="center">

<h3>⚡ YILDIRIM — OTONOM SU ALTI ROKETİ — TEKNOFEST</h3>

<p>
  <i>Millî Teknoloji Hamlesi yolunda, yerli ve milli teknolojinin öncü projesi. 🇹🇷</i>
</p>

<p>
  <a href="https://github.com/ARAT-DYNAMICS">
    <img src="https://img.shields.io/badge/ARAT_DYNAMICS-ENGINEERING-0B1F3A?style=for-the-badge" alt="Arat Dynamics Engineering" />
  </a>
  <a href="https://github.com/bahattinyunus/teknofest-su-alti-roketi-yildirim#readme">
    <img src="https://img.shields.io/badge/TEKNOFEST-%C4%B0DA-C8102E?style=for-the-badge" alt="TEKNOFEST: TEKNOFEST" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/OPEN_SOURCE-ARAT_DYNAMICS-1E293B?style=for-the-badge" alt="Open source by Arat Dynamics" />
  </a>
</p>

<p>
  <strong>Building What Comes Next</strong><br/>
  <sub>Tasarım &amp; Mühendislik: <a href="https://github.com/ARAT-DYNAMICS"><strong>Arat Dynamics</strong></a> &nbsp;·&nbsp; <a href="https://github.com/bahattinyunus"><strong>Bahattin Yunus ÇETİN</strong></a></sub>
</p>

<p>
  <sub><a href="https://github.com/bahattinyunus/teknofest-su-alti-roketi-yildirim#readme">↑ Başa Dön</a></sub>
</p>

</div>
<!-- /ARAT-DYNAMICS-BRAND -->
