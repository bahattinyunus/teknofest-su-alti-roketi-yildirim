# 2027 TEKNOFEST Su Altı Roket Yarışması Başvuru Dokümanı

- **Yarışma:** 2027 TEKNOFEST Su Altı Roket Yarışması
- **Kategori:** Temel Görev Kategorisi
- **Takım Adı:** ARAT
- **Proje Adı:** YILDIRIM

---

## 1. Proje Başlığı

**Önerilen Başlık:**
> **YILDIRIM: Otonom Torpido Formlu Su Altı Roketi ve Satha Çıkışlı Roket Fırlatma Sistemi**

**Alternatif Kısa Başlıklar:**
- **YILDIRIM – Otonom Su Altı Roket Sistemi**
- **YILDIRIM: Hidrodinamik Kontrollü Otonom Su Altı Roketi**

---

## 2. Proje Açıklaması

### Detaylı Sürüm (Önerilen)
> **YILDIRIM**, ARAT takımı tarafından 2027 TEKNOFEST Su Altı Roket Yarışması Temel Görev Kategorisi kapsamında geliştirilen, düşük sürüklenme katsayısına sahip Myring torpido formlu, tam otonom yerli ve millî bir su altı roket sistemidir. 800 mm boy ve 150 mm çap zarfı içerisinde, 10 metre derinlik basıncına dayanıklı IP68 sızdırmaz gövde mimarisiyle tasarlanan araç; net torku dengeleyen kuyruk itki sistemi ve X-Rudder dizilimli 4 adet aktif kontrol kanatçığı sayesinde yüksek hidrodinamik kararlılıkla manevra yapabilmektedir.
>
> Sistemin aviyonik mimarisi, FreeRTOS üzerinde deterministik çalışan STM32F407VG tabanlı uçuş kontrol bilgisayarı ile 9-DoF IMU ve yüksek hassasiyetli derinlik/basınç sensörü verilerini birleştiren Hata Durumlu Kalman Filtresi (ESKF) seyrüsefer algoritmasına dayanmaktadır. Kablosuz yazılım güncelleme (FOTA) ve yüksek frekanslı kara kutu (blackbox) kaydı sağlayan ESP32-S3 yardımcı birimi sayesinde gövde sızdırmazlığı bozulmadan saha bakım ve test süreçleri yürütülebilmektedir. YILDIRIM; su altı otonom seyir ve 180° dönüş görevlerinin yanı sıra dinamik yunuslama manevrasıyla satha çıkış, enerjik madde içermeyen mekanik kapak ayırma ve kuru haznedeki model roketin güvenli otonom ateşlenmesi görevlerini yüksek emniyet standartlarıyla icra etmek üzere geliştirilmektedir.

### Kısa Sürüm (Karakter Sınırı Olan Alanlar İçin)
> **YILDIRIM**, ARAT takımı tarafından 2027 TEKNOFEST Su Altı Roket Yarışması Temel Görev Kategorisi için geliştirilen, Myring torpido formlu ve X-Rudder 4 kanatçıklı tam otonom su altı roketidir. STM32F407VG (FreeRTOS) uçuş bilgisayarı, ESKF sensör füzyonu ve ESP32-S3 tabanlı FOTA/kara kutu mimarisiyle donatılmıştır. 10 m derinliğe dayanıklı sızdırmaz gövdesiyle otonom seyir, 180° dönüş, yunuslama ile satha çıkış, enerjik maddesiz kapak açma ve model roketin güvenli otonom ateşlenmesi görevlerini icra etmektedir.

---

## 3. Teknik Özet

| Alt Sistem | Tasarım / Seçim |
| :--- | :--- |
| **Gövde Formu & Ebatlar** | Myring torpido gövde ($\le 800\text{ mm}$ boy $\times \le 150\text{ mm}$ çap) |
| **Basınç & Sızdırmazlık** | 10 m derinlik dayanımı, IP68 bağlantılar, O-ring sızdırmazlık, $FOS \ge 1.5$ |
| **İtki & Yönelim** | Net torku dengeleyen kuyruk itki sistemi + 4 adet aktif X-Rudder kontrol kanatçığı |
| **Ana Uçuş Bilgisayarı** | STM32F407VG (168 MHz ARM Cortex-M4F, FreeRTOS + DMA Gatekeeper) |
| **Seyrüsefer & Füzyon** | BNO055 (9-DoF IMU) + MS5837 (Derinlik/Basınç) + Zero-Allocation ESKF |
| **FOTA & Telemetri** | ESP32-S3 Wi-Fi kablosuz güncelleme ve yüksek frekanslı kara kutu (blackbox) |
| **Faydalı Yük & Güvenlik** | Kuru model roket haznesi, enerjik maddesiz mekanik kapak açma, çoklu Safe-to-Arm kilidi |

---

## 4. Başvuru Öncesi Kontrol Listesi
- [ ] **Takım Bilgilerim** bölümündeki takım eğitim seviyesi ve okul bilgileri güncel.
- [ ] Takımdaki tüm üyelerin profillerindeki eğitim seviyesi ve okul bilgileri güncel.
- [ ] **TEKNOFEST Yarışmalarına Daha Önce Katıldınız mı?** sorusu yanıtlandı.
- [ ] 2027 TEKNOFEST Su Altı Roket Yarışması şartname onayı işaretlendi.
- [ ] T3 Vakfı akademik yayın bildirim onayı işaretlendi.
