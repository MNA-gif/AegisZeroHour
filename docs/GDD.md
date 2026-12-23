# AEGIS: ZERO HOUR — Oyun Tasarım Dokümanı (GDD) v2.0

> **Motor:** Unreal Engine 5 (projede kullanılan güncel kararlı sürüm, en az 5.4)
> **Tür:** Yüksek tempolu taktiksel boomer-shooter / aksiyon FPS
> **Hedef süre:** ~90 dakika (5 bölüm × ~18 dakika, "Operatör" zorluğunda ilk oynanış)
> **Platform:** PC (birincil), konsol uyumlu girdi şeması
> **Dil:** Türkçe (birincil ses ve metin), İngilizce (ikincil)
> **Doküman durumu:** Kanonik kaynak. Kod, veri ve içerik bu dokümanla çelişirse bu doküman esas alınır.

---

## 0. BU DOKÜMAN NASIL OKUNUR (Claude Code ve ekip için)

### 0.1 Direktif dili
Doküman boyunca şu etiketler kullanılır. Uygulayıcı (insan ya da yapay zekâ) bunları sözleşme gibi okur:

| Etiket | Anlamı |
|---|---|
| **[ZORUNLU]** | Tartışmasız uygulanır. Değiştirmek için dokümanın güncellenmesi gerekir. |
| **[ÖNERİLEN]** | Varsayılan yaklaşım. Daha iyi bir teknik çözüm varsa değiştirilebilir, gerekçesi PR açıklamasına yazılır. |
| **[YASAK]** | Kesinlikle yapılmaz. |
| **[AYAR]** | Sayısal değer başlangıç noktasıdır; koda gömülmez, Data Asset / Data Table içinde tutulur ve oyun testiyle ayarlanır. |
| **[GİZLİ]** | Yalnızca geliştirici bilgisi. Oyuncuya görünen hiçbir metne, asset adına veya mağaza sayfasına sızmaz (bkz. Bölüm 3). |

### 0.2 Terim sözlüğü
| Terim | Tanım |
|---|---|
| **Gölge Rotası** | Bir bölgeyi alarm çalmadan geçmeyi sağlayan gizlilik katmanı. |
| **Fırtına Rotası** | Aynı bölgenin açık çatışma katmanı (arena). |
| **Arena** | Kapıları kilitlenen, AI Director tarafından dalga dalga düşman gönderilen kapalı çatışma alanı. |
| **Glory Kill / İnfaz** | Sendeleyen düşmana yakın mesafeden yapılan, kaynak düşüren birinci şahıs bitiriş hareketi. |
| **Chrono-Reflex** | Zırhın nöral hızlandırıcısı: dünya yavaşlar, oyuncu normal hızda kalır. |
| **Overdrive** | Yalnızca Bölüm 5'te, Emre'nin ölümünden sonra açılan öfke modu. |
| **Tezgâh** | Aegis Saha Üretim Tezgâhı. Yükseltmelerin satın alındığı güvenli nokta. |
| **Nano-Alaşım** | Silah modifikasyonu para birimi. |
| **Biyo-Polimer** | Zırh modifikasyonu para birimi. |
| **Biyo-Jel** | Can toplanabiliri. |
| **Telegraph** | Düşmanın saldırıdan önce verdiği görsel/işitsel uyarı. |
| **Beat** | Tempo akışındaki tek bir oynanış/anlatı birimi. |

### 0.3 Orijinal taslağa göre eklenen ve düzeltilenler
- Tüm hareket, savaş, gizlilik, ganimet ve ekonomi sistemleri sayısal parametrelerle tanımlandı.
- Can/zırh modeli, mühimmat havuzları, silah taşıma kuralları ve silah değiştirme eklendi (orijinalde yoktu).
- HL-07 "Vektor" ve ARC-9 "Singularity" için eksik olan tezgâh modları tanımlandı.
- Tezgâh ekonomisi gerçek maliyetlerle hesaplandı (%60 kıtlık kuralı matematiksel olarak sağlandı).
- Her bölüm için dakika dakika tempo tablosu, bölge direktifleri ve kabul kriterleri yazıldı.
- İsimsiz bosslara (Bölüm 3 ve 4) isim, kimlik ve faz tasarımı verildi; tüm bossların faz yapısı ayrıntılandırıldı.
- Overdrive modu mekanik olarak tanımlandı.
- Emre'nin yoldaş yapay zekâsı tanımlandı.
- **Gizli final:** Dr. Kerem Kaya'nın gerçek yüzü ve oyuna yerleştirilecek, inkâr edilebilir ipuçları sistemi tasarlandı (Bölüm 3).
- Ses, müzik, HUD, erişilebilirlik, zorluk, kayıt sistemi, teknik mimari, klasör yapısı, adlandırma kuralları ve geliştirme yol haritası eklendi.
- Tutarsızlık düzeltmesi: "AK-74M … AK-47 platformu" ifadesi "AK platformu" olarak birleştirildi.

---

## 1. OYUN ÖZETİ

### 1.1 Tek cümlelik özet
Dünyanın en gelişmiş muharebe zırhını giyen bir özel operasyon lideri, kaçırılan çocukluk arkadaşını kurtarmak için beş kıtaya yayılmış bir biyoteknoloji kartelinin tesislerini yerle bir eder. Her adımda kendisine ihanet edildiğini öğrenir, ama en büyük ihaneti hiç öğrenmez.

### 1.2 Tasarım sütunları
Her tasarım kararı bu dört sütundan en az birine hizmet etmelidir. Hiçbirine hizmet etmeyen özellik kapsamdan çıkarılır.

1. **Zırhı Hisset:** Oyuncu her saniye prototip bir zırhın içinde olduğunu hisseder: ağırlık, hidrolik, titanyum, vizör.
2. **Momentum Hayattır:** Durmak ölümdür. Kaynak döngüsü, hareket ve düşman yapay zekâsı oyuncuyu hareket etmeye zorlar.
3. **İki Yol, Tek Hedef:** Her bölge gizlice ya da kaba kuvvetle geçilebilir. İki yol da ödüllendirilir, ikisi de eşit derecede "doğru" yoldur.
4. **Güvenme:** Anlatı, oyuncunun güvendiği her sesi tek tek çürütür. Sonuncusunu ise yalnızca oyuncuya, hiçbir açıklama yapmadan gösterir.

### 1.3 Referanslar (his ve ritim için; içerik kopyalanmaz)
| Referans | Alınan öğe |
|---|---|
| Doom Eternal | Kaynak döngüsü, glory kill, arena kilitleme |
| Ultrakill | Hareket hızı, kayma/zıplama zincirleri, stil hissi, bölüm atmosferleri |
| Trepang2 / F.E.A.R. | Bullet-time, yakın dövüş vahşeti, düşman taktikleri |
| Half-Life 2 | Fizik tabanlı yerçekimi silahı hissi |
| The Last of Us | Kıt kaynakla tezgâh yükseltmesi |
| Dishonored / Deus Ex | Paralel gizlilik ve çatışma rotaları |

### 1.4 Kapsam sınırları [ZORUNLU]
- Tek oyunculu, doğrusal, 5 bölüm. Açık dünya yok.
- Çok oyunculu, mikro ödeme, sezon sistemi yok.
- **[YASAK]** Duvar koşusu, kanca (grappling hook), araç sürme eklenmez. Hareket seti Bölüm 4.2'de tanımlıdır ve kapalıdır.
- Post-credits sahnesi ve devam oyunu teaser'ı yok (Bölüm 3.4).

---

## 2. EVREN VE KARAKTERLER

### 2.1 İki şirketin savaşı
**Aegis Bio-Dynamics (oyuncunun tarafı)**
Afet bölgeleri için temiz füzyon mikro-reaktörleri ve sinir sistemi hasarlı siviller için ticari olmayan biyonik protezler üreten etik teknoloji kuruluşu. Askeri birimi, kendi teknolojisini korumak için kurulmuş küçük bir özel operasyon kanadıdır. Görsel dil: mat grafit, buz mavisi aksanlar, minimal köşeli logo (kalkan + yörünge halkası).

**Helios Global Relief (rakip)**
Dışarıya "ücretsiz akıllı mülteci şehirleri ve insani yardım" sunan bir hayır kurumu gibi görünür. Gerçekte kaçırdığı insanların sinir haritalarını çıkarır ve karaborsaya itaatkâr sibernetik süper askerler üretir. Görsel dil: beyaz, altın, güneş diski logosu, sıcak ve "güven veren" tipografi. Kurumsal slogan: **"HELIOS: İNSANLIK İÇİN GELECEK."**

> **Görsel kural [ZORUNLU]:** Helios'un her tesisinde dışarıya dönük "yardım" yüzü (afişler, karşılama holleri, çocuk çizimleri, bağış panoları) ile içerideki vahşet aynı karede görünmelidir. Bu çelişki oyunun ana görsel temasıdır.

### 2.2 Karakter kadrosu

#### Kaelen "Vanguard" Yılmaz — Oyuncu karakteri
- **Rol:** Aegis özel operasyon birimi lideri. MK-IX "Valkyrie" dış iskeletini kullanır.
- **Kişilik:** Soğukkanlı, profesyonel, az konuşur. Duygusunu cümleleriyle değil eylemleriyle gösterir. Kerem'e kayıtsız şartsız bağlıdır.
- **Ses yönlendirmesi:** Alçak, sakin, yorgun. Asla bağırmaz; tek istisna Emre'ye "Bekle!" diye seslendiği an.
- **Oynanıştaki karşılığı:** Savaş sırasında kısa replikler (en fazla 4 kelime). Telsiz konuşmalarında Vural'a karşı giderek soğuyan bir ton.
- **Görünüş:** Oyuncu yalnızca ellerini, kollarını ve sinematiklerde zırhlı silüetini görür. Kask hiçbir zaman çıkarılmaz. **[ZORUNLU]**: Kaelen'in yüzü oyunda hiç gösterilmez.

#### Dr. Kerem Kaya — "Esir müttefik"
- **Oyuncunun bildiği:** Aegis'in baş nöral şifreleme mimarı ve Kaelen'in çocukluk arkadaşı. Helios'un insan deneylerini kanıtlayan kara kaplı veri defterini ele geçirdiği için kaçırıldı. Helios, zihnindeki şifreleme anahtarlarını almak istiyor.
- **Görünüş:** İnce, gözlüklü, sakin. Sol şakağında küçük bir nöral port (Aegis'in deneysel arayüzü; açıklaması: "kendi üzerinde test ettiği prototip").
- **Ekrandaki varlığı:** Fiziksel olarak yalnızca finalde görünür. Öncesinde fotoğraflar, eski ses kayıtları ve Kaelen'in vizöründeki görev dosyası aracılığıyla vardır.
- **Gerçek yüzü:** Bkz. Bölüm 3 **[GİZLİ]**.

#### Komutan Vural "Demir" Akın — Hain komutan
- **Rol:** Aegis saha operasyonları direktörü. Görev boyunca telsizdeki ses.
- **Kişilik:** Ağzı bozuk, sürekli sigara içen, sert bir eski asker. Telsizde çakmak sesi ve öksürük her brifingin ses imzasıdır.
- **Gerçek:** Helios'tan aldığı 50 milyon dolar karşılığında Kaelen'e sahte ya da gecikmeli istihbarat verir, onu tuzaklara yollar. Amacı Kerem'in zihninin kırılması için zaman kazanmaktır.
- **Ses yönlendirmesi (bölümlere göre ton eğrisi):**
  | Bölüm | Ton |
  |---|---|
  | 1 | Sıcak, küfürlü, babacan |
  | 2 | Küfürlü ama acele ettiren |
  | 3 | Gergin, savunmacı, Emre'ye sert |
  | 4 | Soğuk, kısa, duygusuz |
  | 5 | Maske düşmüş, alaycı, kibirli |

#### Emre "Spark" Soylu — Çaylak müttefik
- **Rol:** 21 yaşında, idealist ve tezcanlı operasyon uzmanı. Bölüm 1 sonunda Kaelen'e atanır.
- **Kişilik:** Konuşkan, heyecanlı, espri yapmaya çalışır ama tutmaz. Kaelen'e "abi" der. Öfkesini kontrol edemez.
- **Oynanıştaki karşılığı:** Hacker ve destek yoldaşı (bkz. 4.13). Bölüm 5'te ölür.
- **Duygusal yay:** Bölüm 2: hayranlık → Bölüm 3: şüphe → Bölüm 4: öfke → Bölüm 5: fedakârlık.
- **[ZORUNLU]** Emre'nin oyuncuyu sevdirmesi gerekir. Her bölümde en az 2 adet bağlamsal, esprili ya da insani replik (soğuktan şikâyet, yeni silaha hayranlık, annesine söz verdiği bir şey, Kaelen'in az konuşmasıyla dalga geçme).

#### Victor Sterling — Ana kötü / final boss
- **Rol:** Helios Global Relief CEO'su.
- **Kişilik:** Sakin, kibar, megaloman. İnsanlığın "zorla evrimleştirilmesi" gerektiğine inanan elitist bir teknoloji baronu. Asla bağırmaz.
- **Görünüş:** Beyaz takım, altın yaka iğnesi (güneş diski). Final savaşında Seraphim-01 zırhının içindedir.

#### Yan karakterler (yeni)
| Karakter | Bölüm | Rol |
|---|---|---|
| Kaptan "Kanca" Malik | 1 | Liman kartelinin elebaşı. Sol kolu sibernetik kanca. Boss. |
| Warden Frost | 2 | Sibirya tesis şefi. Kriyojenik ağır zırh. Boss. |
| Kazı Komutanı Rourke Haddad | 3 | Gobi kazı alanı komutanı. "Matkap-Kolos" mekanize zırhı. Boss. |
| Başhekim Dr. Aurelia Venn | 4 | Biyo-laboratuvar başhekimi. İkiz muhafızları Kastor ve Polluks bosstur. Kendisi savaşmaz. |

---

## 3. ANLATI MİMARİSİ VE "SESSİZ GERÇEK" PROTOKOLÜ [GİZLİ]

> Bu bölüm yalnızca geliştirici bilgisidir. Buradaki hiçbir ifade oyuncuya görünen metne girmez.

### 3.1 Gerçek hikâye (oyunda hiçbir zaman anlatılmaz)
Dr. Kerem Kaya kaçırılmadı. **Kendini kaçırttı.**

Kerem, Helios'un nöral itaat programının ("Seraphim Protokolü") asıl mimarıdır. Victor Sterling yalnızca para ve yüzdür; Vural ise Sterling için çalıştığını sanan bir piyondur. Kerem'in planı:
1. Kaçırılma süsü vererek Aegis'ten çıkmak ve şifreleme anahtarlarını Helios sistemlerine **gönüllü olarak** yüklemek.
2. Kaelen'i, giydiği MK-IX Valkyrie zırhıyla Helios'un tesislerine tek tek çekmek. Valkyrie'nin nöral hızlandırıcısı (Chrono-Reflex) her çatışmada savaş verisi üretir ve bu veri Helios sunucularına sızdırılır. Kaelen, farkında olmadan Seraphim Protokolü'nün eğitim verisini üretmektedir.
3. Planın sonunda Sterling'i ve Vural'ı, yani kendisi ile mutlak kontrol arasındaki iki adamı, Kaelen'in eliyle ortadan kaldırmak.
4. "Kurtarılmış kahraman" olarak Aegis'e geri dönmek. Artık Helios'un başsız kalan ağı onun, Aegis'in teknolojisi de elinin altındadır.

Kaelen bunların hiçbirini öğrenmez. Oyun da söylemez.

### 3.2 Protokolün kuralları [ZORUNLU]
1. **Hiçbir oyuncu yüzü metin bunu söylemez.** Altyazı, diyalog, kodeks, ses kaydı, başarım adı/açıklaması, yükleme ekranı ipucu, menü, mağaza açıklaması, fragman metni, credits. Hiçbir yerde "Kerem hain", "Kerem planladı", "ihanet" gibi bir ifade Kerem'le ilişkilendirilmez.
2. **Her ipucu inkâr edilebilir olmalıdır.** Her ipucunun, oyuncunun o an kabul edeceği masum bir açıklaması bulunur (genelde "Vural'ın işi" ya da "Helios onu uyuşturdu").
3. **Kaelen hiç şüphelenmez.** Kaelen'in hiçbir repliği, bakışı ya da duraksaması Kerem'e yönelik şüphe göstermez.
4. **İpuçlarının çoğu isteğe bağlıdır.** Zorunlu yoldaki ipuçları en fazla 4 tanedir; geri kalanı keşif ile bulunan toplanabilir kayıtlardadır. İlk oynanışta oyuncu finale kadar hiçbir şey fark etmemelidir. İkinci oynanışta her şey yerine oturmalıdır.
5. **Final yalnızca bir yüz ifadesi ve bir gülüştür.** Açıklama yok, flashback yok, montaj yok.
6. **Sızıntı önleme (datamining):** Twist'e ait assetler, ses dosyaları ve string anahtarları nötr kod adı **"LANTERN"** ile adlandırılır. Örnek: `LS_Ch5_Outro_Lantern`, `SFX_VO_Lantern_Final`. **[YASAK]**: `Betrayal`, `Traitor`, `Hain`, `Villain` gibi kelimeler Kerem'le ilgili hiçbir asset adında, yorum satırında veya string anahtarında kullanılmaz.
7. **Post-credits sahne yok.** Gülüş son karedir.

### 3.3 İpucu dağılım tablosu
| # | Bölüm | Konum / Tetikleyici | İpucu | Masum açıklama (oyuncunun düşüneceği) | Zorunlu yolda mı? |
|---|---|---|---|---|---|
| L1 | 1 | Kuru Havuz ofis "hücresi" | Masada **iki** fincan var. Biri dumanı tüten kahve, diğeri yarım içilmiş çay. İki sandalye karşılıklı duruyor. Hücrede kelepçe, zincir ya da kayış yok. | Sorgulamışlar. | Evet |
| L2 | 1 | Aynı oda, yer | Sürüklenme izleri var, ama yanında düzenli adımlarla yürüyen tek kişilik ayakkabı izleri de görülüyor (ıslak zeminde parlak decal). Kara kaplı defterin durduğu raf boş ve tozsuz; defter özenle alınmış. | Taşıyanlardan birinin izi. Defteri Helios aldı. | Evet (izler); isteğe bağlı (raf) |
| L3 | 1 | Malik sorgusu | Malik acı içinde: *"Ben sadece paketi taşıdım! Paket… paket kendi yürüdü be!"* Kaelen basıncı artırır, Malik Sibirya'yı itiraf eder. | Kerem uyuşturulmuştu, ayaktaydı. | Evet |
| L4 | 2 | Kapsül terminali (isteğe bağlı okuma) | Acil tahliye protokolünün yetki kodu: `YETKİ: KK-0 // MANUEL`. Hiçbir karakter yorum yapmaz. | Anlamsız bir Helios kodu. | Hayır |
| L5 | 2 | Bölüm sonu, Emre | *"Sanki geleceğimizi biliyorlarmış gibi!"* | Vural sızdırıyor (doğru, ama eksik). | Evet |
| L6 | 3 | Sunucu tapınağı, isteğe bağlı terminal | Şifre anahtarı aktarım günlüğü: `ÇIKARIM YÖNTEMİ: — // OTURUM: KULLANICI TARAFINDAN AÇILDI`. Hemen altında: `TELEMETRİ AKIŞI: VALKYRIE-MK9 // AKTİF`. | Helios zırhı izliyor, bir şeyi kırmışlar. | Hayır |
| L7 | 3 | Toplanabilir holo-kayıt "Gözlem 14" | Bozuk görüntü: Kerem bir teknisyenle konuşuyor, ses bozuk. Kerem'in duruşu rahat, eli teknisyenin omzunda. Kayıt 3 saniye sonra kesilir. | Onu ikna etmeye çalışıyordu / zorlanıyordu. | Hayır |
| L8 | 3 | Geçiş sahnesi | Kaelen, Vural'ın uydu sinyalinin Helios merkeziyle eşleştiğini görür. Taramada **ikinci, tanımsız bir röle** de aynı anda ping atar; Kaelen bunu görmezden gelir. | Helios'un yedek ağı. | Evet (ekranda yarım saniye) |
| L9 | 4 | Ameliyathane | Kerem'in koltuğu sıcak. Kayışlar kesilmemiş ya da koparılmamış: tokaları **içeriden** açılmış. Koltuk monitöründe son satır bir an görünür: `BİLİNÇ: TAM`. Sonra ekran kararır. | Helios onu acele taşıdı. | Evet (kayışlar); kısmen (monitör) |
| L10 | 4 | Başhekim Venn'in ofisi | Venn, tek bir nöral aşırı yüklemeyle ölmüş halde bulunur. Terminalinde ölümünden 4 dakika önce gelen tek satırlık mesaj: `Prosedür tamamlandı. Tahliye onaylandı. Teşekkürler, Aurelia.` Gönderen alanı boştur. | Helios tanıkları temizliyor. | Hayır |
| L11 | 5 | Vural'ın ölümü | Kaelen infazı yaparken Vural kanlar içinde güler: *"Hâlâ… anlamadın, değil mi…"* Cümle infazla kesilir. | Vural son ana kadar alay ediyor. | Evet |
| L12 | 5 | Sterling'in giriş tiradı | *"Bu tahtı ben inşa etmedim, Kaelen. Ben yalnızca oturmayı bekledim."* | Sterling kibirli bir CEO. | Evet |
| L13 | 5 | Sterling'in ölümü | Kokpit söküldüğünde Sterling'in son bakışı Kaelen'e değil, nöral tahttaki Kerem'e kayar. Dudakları "Sen…" der; ses gelmez. | Kerem'e son kez tehdit. | Evet |
| L14 | 5 | Final diyalog | Kerem: *"Emre… o nerede?"* **Kerem, Emre ile hiç tanışmadı.** Emre, Kerem kaçırıldıktan sonra atandı. Kaelen'in bunu fark etmesine izin verilmez. | Kaelen telsizde bahsetmiştir. | Evet |
| L15 | 5 | Final, son kare | Kerem'in yüzü, nöral port, gülüş (bkz. 7.5.9). | — | Evet |

> **Uygulama notu:** L14 oyunun en güçlü ipucudur. **[ZORUNLU]** Hiçbir sinematikte, telsizde ya da kayıtta Kerem'in Emre'yi tanıyabileceği bir bağlam kurulmaz. Emre'nin adı Kerem'in yanında hiçbir zaman anılmaz.

### 3.4 Credits kuralları
- Credits, gülüşün ortasında yapılan sert kesmeden sonra **0,5 saniye tam sessizlik** ve siyah ekranla başlar.
- Credits müziği hüzünlü bir piyano-yaylı parçadır (Emre ve "eve dönüş" temasının varyasyonu). Oyuncu duygusal kapanışı yaşamış sanır; gülüşün yarattığı rahatsızlık bu müzikle çelişir. Bu bilinçli bir tercihtir.
- Credits'te özel teşekkür, "anısına" ya da karakterlere ithaf satırı yoktur (Emre'ye ithaf bile yoktur; duygu manipülasyonu yapılmaz).
- Credits bittikten sonra ana menüye dönülür. Ana menünün arka planı, oyun bitirildikten sonra değişir: Helios kulesi, gün batımında, boş. Tepedeki holografik tabela artık **"AEGIS"** logosunu göstermektedir. Açıklama yok. **[ZORUNLU]** Bu, protokolün izin verdiği tek oyun sonrası ipucudur.

---

## 4. ÇEKİRDEK OYNANIŞ MEKANİKLERİ

### 4.1 Kontroller (Enhanced Input)
Tüm girdiler `IMC_Default` (yürüyüş/savaş), `IMC_Cinematic` (yalnızca atla / basılı tut etkileşimleri) ve `IMC_Menu` bağlamlarında tanımlanır. Tüm tuşlar yeniden atanabilir. **[ZORUNLU]**

| Eylem | Klavye/Fare | Gamepad | Input Action |
|---|---|---|---|
| Hareket | WASD | Sol çubuk | `IA_Move` |
| Bakış | Fare | Sağ çubuk | `IA_Look` |
| Zıpla / Çift zıpla | Space | A / Çarpı | `IA_Jump` |
| Kay / Çömel / Havadayken Hidrolik Çakılma | Ctrl | B / Daire | `IA_Slide` |
| Dash | Shift | LB / L1 | `IA_Dash` |
| Birincil ateş | Sol tık | RT / R2 | `IA_Fire` |
| Nişan (her silahta, §21.4) | Sağ tık | LT / L2 | `IA_AltFire` |
| Silahın özel gücü (§21.4) | C / orta tık | D-pad yukarı | `IA_Special` |
| Silahı incele (§21.4) | T | D-pad sol | `IA_Inspect` |
| Şarjör değiştir | R | X / Kare | `IA_Reload` |
| İnfaz / Gizli öldürme / Etkileşim | F | Sağ çubuk tıklama | `IA_Execute` |
| Etkileşim (basılı tut) | E | Y / Üçgen | `IA_Interact` |
| Chrono-Reflex | Q | RB / R1 | `IA_Chrono` |
| Silahlar | 1 = ilk silah, 2 = tabanca, 3 = plazma kılıcı, 4–7 = toplanan diğer silahlar (§20.3) | D-pad + silah çarkı | `IA_WeaponSlot` |
| Silah çarkı | Tab (basılı) | Y (basılı) | `IA_WeaponWheel` |
| Susturucu tak/çıkar | V | D-pad aşağı (basılı) | `IA_ToggleSuppressor` |

### 4.2 Hareket sistemi
**[ÖNERİLEN]** Özel bir `UAegisCharacterMovementComponent` yazılır. Kayma ve dash için özel hareket modları (`CMOVE_Slide`, `CMOVE_Dash`) tanımlanır. Tüm değerler `DA_MovementTuning` içindedir **[AYAR]**.

| Parametre | Değer | Not |
|---|---|---|
| Koşu hızı (varsayılan) | 950 cm/s | Yürüme modu yok. Oyuncu her zaman koşar. |
| Gizli yürüyüş (çömelme) | 400 cm/s | Ses yarıçapı %25'e düşer. |
| Yer ivmesi | 6000 cm/s² | Anında tepki hissi. |
| Hava kontrolü | 0,65 | Havada yön değiştirme oranı. |
| Coyote time | 0,12 sn | Kenardan düştükten sonra zıplama hakkı. |
| Zıplama tamponu | 0,10 sn | Yere değmeden önceki zıplama basışı saklanır. |
| 1. zıplama Z hızı | 480 cm/s | |
| 2. zıplama Z hızı | 560 cm/s | Dikey hızı sıfırlayıp üzerine ekler. Zırh iticisinden mavi itki parlaması ve "tısss" sesi çıkar. |
| Tırmanma (mantle) | El hizasından 120 cm yukarıya kadar otomatik | 0,35 sn'lik animasyon. Silah aşağı iner. |

**Kayma (Slide):**
- Girme koşulu: yatay hız ≥ 600 cm/s iken `IA_Slide`.
- Giriş anında +350 cm/s ani itki.
- Düz zeminde sürtünme çok düşüktür; kayma, tuş basılı tutulduğu ve hız ≥ 350 cm/s olduğu sürece devam eder. Yokuş aşağı hızlanır, yokuş yukarı yavaşlar.
- Kayarken ateş serbesttir, saçılma (spread) ×0,85 (daha isabetli; ödül hissi).
- Kayma sırasında zıplama yatay hızı **tamamen korur** (kayma-zıplama zinciri). Zincirlenen her kayma-zıplamada hız +%5 artar, en fazla 1500 cm/s.
- **Kayma tekmesi:** Kayan oyuncu bir düşmanın bacaklarına çarparsa düşman 15 hasar alır ve sendeler: Saldırgan 0,6 sn, Destek ve Kırılgan 1,0 sn. Ağır düşmanlar ve bosslar sendelemez.
- Kamera 40 cm alçalır ve 3° yana yatar. Zeminden kıvılcım (Niagara) ve metal sürtünme sesi.

**Dash:**
- 0,18 saniyede 750 cm yatay itki, bakış yönü değil hareket yönünde (girdi yoksa ileri).
- 2 şarj; her şarj 1,2 sn'de dolar. HUD'da vizörün alt kenarında iki çentik olarak görünür.
- Dash'in ilk 0,15 saniyesi **hasar dokunulmazlığı** verir (i-frame). Mermiler "vınnn" sesiyle yanından geçer.
- Havada kullanılabilir; düşme hızını sıfırlar.

**Hidrolik Çakılma (Ground Slam, yeni):**
- Havadayken `IA_Slide` → oyuncu 2500 cm/s ile dikey olarak aşağı çakılır.
- İniş şok dalgası (aşağıya bakınız) yükseklikten bağımsız olarak tetiklenir.

**Düşme ve hidrolik şok emiciler:**
- **[ZORUNLU]** Düşme hasarı yoktur.
- 600 cm üzerinden düşüşte ya da Hidrolik Çakılma'da: 400 cm yarıçaplı şok dalgası, merkezde 40 / kenarda 15 hasar, 0,8 sn sendeleme. Zeminde çatlak decal, toz/su halkası (zemine göre), kamerada kısa sarsıntı, kaskta hidrolik "püff" sesi.
- 600 cm altındaki inişlerde yalnızca hafif kamera bükülmesi ve metalik ayak sesi.

### 4.3 Zırh geri bildirimi ("Zırhı Hisset" sütunu)
| Olay | Görsel | İşitsel | Dokunsal (gamepad) |
|---|---|---|---|
| Mermi isabeti (zırh varken) | Vizörde darbe yönünde kısa çatlak ışıltısı + dijital parazit (0,15 sn) | Titanyum plaka "tıng"ı + mermi sekme sesi | Kısa, sert titreşim |
| Mermi isabeti (zırh yokken) | Vizör kenarları kırmızı, nabız efekti | Daha boğuk, etli darbe + Kaelen'in nefesi | Uzun, ağır titreşim |
| Zırh plakası kırılması | Vizörün ilgili köşesinde "PLAKA KAYBI" ikonu, kıvılcım parçacıkları | Metal kırılma + alarm bip | Çift darbe |
| Can %25 altı | Vizörde nabız atan parazit, renk doygunluğu %40 düşer | Kalp atışı ve zırh uyarı sesi ("Hayati değerler kritik") | Kalp ritminde titreşim |
| Chrono-Reflex | Bkz. 4.5 | | |
| İniş | Bkz. 4.2 | | |

- **[ZORUNLU]** Vizörün kenarları ve kask çerçevesi her zaman ekranda çok hafif görünür (Helmet frame overlay, opaklık %15). Yağmur, kar ve kum vizörün yüzeyinde ayrı bir efekt katmanında birikir ve vizör silecek animasyonuyla (her 6 sn'de bir, hava koşuluna bağlı) temizlenir.
- Zırhın yapay zekâ sesi ("VALKYRIE"): kısa, kadın, robotik olmayan ama duygusuz bir ses. Yalnızca kritik durumlarda konuşur (zırh kaybı, Chrono dolu, Overdrive). Aynı repliği 30 saniye içinde tekrarlamaz.

### 4.4 Can, zırh ve hasar modeli
| Değer | Miktar | Not |
|---|---|---|
| Can (HP) | 100 | Otomatik yenilenme **yok**. |
| Zırh | 100 (4 plaka × 25) | Gelen hasarın %70'ini zırh, %30'unu can emer (zırh bitene kadar). |
| Biyo-Jel (küçük / büyük) | +10 / +25 can | |
| Zırh Nano-Parçası | +5 zırh | Yalnızca Glory Kill ve gizli öldürmelerden düşer. Zırhın tek yenilenme kaynağı budur (çatışmaya girme teşviki). |
| Ölüm | Son checkpoint'ten yeniden başlama | Bkz. 4.15 |

### 4.5 Chrono-Reflex
**Uygulama [ÖNERİLEN]:** `UGameplayStatics::SetGlobalTimeDilation(0.25)` ve oyuncu karakteri ile silah aktörleri için `CustomTimeDilation = 4.0` (oyuncu gerçek zamanda kalır). Ses için global pitch ve low-pass (MetaSounds), müzik için ayrı katman.

| Parametre | Değer [AYAR] |
|---|---|
| Dünya yavaşlaması | %75 (dünya hızı 0,25) |
| Tam bar süresi | 4,0 sn (gerçek zaman) |
| En az etkinleştirme | %25 bar (1 sn) |
| Erken iptal | Evet, kalan bar korunur |
| Bitişten sonraki bekleme | 1,0 sn |
| Bar doldurma: öldürme | +10% |
| Kafadan öldürme | +15% |
| Glory Kill | +25% |
| Gizli öldürme (takedown) | +15% |
| Kayma tekmesiyle sendeletme | +3% |

**Görsel/işitsel paket [ZORUNLU]:**
- Ekran doygunluğu %30 düşer; ekran kenarlarında buz mavisi kromatik sapma.
- Mermi izleri havada süzülen parlak çizgiler olarak görünür (Niagara ribbon). Düşman mermileri dash ile atlatılabilecek kadar okunaklıdır.
- Düşman lazer nişangâhları ×3 parlaklık ve kalınlıkla görünür.
- Dünya sesi low-pass ile boğuklaşır ve perdesi düşer. Oyuncunun kendi silah sesleri net kalır. Arka planda yavaş, derin bir kalp atışı duyulur.
- Giriş: "vuuum" emme sesi. Çıkış: ters "vuuum" ve vizörde kısa bir parlama.

### 4.6 Overdrive (yalnızca Bölüm 5)
- **Tetikleyici:** Emre'nin ölüm sinematiğinin sonu. Vizör kırmızıya döner: **"UYARI: SINIRLAYICILAR DEVRE DIŞI — OVERDRIVE AKTİF"**.
- **Süre:** Vural boss savaşının sonuna kadar.
- **Etkiler [AYAR]:** Verilen hasar +%40; Glory Kill eşiği %20'den %35'e çıkar; Chrono barı 2 kat hızlı dolar; dash şarj süresi 0,8 sn; tüm HUD kırmızı tonlarda; müzik Overdrive katmanına geçer (bkz. 11).
- **Bitiş:** Vural öldükten sonra vizör maviye döner, VALKYRIE: *"Sınırlayıcılar yeniden çevrimiçi."* Overdrive, Sterling savaşında **yoktur** (final savaşı oyuncunun ustalığıyla kazanılmalıdır).

### 4.7 Dinamik ganimet algoritması
Her düşman öldüğünde `UAegisLootSubsystem` tarafından değerlendirilir. Değerler `DT_LootRules` içindedir **[AYAR]**.

```text
function OnEnemyKilled(enemy, killType):
    drops = []
    multiplier = (killType == GLORY_KILL) ? 1.5 : 1.0

    # 1) Temel düşüş (her düşman)
    drops += RollBaseTable(enemy.Role)            # küçük mermi / küçük biyo-jel şansı

    # 2) İhtiyaç bazlı düşüş (orijinal tasarım kuralı)
    if player.HealthPct < 0.35:
        drops += BioGel(count = ceil(2 * multiplier))   # yüksek olasılık (%85)
    if player.CurrentWeaponAmmoPct < 0.45:           # 22.12.2026: 0.30 idi (§20.4)
        drops += UniversalMag(count = ceil(2 * multiplier)) # yüksek olasılık (%85)

    # 3) Glory kill özel düşüşleri
    if killType == GLORY_KILL:
        drops += ArmorShard(count = 3)
        if Roll(0.12): drops += NanoAlloyFragment()     # 1/3 Nano-Alaşım parçası
    if killType == STEALTH_TAKEDOWN:
        drops += ArmorShard(count = 1)

    # 4) Acıma (pity) kuralı: oyuncu kritik durumdaysa garanti
    if player.HealthPct < 0.20 and TimeSinceLastBioGel > 6s:
        drops += BioGel(count = 1, guaranteed = true)

    # 5) Kıtlık koruması: aynı anda yerde en fazla 18 toplanabilir (22.12.2026: 12 idi)
    SpawnWithMagnet(drops, magnetRadius = 350cm)
```

- Toplanabilirler 350 cm içinde oyuncuya mıknatıs gibi çekilir. Biyo-Jel yeşil, mermi turuncu, zırh parçası mavi parlar.
- **[YASAK]** Nano-Alaşım ve Biyo-Polimer tam birim olarak düşmanlardan düşmez. Düşmanlardan yalnızca **parça** (3 parça = 1 birim) düşer (bkz. 4.12).

### 4.8 Vahşi yakın dövüş infazı (Glory Kill)

> 22.12.2026 (Nebil): infazların sonu ağırlaştırıldı (direnç, ani kopuş, kısa bekleyiş); süreler artık 1,04–2,32 sn (`HEAVY`, `fp_glory_moves.py`).
| Parametre | Değer [AYAR] |
|---|---|
| Sendeleme eşiği | Can %20 altı (Overdrive'da %35) |
| Sendeleme penceresi | 3,0 sn. Sonra düşman toparlanır ve canı %25'e yenilenir. |
| Görsel | Turuncu nöral parıltı + düşmanın üzerinde titreyen elmas ikonu |
| Menzil | 250 cm (dash ile birleşik kullanılabilir: dash sonrası F) |
| Animasyon süresi | 0,8 sn (sert, hızlı, tek kamera hareketi) |
| Dokunulmazlık | Animasyon boyunca tam |
| Kaynak çarpanı | ×1,5 + 3 zırh parçası |
| Bosslar | Glory Kill yok (yalnızca senaryolu bitirişler) |

> **21.12.2026:** Arayüz ve animasyon önceliği §18.8'de.

**Animasyon kütüphanesi [ZORUNLU]:** Her düşman rolü için en az 3 yön (ön / arka / yukarıdan atlayarak) × 3 varyasyon (bilek bıçağı, hidrolik yumruk, silah dipçiği) = rol başına 9 animasyon. Oyuncu yönü ve yüksekliği ile en uygun olan seçilir; aynı animasyon arka arkaya oynamaz. Kamera kontrolü kısa süreliğine alınır, animasyon bitince kamera oyuncunun animasyon öncesi baktığı yöne yumuşakça döner (0,15 sn blend).

**Gore kuralı:** Düşmanlar sibernetik olduğu için kan + hidrolik sıvı + kıvılcım karışımı. Ayarlar menüsünde "Şiddet seviyesi: Tam / Azaltılmış" seçeneği bulunur.

### 4.9 Gizlilik sistemi
**Algılama modeli [ÖNERİLEN: AIPerception + özel algılama bileşeni]:**
| Faktör | Etki |
|---|---|
| Mesafe | Görüş konisi 70°, menzil 2500 cm (karanlıkta 1200 cm) |
| Işık seviyesi | Oyuncunun bulunduğu bölgenin aydınlatma değeri (light probe ya da tetik hacmi ile) çarpan olarak eklenir |
| Duruş | Çömelme ×0,5; koşma ×1,0; kayma/dash ×1,5 |
| Ses | Susturuculu atış 500 cm, susturucusuz 4000 cm, dash 800 cm, Hidrolik Çakılma 2000 cm |
| Ceset | Görülen ceset doğrudan **Arama** durumuna geçirir |

- Her düşmanın üzerinde dolup taşan bir algılama göstergesi (beyaz → sarı → kırmızı yay) vardır.
- **Alarm durumları:**

| Durum | Davranış | Geçiş |
|---|---|---|
| Gizli | Devriye rotaları, sohbet barkları | Gösterge dolmaya başlarsa → Şüpheli |
| Şüpheli | Son ses/görüntü noktasına yürür, el feneri açar | Oyuncu görülürse → Çatışma; 15 sn sonra → Gizli |
| Arama | Gruplar halinde bölgeyi tarar, kapılar kilitlenir | Görülürse → Çatışma; 60 sn sonra → Şüpheli |
| Çatışma | Bölgenin Fırtına Rotası arenası tetiklenir, AI Director takviye gönderir | 45 sn temas yoksa → Arama (takviyeler kalır) |

**Gizli öldürme (Stealth Takedown):** Düşmanın arkasında, 150 cm içinde, düşman Çatışma durumunda değilken F. 1,2 sn'lik sessiz boyun kırma ya da bıçak animasyonu. Görüş alanındaki diğer düşmanlar bunu görürse Şüpheli olur.

**Sigorta kutuları:** Etkileşimle (E, 1,5 sn basılı tutma) bölgenin ışıklarını kapatır. Düşman görüş menzili %50 düşer; Şüpheli duruma geçen 1–2 düşman kutuyu kontrol etmeye gelir (tuzak fırsatı). Kutular tekrar açılabilir.

**Rota ödülleri [ZORUNLU]:** İki rota da eşit derecede kârlıdır ama farklı şeyler verir:
- **Gölge Rotası:** Gizli zulalar (Nano-Alaşım ve Biyo-Polimer tam birimleri), isteğe bağlı intel kayıtları.
- **Fırtına Rotası:** Daha fazla Glory Kill fırsatı (zırh parçası, Nano parçası), Chrono barı dolumu, bölüm sonu stil puanı.
- Bir bölgenin iki rotası arasında **her an** geçiş yapılabilir. Alarm çaldıktan sonra Gölge Rotası'na kaçmak mümkündür ama zor olmalıdır.

### 4.10 Silah sistemi (genel)
- Oyuncu topladığı **tüm** silahları taşır (en fazla 5). Silahlar yuvalara elde edildiği sırayla yerleşir (tuşlar: §4.1). Tabanca ve kılıç bu sayıya girmez, her zaman taşınır (§20.3).
- Silah değiştirme süresi: 0,25 sn **[AYAR]**. Hızlı değiştirme (son silah): fare tekerleği tıklama.
- **İki mühimmat havuzu:**
  - **Kinetik:** Wraith, Breacher, Kodiak
  - **Enerji:** Vektor, ARC-9
- "Evrensel Kinetik/Enerji Şarjörü" toplanabiliri her iki havuzu da doldurur: elde tutulan silahın havuzuna %60, diğer havuza %40 dağıtılır.
- Her silahın kendi yedek mermi limiti vardır (bkz. Bölüm 6).
- Mermi biterse silah "klik" sesi çıkarır ve otomatik olarak mermisi olan bir sonraki silaha geçer.
- **[ZORUNLU]** Her silahın yakın, orta ve uzak mesafede net bir rolü vardır. Hiçbir silah diğerini tamamen gereksiz kılmaz. Bölüm 4–5 arenaları en az 3 farklı silah kullanımını teşvik edecek düşman kompozisyonlarıyla tasarlanır.

### 4.11 Tezgâh konumları
| # | Konum | Not |
|---|---|---|
| T0 | Bölüm 1 başı: demiryolu köprüsü (A1) | Başlangıç kitinin yanında. |
| T0b | Bölüm 1 boss öncesi: T4 rıhtımı, Checkpoint 05'in önü | Malik'ten önce harcama fırsatı (20.12.2026). |
| T1 | Bölüm 2 başı: Sibirya'ya giden nakliye uçağının kargo bölmesi | İlk tezgâh. Öğretici pop-up burada. |
| T1b | Bölüm 2 boss öncesi: Z5 yüksek güvenlik kapsülü, Checkpoint 05'in yanı | Warden Frost'tan önce harcama fırsatı (20.12.2026). |
| T2 | Bölüm 3 başı: Gobi'deki kanyon kampı (Aegis çadırı) | |
| T3 | Bölüm 4 başı: Hücumbotun güverte altı | |
| T4 | Bölüm 5 başı: Kule dış kubbesinin bakım odası | |
| T5 | Bölüm 5 orta: Botanik bahçenin servis odası (Vural'dan önceki son güvenli nokta) | Son harcama fırsatı. |

- Tezgâh başında zaman durur, müzik sakin "güvenli oda" temasına geçer.
- Bölüm sonu raporu (bkz. 4.14) tezgâh ekranından önce gösterilir.
- **[ZORUNLU]** Satın alınan mod iade edilemez. Çıkarılabilir modlar (susturucu gibi) oyun içinde tuşla açılıp kapatılabilir.

### 4.12 Tezgâh ekonomisi ve kıtlık dengesi
**Silah modları (Nano-Alaşım):** 5 silah × 3 mod. Maliyetler her silahta 2 / 3 / 4 birimdir. Toplam: 5 × 9 = **45 birim**.

**Zırh modları (Biyo-Polimer):**
| Mod | Maliyet | Etki |
|---|---|---|
| Chrono Süresi I | 3 | Bar süresi 4 → 5 sn |
| Chrono Süresi II (I gerekli) | 5 | 5 → 6 sn, bar dolumu +%15 |
| Ek Titanyum Plaka I | 3 | Zırh 100 → 125 (5. plaka) |
| Ek Titanyum Plaka II (I gerekli) | 5 | Zırh 125 → 150 |
| Hidrolik Şok Dalgası | 4 | İniş şok dalgası yarıçapı +%50, hasar ×2 |
| Sessiz Servolar | 3 | Dash ve iniş ses yarıçapı %60 azalır, kayma sessizleşir |
| Biyo-Jel Verimi | 4 | Biyo-Jel +%40 can verir |
| Dash İtici Hücresi | 5 | 3. dash şarjı |
| **Toplam** | **32** | |

**Kıtlık kuralı:** Oyunda toplam yükseltmelerin yaklaşık **%60'ını** açacak kaynak vardır.
- Nano-Alaşım: 45 × 0,6 = **27 birim**
- Biyo-Polimer: 32 × 0,6 = **19 birim**

**Bölümlere dağılım [AYAR]** (tam birim zulalar + düşmanlardan düşen parçaların beklenen değeri; parçaların beklenen katkısı ~%20 olarak dahil edilmiştir):
| Bölüm | Nano-Alaşım | Biyo-Polimer | Harcama noktası |
|---|---|---|---|
| 1 | 5 | 4 | T1 |
| 2 | 5 | 4 | T2 |
| 3 | 6 | 4 | T3 |
| 4 | 6 | 4 | T4 |
| 5 (T5'ten önce) | 5 | 3 | T5 |
| **Toplam** | **27** | **19** | |

- T5'ten sonra Nano/Biyo-Polimer **yerleştirilmez** (harcanamayan kaynak kötü tasarımdır).
- Her bölümde zulaların en az %60'ı Gölge Rotası'nda ya da keşif alanlarındadır.
- Bossların her biri garantili 1 Nano + 1 Biyo-Polimer düşürür (yukarıdaki tabloya dahildir).

### 4.13 Emre — yoldaş yapay zekâsı (Bölüm 2–5)
> **21.12.2026:** Bu bölüm §18.1 ile güncellendi (Emre silahlı çatışır, kaynak verirken kamera kilitlenir, yere düşen oyuncuyu EMP ile kaldırır). Çelişen kurallarda §18.1 geçerlidir.

- **Düşmanlar Emre'yi hedef almaz** ve Emre senaryo dışında ölümsüzdür. Gizlilikte düşmanlar tarafından algılanmaz (Ellie/Elizabeth modeli).
- **[YASAK]** Emre oyuncunun yolunu kapatmaz, kapı önünde durmaz, oyuncunun nişan hattına girmez (navigasyon kaçınma + oyuncu konisi dışında kalma kuralı).
- **Görevleri:**
  - *Hack noktaları:* Senaryolu terminallerde (kapı açma, lazer kapatma, veri çekme) oyuncu Emre'yi korur ya da Emre kendi işini yaparken oyuncu ilerler.
  - *Uyarılar:* Görüş alanındaki Kırılgan ve Destek düşmanları için sesli uyarı (*"Abi, sağ üstte keskin nişancı!"*). Her düşman türü için 4+ varyasyon.
  - *Destek atışı:* Çatışmada düşük hasarlı tabanca atışları yapar (oyuncu hasarının %10'u kadar). Asla öldürücü darbeyi vurmaz; düşmanı %1 canda bırakır.
  - *Mermi atma:* Oyuncunun mühimmatı %10'un altına düşerse, 90 saniyede bir kez oyuncuya şarjör fırlatır (*"Abi, tut!"*).
- **Gizlilikte:** Oyuncu çömelince Emre de çömelir, uzak durur. Alarm çaldığında *"Pardon, ben bir şey yapmadım!"* gibi bir espri barkı.

### 4.14 Stil ve bölüm sonu raporu
Ultrakill'den esinlenen hafif bir stil sistemi. Oyunun ilerleyişini etkilemez, yalnızca geri bildirim ve tekrar oynanabilirlik içindir.
- **Anlık stil göstergesi (isteğe bağlı HUD öğesi, varsayılan açık):** D → C → B → A → S → **VALKYRIE**. Çeşitlilik (farklı silah/hareket/infaz), havada öldürme, kayma tekmesi ve Chrono içi öldürmeler puanı yükseltir. Aynı eylemin tekrarı azalan puan verir. Hasar almak puanı düşürür.
- **Bölüm raporu:** Süre, öldürme / gizli öldürme / infaz sayısı, alarm sayısı, bulunan zula ve intel, en yüksek stil, harf notu. İki ayrı madalya: **"Hayalet"** (alarmsız bitirme) ve **"Fırtına"** (S stil ortalaması).

### 4.15 Zorluk ve kayıt
| Zorluk | Alınan hasar | Düşman sayısı | Telegraph | Not |
|---|---|---|---|---|
| Acemi | ×0,5 | ×0,8 | 1,6 sn | Glory Kill eşiği %30 |
| Operatör (varsayılan) | ×1,0 | ×1,0 | 1,2 sn | Referans zorluk, 90 dk hedefi |
| Valkyrie | ×1,5 | ×1,2 | 1,0 sn | Ganimet ihtiyaç eşikleri %25'e düşer |
| Sıfır Saat (oyun bitince açılır) | ×2,0 | ×1,3 | 0,8 sn | Checkpoint yalnızca bölüm başında |

- **Checkpoint:** Her arenanın başı ve sonu, her bölge geçişi, her boss savaşının başı. Boss fazları arasında checkpoint **yok** (Sıfır Saat hariç tüm zorluklarda boss 2. fazdan itibaren faz başı checkpoint'i isteğe bağlı erişilebilirlik ayarıdır).
- **Kayıt:** `USaveGame` tabanlı; 3 manuel yuva + otomatik kayıt. Kaydedilenler: bölüm, checkpoint, envanter, modlar, kaynaklar, toplanabilir ID'leri, istatistikler.
- **Bölüm seçimi:** Oyun bitirilince açılır; envanter, o bölümün başındaki "kanonik" envanter olur.

---

## 5. DÜŞMAN ARKETİPLERİ VE YAPAY ZEKÂ

### 5.1 Üç taktik rol
Her bölümde görsel tasarım ve silah teması değişir, ama yapay zekâ bu üç rol üzerine kuruludur.

| Rol | Temel can | Zırh | Davranış | Taktik tehdit | Oyuncunun cevabı |
|---|---|---|---|---|---|
| **1. Saldırgan (Rusher)** | 150 | 50 | Siperden çıkarmak için kayarak, zıplayarak ve yanlardan (flank) koşar. Saldırıdan 0,5 sn önce çığlık/uluma telegraph'ı. | Yakın mesafede ölümcül (40 hasar/vuruş). | Pompalı tüfek, kayma tekmesi, Chrono-Reflex |
| **2. Destek (Support)** | 120 | 0 | Arkada durur. 1500 cm içindeki en fazla 4 müttefikine görünür enerji bağı atar: **+%30 hasar direnci, +%25 atış hızı**. Bağlı düşmanlar hafif parlar. Oyuncu yaklaşınca kaçar. | Kendisi zayıf hasar verir ama ekibi ölümsüzleştirir. | İlk hedef. Orta-uzun menzil, Vektor kalkan sökme |
| **3. Kırılgan Ağır Nişancı (Glass Cannon)** | 60 | 0 | Yüksek noktalara ya da arka hatlara konuşlanır. Atıştan **1,2 sn** önce kırmızı lazer + yükselen elektronik ses. Bir atış zırhın %70'ini eritir (70 hasar). | Tek atışta ağır kayıp. | Dash ile kaçınma, kafadan tek atış, gizli öldürme |

- Bölüm başına can ölçeklemesi: +%10 kümülatif (Bölüm 5 = ×1,4) **[AYAR]**.
- Her bölümde ek olarak 1 **Elit** varyant vardır (rolün geliştirilmiş hali, can ×2,5, yeni bir yetenek). Bölüm başına en fazla 3 kez kullanılır.

### 5.2 Yapay zekâ mimarisi
- **[ÖNERİLEN]** Karar mantığı için StateTree (ya da Behavior Tree); mevzi ve flank noktası seçimi için EQS; algılama için AIPerception.
- **Saldırı jetonu sistemi [ZORUNLU]:** Aynı anda en fazla **3 menzilli** ve **2 yakın dövüş** düşmanı oyuncuya aktif olarak saldırabilir. Jetonu olmayanlar yer değiştirir, siper alır, flank yapar. Bu, kalabalık arenalarda adil ve okunabilir bir zorluk sağlar.
- **Ekran dışı saldırı kuralı:** Ekran dışındaki düşmanlar hasar ×0,5 ile ateş eder ve ekran dışından ilk atıştan önce mutlaka sesli uyarı verir.
- **AI Director (arena başına):** Her arenanın bir "dalga bütçesi" vardır (rol puanları: Saldırgan 2, Destek 3, Kırılgan 3, Elit 8). Director, sahnede aynı anda en fazla 14 düşman tutar (bosslarda 8) ve sahnedeki toplam puan eşiğin altına düşünce yeni grubu belirlenmiş spawn noktalarından (oyuncunun görüş alanı dışından) gönderir.
- **Barklar:** Her fraksiyonun kendi diliyle (aksan/jargon) en az şu durumlar için ses kaydı: algılama, kayıp düşüş, el bombası, yeniden doldurma, flank, Destek bağı kurma, Kırılgan nişan alma.

### 5.3 Fraksiyonlar
| Bölüm | Fraksiyon | Saldırgan | Destek | Kırılgan | Elit |
|---|---|---|---|---|---|
| 1 | Liman Karteli | Palalı Liman Fedaisi | Sinyal Karıştırıcı Teknisyen (bağ + oyuncunun radar/HUD'unu 5 sn bozar) | İşaret Fişeği/Bombaatarlı Gözcü | **Zincirli Fedai**: zincir fırlatıp oyuncuyu çeker |
| 2 | Helios Arktik Muhafızları | Buz Kırıcı Komando (balta, kalkanla koşar) | Termal Kalkan Sıhhiyecisi (bağ + ölen müttefiki 1 kez %50 canla diriltir) | Raylı Tüfek Keskin Nişancısı | **Kriyo Juggernaut**: soğuk aura oyuncuyu %30 yavaşlatır |
| 3 | Helios Hazmat & Tekno-Muhafızlar | Termal Bıçaklı Kum Avcısı (kumun altından çıkar) | Rezonans Dronlu Tekno-Rahip (drone, bağ yerine kalkan kubbesi açar) | Plazma Havan Topçusu | **Kum Pençesi**: tünel kazarak yer değiştiren ağır avcı |
| 4 | Helios Bio-Ops | Adrenalin Mutantı Vahşi (öldükten sonra 2 sn'lik son saldırı) | Nano-Onarım Dronu (uçar, can yeniler) | Ark Bombacısı Uzman | **Hatalı Seraphim Prototipi**: ışınlanan, kalkanlı denek |
| 5 | Helios Elit Muhafızları | Altın Mızraklı Lejyoner | Melek Rölesi (uçan, alan kalkanı) | Güneş Mızrağı Topçusu (ışın) | **Seraphim Şövalyesi**: mini boss |

---

## 6. SİLAHLAR

Tüm değerler `DA_Weapon_*` veri assetlerindedir **[AYAR]**. Gerçek dünya model adları (M1014, AK-74M) yalnızca geliştirme isimleridir. Yayın öncesi lisans/hukuk kontrolü yapılır; gerekirse kurmaca üretici adlarıyla değiştirilir (bkz. Bölüm 18).

### 6.1 Silah tablosu
| Yuva | Silah | Elde ediliş | Tip | Hasar | Atış hızı | Şarjör / Yedek | Etkili menzil | Havuz |
|---|---|---|---|---|---|---|---|---|
| 1 | VX-9 "Wraith" Taktiksel SMG | Başlangıç | Hitscan | 14 (kafa ×2) | 1100 RPM | 40 / 240 | 0–20 m (50 m'de %50) | Kinetik |
| 2 | M1014-X "Breacher" Otomatik Pompalı | Bölüm 1 boss (Malik) | Hitscan saçma | 12 saçma × 9 | Yarı: 180 / Tam: 300 RPM | 8 / 48 | 0–10 m | Kinetik |
| 3 | AK-74M "Kodiak" Modernize Taarruz Tüfeği | Bölüm 2 sonu (Frost'un silahlığı) | Hitscan | 38 (kafa ×2,5) | 600 RPM | 30 / 180 | 10–60 m | Kinetik |
| 4 | HL-07 "Vektor" Darbe ve Çekim Tüfeği | Bölüm 3 sonu (prototip kasası) | Hızlı mermi | 22 | 750 RPM | 45 birim / 225 | 0–40 m | Enerji |
| 5 | ARC-9 "Singularity" Ark Topu | Bölüm 4 sonu (deneysel çekirdek) | Zincirleme ark | 30 × 5/sn | Sürekli | 100 birim / 300 | 0–15 m | Enerji |

### 6.2 Silah ayrıntıları ve modlar
**VX-9 "Wraith"**: Sıfıra yakın geri tepme, entegre holografik nişangâh, sağ tık ile hafif yakınlaştırma (1,3×). Gizliliğin ana silahı.
| Mod | Maliyet | Etki |
|---|---|---|
| Çıkarılabilir Susturucu | 2 | V ile takılır/çıkarılır. Ses yarıçapı 500 cm, hasar −%10. **Bölüm 1'de geçici bir susturucu ile başlanır** (Bölüm 1 sonunda bozulur; kalıcısı tezgâhtan alınır). |
| Zırh Delici Çekirdek | 3 | Zırhlı düşmanlara +%60 hasar, 1 düşmanı delip geçer. |
| Çift Şarjör | 4 | Her iki şarjör değişiminden biri 0,9 sn (normal 2,0 sn). |

**M1014-X "Breacher"**: Malik'in ikonik silahı. Sağ tık atış modunu değiştirir (yarı/tam otomatik). Yakın mesafede düşmanları parçalar, hafif düşmanları geri savurur. Kırılabilir buz duvarlarını ve kilitli ızgaraları kırar.
| Mod | Maliyet | Etki |
|---|---|---|
| Ejderha Nefesi Yakıcı Fişek | 2 | Saniyede 20 yanma hasarı (3 sn), yanıcı yüzeyleri tutuşturur, Bölüm 2'de buzu eritir. |
| Şok Namlu Daraltıcı | 3 | Saçılma −%35; tek atışta 6+ saçma isabet ederse düşman 0,8 sn sendeler. |
| Otomatik Besleme Tamburu | 4 | Şarjör 16, şarjör değişimi tambur değiştirme animasyonu (1,6 sn). |

**AK-74M "Kodiak"**: Orta ve uzun mesafede yüksek durdurucu güç. Sağ tık nişan (1,8×). **Namlu altı kinetik şok bombası [ZORUNLU girdi]:** Sağ tık basılı tutulduğunda nişan alınır; `IA_AltFire` **çift dokunuş** ile şok bombası fırlatılır. 3 şarj, şarj başına 8 sn yenilenme, 400 cm yarıçap, 60 hasar + geri itme.
| Mod | Maliyet | Etki |
|---|---|---|
| Karbon Namlu | 2 | Geri tepme −%35, nişan alma süresi −%20. |
| Termal Nişangâh | 3 | Nişan alırken termal görüş, duman/kum fırtınası içinden görme, 2,5× yakınlaştırma. |
| Delici Tungsten Mermi | 4 | 2 düşmanı ve ince siperleri (ahşap, ince metal, cam) delip geçer. |

**HL-07 "Vektor"** (bilim-kurgu, Helios prototipi): Birincil atış yüksek hızlı karanlık enerji mermileri.
**İkincil (sağ tık), Yerçekimi Dalgası:** 1200 cm'lik koni. Düşman kalkanlarını anında söker, hafif düşmanları savurur, Destek bağlarını koparır. **Basılı tutma:** 150 kg'a kadar fizik nesnelerini (varil, konteyner kapağı, kırık sütun parçası) havada tutar; bırakınca fırlatır. Fırlatılan nesne kütlesine göre 80–300 hasar verir. Bekleme süresi 4 sn.
| Mod | Maliyet | Etki |
|---|---|---|
| Rezonans Çekirdeği | 2 | Yerçekimi dalgasına yakalanan düşmanlar 1 sn sersemler. |
| Çekim Kancası | 3 | Basılı tutmak tek bir düşmanı oyuncuya çeker. Hedef sendeleme durumundaysa doğrudan Glory Kill'e bağlanır. |
| Yoğun Akım | 4 | Birincil atış hasarı +%25, mermiler 1 kez seker. |

**ARC-9 "Singularity"** (bilim-kurgu, deneysel): Birincil atış, düşmanlar arasında sıçrayan zincirleme yıldırım arkları. İlk hedef tam hasar alır, ark 800 cm içindeki 3 hedefe daha sıçrar (her sıçrayışta −%20 hasar). Su ve ıslak zeminde zincir yarıçapı iki katına çıkar.
**İkincil, Tekillik Küresi:** Minyatür kara delik fırlatır. 3 sn boyunca 1000 cm içindeki düşmanları ve nesneleri merkezine çeker, sonra patlar (250 hasar, 600 cm yarıçap). 25 enerji birimi, 12 sn bekleme.
| Mod | Maliyet | Etki |
|---|---|---|
| Aşırı Yük | 2 | Ark zinciri +2 hedef. |
| Olay Ufku | 3 | Tekillik çekim yarıçapı +%40, süre 4 sn. |
| Kapasitör Boşalması | 4 | Ark ile ölen düşmanlar 300 cm'lik mini bir elektrik patlaması yaratır. |

---

## 7. BÖLÜM TASARIMI

### 7.0 Tüm bölümler için ortak kurallar [ZORUNLU]
- **Bölge yapısı:** Her bölüm 4–6 bölgeden oluşur. Her çatışma bölgesinin bir Gölge ve bir Fırtına katmanı vardır. Boss alanları ve senaryolu savunma sekansları istisnadır (bunlar zorunlu çatışmadır).
- **Yön bulma:** Ana yol sıcak renkli ışıklarla (bölüm paletine göre), Gölge Rotası girişleri soğuk mavi bakım ışıklarıyla ve görünür bir havalandırma ızgarası/merdiven silüetiyle işaretlenir. HUD'da varsayılan olarak hedef işaretçisi **yoktur**; erişilebilirlik ayarıyla açılabilir.
- **Yeni silah öğretimi:** Yeni silah alındıktan sonraki ilk arena, o silahın güçlü olduğu düşman kompozisyonu ve çevre öğeleriyle tasarlanır (tasarımla öğretim). Pop-up metin en fazla 1 kez, 1 satır.
- **Sinematikler:** Tüm sinematikler Sequencer'da hazırlanır ve oyun motoru içinde oynar. Brifingler mümkün olduğunca **oynanabilir** (oyuncu yürürken telsizden) yapılır. Atlanabilir; ilk izlemede de atlanabilir (2 sn basılı tut).
- **Telsiz:** Vural'ın brifingleri oynanış sırasında da devam edebilir. Çatışma barkları telsiz konuşmalarının üzerine geçmez; telsiz hattı öncelik sırasına göre kuyruğa alınır.
- **Süre bütçesi:** Her bölüm ilk oynanışta 16–20 dakika arasında kalmalıdır (oyun testiyle ölçülür).
- **Toplanabilirler:** Her bölümde 3 intel kaydı (ses/holo/metin) ve Bölüm 4.12'deki zulalar. Twist ipuçları (Bölüm 3.3) bu kayıtların içine yerleştirilir ama her bölümde en az 1 intel kaydı **tamamen masum** olmalıdır (ipucu kayıtlarının fark edilmemesi için).

---

### 7.1 BÖLÜM 1: PASLI YAĞMUR — Terk edilmiş konteyner limanı

**Künye**
| Alan | Değer |
|---|---|
| Konum | Terk edilmiş konteyner limanı, gece yarısı |
| Süre | ~18 dk |
| Başlangıç silahı | VX-9 Wraith (geçici susturucu ile) |
| Ganimet | M1014-X Breacher |
| Fraksiyon | Liman Karteli |
| Boss | Kaptan "Kanca" Malik |
| Işık paleti | Neon kırmızı/turuncu vinç ışıkları, ıslak asfalt yansımaları, mavi bakım lambaları |
| Müzik | Endüstriyel synth + distorsiyonlu bas, yağmur sesine gömülü |
| Öğretilenler | Hareket seti, gizlilik, Glory Kill, Chrono-Reflex, ganimet döngüsü |

**Atmosfer (UE5):** Şiddetli sağanak (Niagara yağmuru + ekran alanı damlacıkları + vizör katmanı), ıslak malzemeler (Substrate/ıslaklık parametresi), Lumen ile neon yansımaları, paslı dev konteyner labirentleri, kapalı kuru havuz tersanesi. Ufukta şimşek her 20–40 sn'de bir sahneyi aydınlatır.

**Tempo akışı**
| Zaman | Bölge | Tür | Açıklama |
|---|---|---|---|
| 0:00–1:30 | Demiryolu köprüsü | Sinematik → Oynanış | Açılış sinematiği ve brifing. Kamera, kontrolü oyuncuya kesintisiz devreder. |
| 1:30–3:00 | Köprü inişi | Öğretici | 12 m atlayış → şok dalgası. Boruların altından kayma, iki konteyner arasında çift zıplama, bir boşlukta dash. 2 dalgın gözcü (ilk gizli öldürme). |
| 3:00–6:00 | Giriş Avlusu | Gölge / Fırtına | Rota ayrımı (aşağıda). |
| 6:00–10:00 | Konteyner Labirenti | Arena | Dikey hâkimiyet. Destek düşmanı tanıtımı. Vinç setpiece'i. |
| 10:00–11:30 | Gümrük deposu | Keşif | Nefes alma alanı, intel kaydı, zula. İlk Chrono-Reflex öğretimi (camın arkasındaki 4 düşman). |
| 11:30–13:30 | 4 numaralı kuru havuz, ofis bloğu | Gölge / Fırtına → Anlatı | Kırılma noktası: boş hücre. |
| 13:30–16:30 | Kaçış iskelesi | Boss | Kaptan Malik. |
| 16:30–17:30 | İskele | Etkileşimli sinematik | Sorgu, infaz, Breacher. |
| 17:30–18:00 | Helikopter pisti | Sinematik | Emre'nin gelişi, Vural'ın mesajı. |

**Açılış sinematiği ve brifing**
Kamera, limana bakan yüksek bir demiryolu köprüsünden aşağı süzülür. Şimşek, aşağıda yanıp sönen vinç ışıklarını ve konteyner labirentini aydınlatır. Kamera Kaelen'in kask vizörüne yaklaşır; yağmur damlaları vizöre çarpar, HUD açılış animasyonu oynar (VALKYRIE: *"Nöral bağ kuruldu. Tüm sistemler çevrimiçi."*). Kamera vizörün içine geçer ve kontrol oyuncuya devredilir. Arka planda çakmak sesi, ardından Vural:

> **VURAL:** "Dinle Kaelen, o şerefsiz kaçakçılar Kerem'i 4 numaralı kuru havuzun arkasındaki ofis bloğuna tıkmış. Ne bok yiyorlarsa acele et. Limanı başlarına yık, ama Kerem'in kılına zarar gelmesin. Hadi, göster kendini."
> **KAELEN:** "Anlaşıldı."

**Giriş Avlusu (3:00–6:00)**
- **Gölge Rotası:** Sol taraftaki su basmış bakım tünelleri (diz boyu su: koşma sesi ×1,5, çömelme sessiz) → vinç köprüleri (dar yürüme yolları, aşağıda devriyeler) → 2 sigorta kutusu (avlunun ışıklarını kapatır). Gözcüler susturuculu Wraith ile indirilir. 1 Nano zulası (vinç kabininde), 1 Biyo-Polimer zulası (tünel sonundaki dolapta).
- **Fırtına Rotası:** Ana kapıdaki yakıt tankeri vurulunca patlar (kapıyı ve 4–6 düşmanı yok eder) ve arena başlar. 2 dalga, toplam ~12 düşman (Fedai ağırlıklı + 2 Bombaatarlı Gözcü). Arenada 3 patlayıcı varil ve 2 rampa.
- **Tasarım direktifi:** Oyuncu tankeri yüksekten görmeli ve "vur beni" diye bağırmalı (parlak uyarı şeritleri, yanında sızıntı yapan yakıt). Tünel girişi de aynı noktadan görünmelidir. Seçim tek bir bakışta okunmalıdır.

**Konteyner Labirenti (6:00–10:00)**
- 3 kat yükseklikte istiflenmiş konteynerler; üst kat çift zıplama ile erişilen hâkim pozisyon. Zeminde yakın dövüşçü Fedailer, yukarıda Gözcüler.
- **Sinyal Karıştırıcı Teknisyen tanıtımı:** İlk teknisyen görünür bir şekilde 3 Fedai'ye bağ atar. Emre henüz yok; bunun yerine VALKYRIE uyarır: *"Enerji bağı tespit edildi. Kaynağı etkisiz hâle getir."* Teknisyen yaşadığı sürece oyuncunun HUD'u periyodik olarak parazitlenir.
- **Vinç setpiece'i:** Ortadaki dev vincin kabinine (dikey tırmanış) çıkan oyuncu, asılı konteyneri aşağıdaki düşman grubunun üstüne bırakabilir. Gölge oyuncu için vinç kabini aynı zamanda labirentin üzerinden geçiş yoludur.
- 3 dalga: (1) 6 Fedai + 1 Teknisyen, (2) 4 Fedai + 2 Gözcü + 1 Teknisyen, (3) 1 Zincirli Fedai (Elit) + 4 Fedai.

**Gümrük deposu (10:00–11:30)**
- Sessiz, yağmurun çatıya vurduğu duyulan iç mekân. İntel kaydı #1 (masum): Bir kaçakçının sevgilisine bıraktığı sesli mesaj.
- **Chrono-Reflex öğretimi:** Bir cam bölmenin arkasındaki 4 kaçakçı oyuncuyu görür. Bar senaryolu olarak doludur. Pop-up: "Q — Chrono-Reflex". Cam kırılır, zaman yavaşlar.

**Kuru Havuz Baskını ve Kırılma Noktası (11:30–13:30)**
- Kuru havuzun içi (dev boş gemi gövdesi, iskeleler) kısa bir Gölge/Fırtına bölgesidir. Ofis bloğu havuzun arkasındadır.
- Kaelen hücre kapısını tekmeyle kırar (oyuncu F ile tetikler, kısa sinematik). Oda boştur.
- **Ortam anlatısı (Bölüm 3.3: L1, L2):**
  - Masada iki fincan: dumanı tüten kahve ve yarım içilmiş çay. Karşılıklı iki sandalye.
  - Odada kelepçe, zincir ya da kayış yok.
  - Yerde sürüklenme izleri ve hemen yanında ıslak zeminde parlayan düzenli, tek kişilik ayak izleri.
  - Duvardaki rafta, tozun içinde defter boyutunda temiz bir dikdörtgen.
- **[ZORUNLU]** Kaelen'in tek repliği: *"Geç kaldık."* Vural telsizde: *"Siktir! Liman şefi kaçış teknesine gidiyor. Yakala o herifi Kaelen, Kerem'in nerede olduğunu bilen tek kişi o!"*

**Boss: Kaptan "Kanca" Malik (13:30–16:30)**
- **Arena:** Kaçış iskelesi. Ahşap/metal platformlar, yanmaya hazır yakıt bidonları, iskeleye bağlı tekne, arkada devrilmiş konteynerler (siper).
- **Can:** 2500 (Operatör). Sendeleme yok.
| Faz | Can | Davranış | Saldırılar |
|---|---|---|---|
| 1 | %100–60 | İskele boyunca siperden sipere hareket eder; 4 Fedai yardım eder (AI Director, en fazla 4). | **Breacher Patlaması:** 3 hızlı pompalı atış (yakında ölümcül). **Kanca Fırlatma:** Kırmızı parlayan kanca, 0,8 sn telegraph; isabet ederse oyuncuyu yanına çeker ve 30 hasarlık dirsek vurur. Dash ile atlatılır. |
| 2 | %60–0 | Kaçış teknesinin motoru patlar (senaryolu). Suya yanan yakıt yayılır. Malik konteynerlerin üstüne çıkar. | Fazla Kanca kullanır (kancayla konteynerler arasında yer değiştirir). **Yakıt Bidonu Fırlatma:** Yanan alan oluşturur. Can %30 altında öfkelenir: Tam otomatik Breacher + sürekli ilerleme. |
- **Zayıf nokta:** Kanca fırlatma sonrası 1,5 sn boyunca sırtındaki hidrolik tank açıkta kalır (×2 hasar).
- **Bitiş:** Can 0'a düşünce Malik dizlerinin üstüne çöker → sinematik.

**İşkence / sorgu sahnesi (16:30–17:30)**
- **Uygulanan hâli (22.12.2026, Nebil):** Can 0'a düşünce Malik ölmez, sırtüstü düşer ve can çekişirken üç repliğini söyler (her replik ayrı kamera planı, Boşluk = repliği geç). Son replikten sonra kamera Kaelen'in gözüne döner, oyuncu tetiğe basar ve onu başından vurur. Kod `AAegisBossDeath`, ayarlar `DA_Boss_Malik` > Death Scene. Aşağıdaki E ile basınç sorgusu yapılmadı.
- Kaelen, Malik'i konteyner duvarına çiviler. Kamera birinci şahıs kalır (kontrol kesilmez, kısıtlıdır).
- Oyuncu **E'yi basılı tutarak** hidrolik eldivenin basıncını artırır. Basınç göstergesi 3 kademedir. Her kademede Malik'in sibernetik kolu ve kaburgalarından gelen ses ve görüntü sertleşir, eldivenin hidrolik sesi yükselir.
- **Diyalog (kademelere bağlı):**
  > **KADEME 1 — MALIK:** "Siktir git! Hiçbir şey bilmiyorum!"
  > **KADEME 2 — MALIK:** "Ben sadece paketi taşıdım! Paket… paket kendi yürüdü be!" *(L3)*
  > **KADEME 3 — MALIK:** "Tamam! TAMAM! Helios! Bir saat önce aldılar! Sibirya… yeraltında bir kriyo tesisi… Yemin ederim bu kadar!"
- Oyuncu E'yi bırakırsa basınç yavaşça azalır ve Malik küfreder; oyuncu tekrar basmak zorundadır. Sahne, 3. kademe tamamlanmadan bitmez.
- **İnfaz:** Kaelen, Malik'in işini bitirir (kamera kesmesi: kask vizöründe Malik'in yüzünün yansıması, ardından hidrolik darbe sesi ve siyah ekran, 0,3 sn). Kaelen yerdeki M1014-X Breacher'ı alır: kısa kuşanma animasyonu ve yeni silah kartı.
- Bölüm 1'deki geçici susturucu burada "kısa devre" yapar ve düşer (VALKYRIE: *"Susturucu modülü arızalı."*). Kalıcısı tezgâhtan alınır.
- **Erişilebilirlik:** "Şiddet seviyesi: Azaltılmış" ayarında sorgu sahnesi kısaltılır ve basılı tutma tek bir basışa indirilir.

**Bölüm geçiş ara sahnesi (17:30–18:00)**
Aegis tahliye helikopteri limana iner; 21 yaşındaki Emre içeride oturmaktadır. Oyuncu helikopterin yanına yaklaşınca ara sahne başlar: helikopter havalanır, Emre oturduğu yerden selam durur ve konuşmalar şehrin üzerinde uçarken geçer. Pervane sesi arka planda hafifler. (Nebil 22.12.2026; önceki sürümde Emre helikopterden atlıyordu.)
> **EMRE:** "Operasyon uzmanı Emre Soylu, emrinizdeyim kom- şey, abi! Ya da… nasıl hitap etmem gerekiyorsa."
> **VURAL (telsiz):** "Yanına taze kan verdim Kaelen. Emre sistem kırmada iyidir. Sibirya'ya uçuyorsunuz, bu piçlerin izini kaybetmeyin."

**Kesme:** Karanlık bir ofis. Yalnızca sigara közü ve bir ekranın ışığı. Vural'ın eli şifreli bir mesaj yazar: *"Yemi yuttular. Sibirya'yı hazırlayın."* Gönder. Mesajın alıcı alanı ekranda görünmez (kadrajın dışında kalır). **[ZORUNLU]** Kamera açısı, alıcı alanını göstermeyecek şekilde kurulur; oyuncu doğal olarak Sterling'e gittiğini düşünür.

**Kabul kriterleri (Bölüm 1)**
- [ ] Oyuncu, ilk 3 dakikada tüm hareket setini (kayma, çift zıplama, dash, iniş şok dalgası) en az bir kez kullanmış olur.
- [ ] Giriş Avlusu hem alarmsız hem tam çatışmayla tamamlanabilir; ikisi de test edilmiştir.
- [ ] Konteyner Labirenti'nde Destek düşmanı yaşarken bağlı düşmanların hasar direnci görsel olarak anlaşılır (test oyuncularının en az %70'i Destek'i ilk ya da ikinci hedef olarak seçer).
- [ ] Malik savaşı Operatör'de ortalama 2,5–4 dk sürer.
- [ ] Ofisteki L1/L2 ayrıntıları görünür ama hiçbir UI öğesi tarafından vurgulanmaz.

---

### 7.2 BÖLÜM 2: BEYAZ SESSİZLİK — Sibirya yeraltı kriyojenik dökümhanesi

**Künye**
| Alan | Değer |
|---|---|
| Konum | Buzulun içine oyulmuş Helios tesisi ("kutup iklim araştırma merkezi" kılıfı) |
| Ana silah | M1014-X Breacher |
| Ganimet | AK-74M Kodiak |
| Fraksiyon | Helios Arktik Muhafızları |
| Boss | Warden Frost |
| Işık paleti | Dışarıda kör edici beyaz; içeride kobalt mavisi, donmuş buhar, turuncu acil durum ışıkları (kontrast) |
| Müzik | Seyrek, metalik yankılar; çatışmada ağır davullar + buzun çatırtısından üretilmiş perküsyon |
| Yeni mekanik | Dondurma ve parçalama, kırılabilir buz duvarları, Emre hack noktaları |

**Atmosfer (UE5):** Dışarıda yoğun kar fırtınası (görüş 20 m), içeride kobalt mavisi ışıklarla aydınlatılmış buz tutmuş dev türbinler, donmuş buhar boruları, kırılabilir buz duvarları (Chaos Destruction / önceden parçalanmış geometri). Oyuncunun nefesi vizörde buğu yapar. Helios "iklim araştırma" afişleri: kutup ayısı yavrusuyla gülümseyen çocuk fotoğrafları.

**Tempo akışı**
| Zaman | Bölge | Tür | Açıklama |
|---|---|---|---|
| 0:00–1:00 | Nakliye uçağı (T1) | Güvenli alan | İlk tezgâh. Emre ile ilk sohbet. |
| 1:00–2:30 | Asansör şaftı | Sinematik → Oynanış | Açılış sinematiği. İniş sırasında asansör platformuna düşman pususu (kısa çatışma, Breacher öğretimi). |
| 2:30–6:30 | Soğutma Tünelleri | Gölge / Fırtına | Emre ana bilgisayara sızarken oyuncu ilerler. |
| 6:30–10:30 | Kriyojenik Kapsül Salonu | Arena | Dondur ve parçala. |
| 10:30–12:00 | Türbin Galerisi | Platform + keşif | Dönen türbin kanatları, buz duvarlarının arkasındaki zulalar. |
| 12:00–13:30 | Yüksek Güvenlik Kapsülü | Anlatı | Kapsül boş. |
| 13:30–17:00 | Kapsül Avlusu | Boss | Warden Frost. |
| 17:00–18:00 | Kontrol odası | Sinematik | Emre uçuş kayıtlarını çözer. |

**Açılış sinematiği ve brifing**
Kamera, buzulun içine oyulmuş devasa asansör şaftını tepeden gösterir; kar fırtınası şaftın ağzından içeri savrulur. Asansör platformunda Emre soğuktan titreyerek ellerini ovuşturur; Kaelen Breacher'ı kontrol eder.
> **EMRE:** "Abi, sen bu zırhın içinde üşümüyor musun? Ben parmaklarımı hissetmiyorum."
> **KAELEN:** "Isıtıcı var."
> **EMRE:** "…Bana da yapsınlar bir tane."
> **VURAL (telsiz):** "Burası cehennemin donmuş göt deliği gibi. Helios bu tesisi sözde 'kutup iklim araştırma merkezi' diye kaydettirmiş, ama içerisi özel ordu kaynıyor. Emre kapıları açacak, sen de o yeni pompalıyla ortalığı temizle."

**Soğutma Tünelleri (2:30–6:30)**
- Emre bir servis kanalına sızar ve telsizden yönlendirir. Bu bölümde fiziksel olarak oyuncunun yanında değildir (öğretici bir "yalnızlık" alanı).
- **Gölge Rotası:** Üst havalandırma mazgalları → keskin nişancı yuvalarının arkası. Raylı Tüfek Keskin Nişancıları gizli öldürmeyle avlanır. Buhar boruları vanası (E) kapatılırsa koridordaki görüş buharla kapanır (gizlilik aracı).
- **Fırtına Rotası:** Ana soğutma salonuna atlama. Buz Kırıcı Komandolar kalabalık halde, Breacher ve Chrono-Reflex ile yakın mesafe katliamı. Termal Kalkan Sıhhiyecisi ilk kez burada: ölen bir müttefikini diriltir (oyuncuya "önce sıhhiyeci" dersi).
- **Emre hack noktası #1:** Tünel sonundaki kapı. Emre 30 sn hack yapar; Fırtına'da oyuncu dalga tutar, Gölge'de oyuncu bu sürede devriyeleri temizler.

**Kriyojenik Kapsül Salonu (6:30–10:30)**
- Yüzlerce dondurulmuş denek kapsülünün sıralandığı dev, çok katlı arena. Kapsüllerin içindeki insanlar sivil kıyafetlerle donmuş (Helios'un "mülteci şehirleri"nden getirilenler).
- **Sıvı nitrojen tankları:** Arenada 8 adet. Düşman ateşi ya da oyuncu tarafından vurulunca patlar, 500 cm içindeki düşmanları 4 sn dondurur. **Donmuş düşmana kayma tekmesi ya da Hidrolik Çakılma = anında parçalanma** (buz kırılma sesi + parçacıklar, Glory Kill düşüşüyle aynı ganimet).
- Oyuncu da nitrojen bulutuna girerse 2 sn %50 yavaşlar (dondurulmaz).
- 3 dalga, son dalgada Kriyo Juggernaut (Elit).
- **Tasarım direktifi:** Tanklar, oyuncuyu kaçınılmaz olarak düşman gruplarının ortasına çekecek şekilde yerleştirilir. Kapsül sıraları kayma koridorları oluşturur.

**Türbin Galerisi (10:30–12:00)**
- Dev dönen türbin kanatlarının arasında zamanlamalı platform geçişi (kanatlar arasındaki boşlukta dash). Düşüş ölüm değildir: bir alt kata düşülür ve tekrar tırmanılır.
- Kırılabilir buz duvarları (Breacher ile ya da Ejderha Nefesi ile eritilir) arkasında 2 zula.
- İntel kaydı (masum): Bir muhafızın günlüğü, tesiste duydukları "sesler" hakkında.

**Yüksek Güvenlik Kapsülü (12:00–13:30)**
- Kerem'in kapsülüne ulaşılır. Kapsül açık ve boştur, iç yüzeyde hâlâ buğu vardır.
- Terminal ekranı: *"ACİL TAHLİYE PROTOKOLÜ UYGULANDI — 20 DK ÖNCE"*. Ekranın altındaki ayrıntı satırı (isteğe bağlı okuma, L4): `YETKİ: KK-0 // MANUEL`.
- **[ZORUNLU]** Bu satır büyütülmez, vurgulanmaz, hiçbir karakter tarafından okunmaz.
- Işıklar kırmızıya döner: pusu.

**Boss: Warden Frost (13:30–17:00)**
- **Kimlik:** Tesis şefi. 2,5 metrelik kriyojenik ağır zırh, sırtında nitrojen tankları, sol kolunda kriyo havan, sağ kolunda buz kalkanı.
- **Arena:** Kapsül avlusu. Ortadan güvenlik lazer ızgarası geçer ve avluyu ikiye böler. Kenarlarda ısı menfezleri (üzerinde durmak soğuk aurasını iptal eder).
- **Can:** 4000.
| Faz | Can | Davranış | Mekanik |
|---|---|---|---|
| 1 | %100–70 | Frost lazer ızgarasının arkasında. Kriyo havan atar, muhafız gönderir. | **Emre hack noktası #2:** Emre 3 terminali sırayla hack'ler (her biri 15 sn). Her terminal bir lazer şeridini kapatır. Düşmanlar terminallere ya da Emre'ye değil, yalnızca oyuncuya saldırır; oyuncunun görevi hayatta kalıp muhafızları temizlemektir. Lazerler kapanınca Frost'a erişilir. |
| 2 | %70–35 | Frost yakın dövüşe geçer: buz kalkanıyla hücum (dash ile kaçınılır), kendi etrafına buz duvarları örer. | **Zayıf nokta:** Sırtındaki nitrojen tankları. Arena kenarındaki büyük nitrojen tankını Frost'un yanında patlatmak zırh plakalarını dondurur; donmuş plaka Breacher ile parçalanır ve sırt tankları açığa çıkar (×2 hasar). |
| 3 | %35–0 | **Kriyo Fırtınası:** Avlu sisle dolar, görüş 15 m. Frost sisin içinden hücum eder. | Isı menfezleri ışık kaynağı ve güvenli bölge olur. Frost'un sırt tankları buz mavisi parlar (sisin içinde konum ipucu). |
- **Bitiş:** Frost diz çöker, Kaelen sırt tankını söker. Tank Frost'un elinde patlar ve onu dondurur. Kaelen kayma tekmesiyle onu parçalar (senaryolu, oyuncu kaymayı tetikler).
- **Ganimet:** Frost'un silahlığındaki AK-74M Kodiak (Emre kilidi açar: *"Abi, şuna bak! Bu bebek ne güzel!"*).

**Bölüm geçiş ara sahnesi (17:00–18:00)**
Emre terminaldeki uçuş kayıtlarını çözer.
> **EMRE:** "Komutan yanılmış olamaz ama… bak. Kerem'i buraya getirdiklerinde tahliye uçağı zaten pistte hazırmış. Motorları çalışır halde. Sanki geleceğimizi biliyorlarmış gibi!" *(L5)*
> **KAELEN:** *(kısa bir sessizlik)* "Uçuş planı?"
> **EMRE:** "Gobi Çölü. Haritada hiçbir şey yok, ama sinyal oraya gidiyor."
> **VURAL (telsiz, gecikmeli):** "Gobi mi? …Peki. Gidin."
**[ZORUNLU]** Vural'ın repliğinden önce 1,5 sn'lik doğal olmayan bir sessizlik vardır. Bu, Vural'a yönelik ilk şüphe tohumudur (oyuncu şüpheyi Vural'a yöneltsin).

**Kabul kriterleri (Bölüm 2)**
- [ ] Donmuş düşman parçalama, test oyuncularının en az %80'i tarafından öğretici metin olmadan keşfedilir.
- [ ] Frost Faz 1'de oyuncu, lazerlerin terminallere bağlı olduğunu Emre'nin replikleri ve görsel bağlantı (kablo ışıkları) sayesinde anlar.
- [ ] Türbin galerisindeki düşüşler oyuncuyu en fazla 15 sn geri götürür.

---

### 7.3 BÖLÜM 3: KIZIL TAPINAK — Gobi Çölü biyomekanik kazı alanı

**Künye**
| Alan | Değer |
|---|---|
| Konum | Yarı gömülü antik piramit kompleksi + brütalist Helios sunucu kuleleri |
| Ana silah | AK-74M Kodiak |
| Ganimet | HL-07 Vektor |
| Fraksiyon | Helios Hazmat & Tekno-Muhafızlar |
| Boss | Kazı Komutanı Rourke Haddad ("Matkap-Kolos" zırhı) |
| Işık paleti | Altın sarısı hacimsel güneş ışınları, kızıl kumtaşı, soğuk beyaz sunucu ışıkları |
| Müzik | Gırtlaktan şarkı (throat singing) esintili drone + ağır endüstriyel ritim |
| Yeni mekanik | Kum fırtınası (görüş), batan kum, savunma sekansı, uzun menzil savaşı |

**Atmosfer (UE5):** Çökük kumtaşı kubbelerinden içeri sızan altın sarısı hacimsel güneş ışınları (Volumetric Fog + Lumen), antik tapınak sütunlarının arasına inşa edilmiş brütalist beton sunucu kuleleri, dev kum matkapları. Dış alanda periyodik kum fırtınası (her 90 sn'de bir, 20 sn sürer, görüş 10 m'ye düşer; Kodiak termal nişangâhı burada parlar).

**Tempo akışı**
| Zaman | Bölge | Tür | Açıklama |
|---|---|---|---|
| 0:00–1:00 | Kanyon kampı (T2) | Güvenli alan | Tezgâh. Emre'nin Vural'a sorduğu soru. |
| 1:00–2:00 | Kanyon tepesi | Sinematik | Brifing, gergin Vural. |
| 2:00–5:30 | Kanyon inişi ve dış kazı | Gölge / Fırtına | Uzun menzil, Kodiak öğretimi, kum fırtınası. |
| 5:30–9:00 | Yeraltı katakompları / Kum havuzu | Gölge / Fırtına | Dar mezar koridorları vs. matkap arenası. |
| 9:00–10:00 | Mühür salonu | Keşif | Antik mekanizma bulmacası (basit), zula, intel. |
| 10:00–13:30 | Sunucu tapınağı | Savunma | 3 dakikalık kuşatma. |
| 13:30–14:30 | Sunucu kayıtları | Anlatı | Korkunç gerçek. |
| 14:30–17:00 | Matkap çukuru | Boss | Rourke Haddad. |
| 17:00–18:00 | Hücumbot | Sinematik | Okyanusa açılış, Kaelen sinyali fark eder. |

**Açılış sinematiği ve brifing**
Kanyonun tepesinden yarı gömülü piramit kompleksi görünür; aralarında dev matkaplar dönüyor, beton kuleler kumtaşının içinden yükseliyor.
> **EMRE:** "Komutanım, bir şey sorabilir miyim? Sibirya'daki uçak neden hazırdı? Kim haber verdi onlara?"
> **VURAL:** "Sorgulamayı kesin de işinize bakın! Gobi'deki bu antik bok çukurunun altında nöral veri madenciliği yapıyorlar. Kerem'in beynindeki şifreleri oradaki ana sunucuya aktarıyorlar. İçeri girin ve o sunucuları havaya uçurun!"
> *(Telsiz kapanır.)*
> **EMRE:** "…Bana bağırdı mı az önce?"
> **KAELEN:** "Hareket et."

**Kanyon inişi ve dış kazı (2:00–5:30)**
- Geniş açık alan. Düşmanlar 30–60 m mesafede: Kodiak'ın öğretim alanı.
- Plazma Havan Topçuları yüksek iskelelerde. Kum fırtınası sırasında topçular kör olur ama Kum Avcıları kumun altından çıkar (fırtına = yakın dövüş tehlikesi).
- **Gölge Rotası:** Kanyon duvarındaki eski kazı tünelleri; fırtına sırasında açık alanda görünmeden ilerleme fırsatı.
- **Fırtına Rotası:** Matkap rampaları, kayma ile hız kazanıp zıplanan kum tepeleri.

**Yeraltı katakompları ve kum havuzu (5:30–9:00)**
- **Gölge:** Antik mezar koridorları, meşale ışıkları (vurularak söndürülebilir; sigorta kutusu yerine), lahitlerin arkasından gizli öldürme. Tekno-Rahiplerin dronları devriye atar (dron görüş konisi görünür).
- **Fırtına:** Dev kum havuzu. Ortada dönen bir kum matkabı; zemin yavaşça matkaba doğru akar (batan kum: matkabın 8 m yakınında oyuncu çekilir). Çift zıplama ve kayma zorunlu. Rezonans Dronlu Tekno-Rahipler kalkan kubbesi açar; kubbe dışarıdan delinemez, içeri girilmelidir.

**Mühür salonu (9:00–10:00)**
- Basit bir ortam bulmacası: 3 güneş aynası döndürülerek (E) ışık huzmesi kapıya yönlendirilir. Bölümün nefes alma noktası. **(22.12.2026, Karahan)** Üç ayna da ışık alınca (3/3) son ayna kapıdaki göze kendiliğinden döner ve kapı açılır.
- İntel kaydı (masum): Bir arkeoloğun Helios tarafından işten çıkarılmadan önce bıraktığı not.
- **L7 holo-kaydı** salonun gizli nişindedir (isteğe bağlı): "Gözlem 14". Bozuk görüntü, Kerem bir teknisyenle konuşuyor, eli teknisyenin omzunda, 3 sn sonra kesiliyor. Kaelen'in yorumu yok. Emre yanındaysa: *"Kerem Bey bu mu? Zavallı adam, kim bilir neler yaptılar."*

**Sunucu tapınağı savunması (10:00–13:30)**
- Emre ana sunucudan verileri çeker: **3 dakika** (ekranda yüzde göstergesi). Oyuncu tapınağın 3 girişinden gelen dalgaları tutar.
- AI Director yoğunluğu yüksek. Oyuncu kasıtlı olarak düşük can ve mühimmata itilir. Glory Kill döngüsü hayatta kalmanın tek yoludur (tasarım hedefi: oyuncunun Doom Eternal döngüsünü "anladığı" an).
- Dakika 2'de Kum Pençesi (Elit) zeminden çıkar.
- Tapınağın ortasındaki sunucu kulesine düşman ateşi isabet ederse veri çekimi duraklar (oyuncu tehdidi uzak tutmalı).

**Sunucu kayıtları: korkunç gerçek (13:30–14:30)**
Emre verileri açar. Holografik ekranda Kerem'in nöral haritası döner.
> **EMRE:** "Abi… zihnini kopyalamışlar. Tamamını. Şifreleri değil, *onu*. Son aşama 'nöral montaj' diye bir şey… Okyanusun ortasında yüzen bir laboratuvara götürüyorlar."
- İsteğe bağlı terminal (L6): `ÇIKARIM YÖNTEMİ: — // OTURUM: KULLANICI TARAFINDAN AÇILDI`, altında `TELEMETRİ AKIŞI: VALKYRIE-MK9 // AKTİF`. Kaelen ya da Emre bunu okumaz.

**Boss: Kazı Komutanı Rourke Haddad (14:30–17:00)**
- **Kimlik:** Eski bir madencilik şirketi komutanı. Dev "Matkap-Kolos" mekanize zırhının kokpitinde. Zırhın iki kolu: bir kum matkabı ve bir plazma havanı.
- **Arena:** Dev dairesel matkap çukuru. Çukurun duvarlarında 3 katlı iskele, ortada batan kum havuzu.
- **Can:** 5500.
| Faz | Can | Davranış | Mekanik |
|---|---|---|---|
| 1 | %100–65 | İskelelerin altından, kum havuzunun kenarından yürür. | **Matkap Hücumu:** Düz çizgide hücum, duvara çarparsa 2 sn sersemler (zayıf nokta: kokpit camı). **Havan Yağmuru:** Kırmızı daireler, 1,2 sn telegraph. |
| 2 | %65–30 | Kolos kumun altına dalar (Dune esintili). | Zemin titreşimi ve kum dalgası oyuncuyu takip eder. Oyuncu iskeleye çıkmalıdır. Kolos iskelenin altından çıkıp iskeleyi yıkar. Çıktığı anda sırtındaki 2 soğutucu açığa çıkar. |
| 3 | %30–0 | Kokpit camı kırılır, Haddad açıkta. Zırh aşırı ısınır, etrafına alev saçar. | Haddad'ı doğrudan vurmak ×3 hasar. Çukurun ortası tamamen batan kuma dönüşür. |
- **Bitiş:** Kolos çöker. Haddad kokpitten sürünerek çıkar ve Kaelen'e tükürür: *"Çok geç kaldın Aegis köpeği. O zaten gitti."* Kaelen onu Kodiak'ın dipçiğiyle susturur (senaryolu Glory Kill).
- **Ganimet:** Kazı alanının kilitli prototip kasası (Emre açar). İçinde: HL-07 Vektor, ilk saf bilim-kurgu silah. Kasanın üzerinde Helios logosu ve prototip etiketi.

**Bölüm geçiş ara sahnesi (17:00–18:00)**
Gece. Gizli hücumbot fırtınalı okyanusa açılır. Emre güvertede Vektor'u inceler, çekim dalgasıyla bir şişeyi havaya kaldırıp güler. Kaelen ön kabinde telsiz frekanslarını tarar.
- Kaelen'in vizöründe sinyal analizi: Vural'ın uydu sinyali, Helios merkez kulesinin rölesiyle **eşleşir** (kırmızı çizgi). Aynı karede, yarım saniyeliğine, ekranın köşesinde **ikinci, tanımsız bir röle** de aynı zaman damgasıyla yanıp söner, sonra kaybolur (L8). Kaelen'in dikkati kırmızı eşleşmededir.
- Kaelen ekranı kapatır, Emre'ye döner. Emre: *"Bir şey mi var abi?"* Kaelen: *"Yok. Dinlen."*

**Kabul kriterleri (Bölüm 3)**
- [ ] Savunma sekansında test oyuncularının en az %70'i en az 3 Glory Kill yapar.
- [ ] Kum fırtınası sırasında Kodiak termal nişangâhının değeri anlaşılır (mod alınmadıysa da fırtına sırasında yakın dövüş tehdidi oyunu okunabilir tutar).
- [ ] L8'deki ikinci röle, test oyuncularının %10'undan azı tarafından ilk oynanışta fark edilir (fark edilirse de anlamlandırılmaz).

---

### 7.4 BÖLÜM 4: NEON MEZBAHA — Yüzen okyanus biyo-laboratuvarı

**Künye**
| Alan | Değer |
|---|---|
| Konum | Fırtınalı okyanusun ortasında petrol platformundan dönüştürülmüş biyo-laboratuvar |
| Ana silah | HL-07 Vektor |
| Ganimet | ARC-9 Singularity |
| Fraksiyon | Helios Bio-Ops |
| Boss | İkiz biyo-mekanik muhafızlar Kastor ve Polluks |
| Işık paleti | Zifiri karanlık, neon mor ve zehir yeşili, steril beyaz ameliyathane ışığı, şimşek |
| Müzik | Agresif synthwave/industrial, cam kırılma örnekleri, dalga sesi |
| Yeni mekanik | Fizik nesneleriyle savaş, cam köprüler, okyanusa fırlatma (anında öldürme), dikey çatışma |

**Atmosfer (UE5):** Fırtınalı okyanus (Water plugin + dev dalgalar), platformun ayakları dalgalarla dövülür, her şey sallanır (hafif kamera sallanması, asılı nesneler sallanır). Laboratuvarda dev cam tanklarda yüzen sibernetik bedenler, kanlı steril ameliyathaneler. Platformun tepesinde dev holografik tabela: **"HELIOS: İNSANLIK İÇİN GELECEK"**.

**Tempo akışı**
| Zaman | Bölge | Tür | Açıklama |
|---|---|---|---|
| 0:00–1:00 | Hücumbot güvertesi (T3) | Güvenli alan | Tezgâh. |
| 1:00–2:00 | Platform ayakları | Sinematik | Tabelanın altından geçiş, Vural'ın soğuk brifingi. |
| 2:00–3:30 | Platform tırmanışı | Platform | Fırtınada iskelelerden yukarı; dalgalar platformu dövüyor. |
| 3:30–7:30 | Sterilizasyon blokları ve cam köprüler | Gölge / Fırtına | Vektor öğretimi: düşmanları okyanusa fırlatma. |
| 7:30–11:00 | Nöral montaj hattı | Arena | Patlayan cam tanklar, dikey çatışma. |
| 11:00–12:00 | Başhekim'in ofisi | Keşif | Venn'in cesedi (L10). |
| 12:00–13:30 | Ameliyathane | Anlatı | Boş koltuk, ses kaydı. |
| 13:30–16:30 | Ameliyat amfisi | Boss | Kastor ve Polluks. |
| 16:30–18:00 | Helikopter pisti | Sinematik | Emre'nin öfkesi, Kaelen'in sözleri. |

**Açılış sinematiği ve brifing**
Hücumbot platformun ayaklarının arasından süzülür, kamera dev holografik tabelaya kalkar: **"HELIOS: İNSANLIK İÇİN GELECEK"**. Tabelanın ışığı Kaelen'in vizörüne yansır.
> **VURAL (soğuk):** "Son durak burası. Kerem alt kattaki ameliyathanede. Girin, alın ve çıkın. Fazla etrafa bakınmayın."
> *(Telsiz kapanır.)*
> **EMRE:** "'Fazla etrafa bakınmayın' ne demek? Abi, bu adamla ilgili bir şeyler…"
> **KAELEN:** "Biliyorum."
> **EMRE:** *(şaşkın)* "…Biliyor musun?"
> **KAELEN:** "Önce Kerem."

**Sterilizasyon blokları ve cam köprüler (3:30–7:30)**
- **Gölge:** Havalandırma şaftları, cam tankların arkasındaki bakım geçitleri; tanklardaki sıvı oyuncunun silüetini bulanıklaştırır (görüş çarpanı ×0,6).
- **Fırtına:** Cam köprüler ve cam duvarlar. Vektor'un yerçekimi dalgası camları kırar ve düşmanları **okyanusa** fırlatır: anında öldürme ve tatmin edici bir uzaklaşan çığlık. Bu, bölümün imza hissi olmalıdır.
- Nano-Onarım Dronları uçar ve müttefikleri iyileştirir; Vektor ile havadan çekilip başka bir düşmana fırlatılabilir.

**Nöral montaj hattı (7:30–11:00)**
- 4 katlı dikey arena. Ortada bir konveyör hattında asılı sibernetik bedenler hareket eder (hareketli siper).
- Cam tanklar vurulunca patlar: içindeki sıvı zemini kaplar (ARC-9 yok ama düşman Ark Bombacıları ıslak zemini elektriklendirir: oyuncu için tehlike, ama düşmanları da vurur).
- 3 dalga + son dalgada Hatalı Seraphim Prototipi (Elit): ışınlanan kalkanlı denek. Kalkanı Vektor ile sökülür.

**Başhekim'in ofisi (11:00–12:00), isteğe bağlı yan oda**
- Ofis kapısı kilitli değildir ama ana yolun dışındadır. Başhekim Dr. Aurelia Venn, masasında, burnundan kan sızmış halde ölü. Kafasındaki nöral arayüz kararmış (tek bir nöral aşırı yükleme).
- Terminal (L10): `Prosedür tamamlandı. Tahliye onaylandı. Teşekkürler, Aurelia.` Gönderen alanı boş.
- Emre yanındaysa: *"Kendi adamlarını bile öldürüyorlar… Bunlar insan değil abi."*
- Zula: 1 Biyo-Polimer.

**Ameliyathane (12:00–13:30)**
- Kerem'in bağlandığı koltuk. Kaelen eldivenini koltuğa koyar; vizör: `YÜZEY SICAKLIĞI: 36,1°C`. Henüz soğumamış.
- **L9:** Kayışlar kesilmemiş ya da koparılmamış: tokaları açık, düzgünce koltuğun kenarına bırakılmış. Koltuk monitöründe son bir satır yanıp söner: `BİLİNÇ: TAM`. Sonra monitör kararır (Kaelen'in eli monitöre değdiği an güç kesilir).
- Dışarıdan helikopter sesi. Pencereden, fırtınanın içinde uzaklaşan bir Helios helikopteri görünür.
- Emre odanın köşesindeki kayıt cihazını bulur ve oynatır. Cızırtılı ses, açıkça **Vural**:
  > **VURAL (kayıt):** "Kaelen'i okyanus platformuna çektim. İşini orada bitirin."
- **[ZORUNLU]** Kayıt cihazının ekranında "alıcı" bilgisi yoktur ("—"). Oyuncu bunu Sterling'e gönderilmiş sanar.
- Işıklar söner: pusu. Amfinin kapıları açılır.

**Boss: Kastor ve Polluks (13:30–16:30)**
- **Kimlik:** Başhekim Venn'in ikiz biyo-mekanik muhafızları. Aynı vericiden yaratılmış iki denek. Biri yakın dövüş (Kastor: kollarında cerrahi testereler), diğeri menzilli (Polluks: sırtında biyo-asit topu).
- **Arena:** Ameliyat amfisi. Ortada ameliyat masası, etrafında basamaklı seyirci sıraları, cam tavan (fırtına ve şimşek görünür).
- **Can:** Her biri 3000.
- **İkiz Bağı [ZORUNLU mekanik]:** İkizlerden biri ölünce diğeri 10 sn içinde öldürülmezse ölen ikiz %50 canla dirilir. İkisinin canı aynı anda düşük tutulmalıdır (canları HUD'da tek bir çift bar olarak gösterilir).
| Faz | Durum | Davranış |
|---|---|---|
| 1 | İkisi de > %50 | Kastor oyuncuyu kovalar, Polluks sıralardan asit topu atar (asit zemin havuzu bırakır). |
| 2 | Biri < %50 | Yer değiştirme: İkizler bir anlığına birbirine ışınlanır ve rolleri değişir (Kastor menzilli, Polluks yakın dövüş yeteneği kazanır). Telegraph: ikisinin arasında yeşil bir enerji ipi. |
| 3 | Biri öldüğünde | Diğeri öfkelenir: hız +%40, dirilme sayacı başlar (ekranda 10 sn). Vektor ile cam tavan kırılırsa fırtına içeri dolar ve yağmur zemini ıslatır (sonraki bölümde ARC-9'un ıslak zemin etkisinin habercisi). |
- **Bitiş:** Son ikiz düşünce Kaelen onu ameliyat masasının üzerine çakar (senaryolu infaz).
- **Ganimet:** Amfinin altındaki deneysel çekirdek kasası. ARC-9 Singularity. Kuşanıldığı an arenada kalan son düşmanlara (4 Bio-Ops) ilk zincirleme ark atılır (senaryolu güç fantezisi).

**Bölüm geçiş ara sahnesi (16:30–18:00)**
Helikopter pisti, sağanak. Emre öfkeden titremektedir, kayıt cihazını yere atıp ezer.
> **EMRE:** "Bize ihanet etti! Bunca zaman dostumuzu kurtarmamızı engelledi, bizi ölüme yolladı! Abi, o adam benim… ben ona inanmıştım!"
> **KAELEN:** *(Emre'nin omzunu sıkar)* "Sakin ol evlat. Duygularına yenilirsen ölürsün."
> **EMRE:** *(gözleri dolu)* "Sen nasıl bu kadar sakin olabiliyorsun?"
> **KAELEN:** "Olmuyorum." *(kısa sessizlik)* "Şimdi Helios Kulesi'ne gidip ikisinin de hesabını keseceğiz."
Arka planda Emre'nin sesi kısılırken kamera fırtınanın içindeki ufka döner. Bulutların üzerinde, uzakta, altın rengi bir ışık noktası: Helios Kulesi.

**Kabul kriterleri (Bölüm 4)**
- [ ] Bölümün ilk 5 dakikasında test oyuncularının en az %90'ı en az bir düşmanı Vektor ile okyanusa fırlatır.
- [ ] İkiz Bağı mekaniği ilk denemede başarısız olsa bile ikinci denemede anlaşılır (oyun testi).
- [ ] Kayıt cihazındaki ses, oyuncunun tüm şüphesini Vural'a kilitler.

---

### 7.5 BÖLÜM 5: ALTIN KAFES VE İHANET — Helios Merkez Kulesi, gökyüzü sığınağı

**Künye**
| Alan | Değer |
|---|---|
| Konum | Bulutların 1000 m üzerinde Helios kulesi: beyaz mermer, altın varak, botanik bahçeler, cam tavanlar |
| Ana silah | ARC-9 Singularity (+ tüm cephanelik) |
| Fraksiyon | Helios Elit Muhafızları |
| Bosslar | Komutan Vural (ara boss), Victor Sterling / Seraphim-01 (final) |
| Işık paleti | Göz kamaştıran beyaz, altın, gün batımı turuncusu. Overdrive'da kırmızı filtre. Final sahnesinde saf güneş ışığı. |
| Müzik | Koro + orkestra + endüstriyel; "cennet" ve "cehennem" katmanlarının çarpışması |
| Yeni mekanik | Overdrive, tüm silahların birlikte kullanımı, çok fazlı final |

**Atmosfer (UE5):** Bulutların üzerinde, göz kamaştıran beyaz mermer zeminler, altın varaklı sütunlar, yapay botanik bahçeler, cam tavanlar. Dışarıdan cennet gibi görünen, içinde cehennemi barındıran steril bir saray. Kat aralarında bağış yapan "mutlu mülteci" hologramları. Zeminler o kadar temizdir ki oyuncunun silüetini yansıtır.

**Tempo akışı**
| Zaman | Bölge | Tür | Açıklama |
|---|---|---|---|
| 0:00–0:30 | Dış kubbe bakım odası (T4) | Güvenli alan | Tezgâh. |
| 0:30–1:30 | Dış cam kubbe | Sinematik | Vural'ın maskesi düşer. |
| 1:30–5:00 | Dış kubbe tırmanışı ve lobi | Arena | Kule lobisinin temizlenmesi. |
| 5:00–6:30 | Botanik bahçe | Keşif + T5 | Son tezgâh, son zulalar. |
| 6:30–8:30 | Başkanlık Katı kapısı | Sinematik kırılma | Vural'ın tiradı, Emre'nin ölümü. |
| 8:30–11:30 | Yıkılan mermer galeri | Ara boss | Vural (Overdrive). |
| 11:30–12:30 | Başkanlık Odası | Sinematik | Sterling ve Kerem. |
| 12:30–17:00 | Başkanlık Odası → çatı | Final boss | Seraphim-01, 3 faz. |
| 17:00–18:30 | Helikopter pisti | Final sinematik | Kurtuluş, gülüş, credits. |

#### 7.5.1 Açılış sinematiği
Kaelen ve Emre kulenin dış cam kubbesine tırmanmış halde, altın avluya bakar. Rüzgâr uğulduyor, bulutlar ayaklarının altında. Vural'ın telsiz bağlantısı son kez açılır; bu kez öksürük yok, çakmak yok. Sesi sakin ve keyifli:
> **VURAL:** "Buraya kadar gelebildin demek Kaelen. Aferin. Ama kaçış helikopterini iptal ettim. İçeri girin de şu işi bitirelim."
> **EMRE:** *(dişlerinin arasından)* "Seni bulacağım."
> **VURAL:** *(güler)* "Çaylak. Sen hâlâ burada mısın?"

#### 7.5.2 Dış kubbe ve lobi (1:30–5:00)
- Cam kubbenin dış yüzeyinden kayarak iniş (kontrollü kayma rampası), lobi tavanını kırarak içeri dalış (Hidrolik Çakılma senaryolu öğretimi).
- Lobi arenası: Oyunun en büyük normal arenası. 4 dalga, tüm düşman tipleri, 1 Seraphim Şövalyesi (mini boss, son dalga). Tüm silahların kullanımını teşvik eden kompozisyon: uzakta Güneş Mızrağı Topçuları (Kodiak), havada Melek Röleleri (Vektor/ARC), yakında Lejyonerler (Breacher).
- **[ZORUNLU]** Bu arenada Gölge Rotası yoktur. Vural kubbede alarmı zaten çalmıştır (anlatısal gerekçe).

#### 7.5.3 Botanik bahçe ve T5 (5:00–6:30)
- Sakin, kuş sesleri (sentetik; dikkatli dinleyen oyuncu aynı kuş sesi döngüsünün tekrarladığını fark eder). Yapay şelale.
- Son tezgâh (T5). Son zulalar (Bölüm 4.12'deki 5 Nano / 3 Biyo-Polimer'in kalanı).
- **Emre'nin son sakin anı [ZORUNLU]:** Emre bir bankta oturur, künyesini çıkarıp bakar.
  > **EMRE:** "Abi, annem bu işe girdiğimde çok ağladı. 'Kahraman olma, sağ dön yeter' dedi." *(güler)* "Kerem Bey'i kurtarınca onu yemeğe götüreceğim. Sen de gel. Ama kaskı çıkarman lazım, annem kasklı adamla yemek yemez."
  > **KAELEN:** *(kısa sessizlik)* "Gelirim."
  Bu sahne atlanamaz ama oyuncu yürümeye devam ederse Emre peşinden konuşarak gelir (oyuncu kontrolü kesilmez).

#### 7.5.4 İhanet yüzleşmesi ve Emre'nin ölümü (6:30–8:30)
- Başkanlık Katı'nın zırhlı kapısı. Kapı açılır. Komutan Vural, karaborsa yapımı ağır siyah bir dış iskelet zırhı ("Kara Kurt") ve 6 Helios elit muhafızıyla ortaya çıkar. Ağzında sigara. Önünde mavi bir enerji kalkanı.
- **Vural'ın tiradı:**
  > **VURAL:** "Yıllarca sizin gibi idealist aptalların kıçını topladım! Helios bana tek seferde, Aegis'in ömrüm boyunca vereceği maaşın on katını verdi. Kerem'in koordinatlarını ben sattım. Sizi her seferinde boş tesislere ben yolladım. Artık ayak bağı olmanızdan bıktım!"
- **Trajik sahne:**
  > **KAELEN:** "Emre, bekle! Kalkanı var!"
  İntikam hırsıyla gözü dönen Emre siperden fırlar, bağırarak ateş eder ve Vural'ın enerji kalkanına atılır. Vural soğukkanlılıkla Emre'yi boğazından yakalar, ağır tabancasıyla karnına üç el ateş eder ve onu cam köprüden aşağıdaki mermer zemine fırlatır.
- **[ZORUNLU yönetmen notu]:** Kaelen'in "Bekle!" repliği oyundaki **tek** bağırışıdır. Ses oyuncusu kaydı buna göre yönlendirilir.
- **Oynanabilir an:** Vural Emre'yi yakaladığı anda oyuncuya 1,5 sn kontrol verilir. Oyuncu ateş etse bile mermiler kalkana çarpar. Bu bilinçli bir çaresizlik tasarımıdır. **[YASAK]** Oyuncunun Emre'yi kurtarabileceği bir dal ya da gizli koşul yoktur.

#### 7.5.5 Duygusal doruk
- Zaman kendiliğinden yavaşlar (Chrono-Reflex görsel dili, ama mavi yerine soluk beyaz; müzik tamamen kesilir, yalnızca nefes ve kalp atışı).
- Oyuncu kontrolündeki Kaelen, mermer zemin boyunca Emre'ye doğru **kayar** (kayma girdisi oyuncudan alınır; tek izin verilen hareket budur).
- Emre kanlar içinde gülümser ve Vural'ın kemerinden gizlice çekip aldığı Başkanlık Ana Kartı'nı Kaelen'in avucuna sıkıştırır:
  > **EMRE:** "Kalkanını… indirdim abi… Kerem'i kurtar…"
- Emre'nin başı yana düşer, gözleri kapanır. Kaelen sessizce Emre'nin gözlerini kapatır (oyuncu E'ye basar; tek etkileşim), künyesini boynundan alır.
- Vizör kıpkırmızı kesilir: **"UYARI: SINIRLAYICILAR DEVRE DIŞI — OVERDRIVE AKTİF"**.
- **Mekanik bağlantı:** Emre'nin çaldığı kart Vural'ın kalkan jeneratörünü devre dışı bırakır. Bu yüzden Vural savaşında kalkan yoktur. Emre'nin ölümü anlamsız değildir; oyuncu bunu savaşın ilk saniyesinde hisseder.

#### 7.5.6 Ara boss: Hain Komutan Vural "Kara Kurt" (8:30–11:30)
- **Arena:** Başkanlık katının mermer galerisi. Savaş boyunca sütunlar yıkılır (Chaos), arena giderek açılır ve siper azalır.
- **Can:** 6000. Overdrive aktif (bkz. 4.6).
| Faz | Can | Davranış | Saldırılar |
|---|---|---|---|
| 1 | %100–60 | Vural kibirli, oyuncuyla alay eder. | **Jet-Dash:** Oyuncunun dash'inin daha büyük kopyası, arkasından ağır makineli tüfek taraması. **Ağır Makineli Tüfek:** 3 sn'lik sürekli atış, sütunları parçalar. |
| 2 | %60–25 | Sinirlenir, küfürleri artar. 4 elit muhafız çağırır. | **Bomba Halkası:** Etrafına 6 yapışkan bomba atar. **Sütun Yıkımı:** Bir sütunu oyuncunun üzerine iter. |
| 3 | %25–0 | Zırhı hasarlı, bir kolu kopmuş. Çaresiz ve vahşi. | Sürekli jet-dash + yakın dövüş. Overdrive'daki oyuncunun Glory Kill eşiği (%35) bu fazı kısa ve tatmin edici kılar. |
- **Diyalog barkları (seçki):** *"Hâlâ ayakta mısın ulan?"*, *"O çocuk kendini öldürttü, ben değil!"*, *"Elli milyon Kaelen! Senin canın elli kuruş!"*
- **İnfaz sinematiği:** Vural dizlerinin üzerine çöker. Kaelen Vural'ın göğüs plakasını hidrolik eldivenle söker. Vural kanlar içinde güler:
  > **VURAL:** "Hâlâ… anlamadın, değil mi…" *(L11)*
  Cümle, Kaelen'in son darbesiyle kesilir. Siyah ekran, 0,5 sn.
- Vizör maviye döner. VALKYRIE: *"Sınırlayıcılar yeniden çevrimiçi."*

#### 7.5.7 Başkanlık Odası (11:30–12:30)
- Kaelen Emre'nin kartıyla kapıyı açar (kartta Emre'nin kanlı parmak izi).
- Dev, beyaz-altın, kubbeli oda. Ortada altın bir nöral taht. Tahtın üzerinde **Kerem**, kollarına ve şakağındaki porta bağlı kablolar, bilinci yarı kapalı, başı öne düşmüş.
- **[ZORUNLU]** Bu, Kerem'in oyundaki ilk fiziksel görünüşüdür. Kamera onu "kurban" gibi kadrajlar: alçak ışık, düşmüş baş, kırık gözlük.
- Victor Sterling, odanın dev penceresinin önünde, sırtı dönük, bulutlara bakarak durur. Sakin adımlarla döner.
  > **STERLING:** "Kaelen Yılmaz. MK-IX. Ne kadar zarif bir makine. Ne kadar… veri dolu."
  > **STERLING:** "Bu tahtı ben inşa etmedim, Kaelen. Ben yalnızca oturmayı bekledim." *(L12)*
  > **STERLING:** "İnsanlık zayıf. Biz onlara kusursuz bir itaat ve evrim sunuyoruz. Arkadaşının zihni yeni dünyanın temel taşı olacak!"
- Sterling arkasındaki duvardan açılan beyaz-altın kaplamalı, dev, melek görünümlü **Seraphim-01 Ağır Nöral Zırhı**'nın içine girer. Zırh kanatlarını açar; plazma tüyleri tutuşur.

#### 7.5.8 Final boss: Victor Sterling / Seraphim-01 (12:30–17:00)
- **Genel kural:** Oyuncu tüm 5 silahını, çift zıplamayı, dash'i ve Chrono-Reflex'i kullanmak zorunda kalacak şekilde tasarlanır. Her faz en az iki farklı silahı ödüllendirir.
- **Can:** 12000 (3 faz × 4000).
- **Destek dronları:** Her fazda periyodik olarak arenaya 4–6 "Kerubim" destek dronu iner. Dronlar zayıftır, Glory Kill ile parçalanabilir ve can/mermi/zırh kaynağıdır (finalin kaynak döngüsü).
- **Kerem tahtta kalır:** Savaş boyunca tahtın etrafındaki enerji kalkanı Kerem'i korur. **[ZORUNLU]** Kerem'e hiçbir saldırı isabet etmez; Sterling de tahta asla saldırmaz (dikkatli oyuncu için ince bir ipucu, ama Sterling'in "temel taşı"nı korumasıyla açıklanabilir).

| Faz | Mekân | Davranış | Oyuncu cevabı |
|---|---|---|---|
| **1: Melek** (%100–66) | Başkanlık Odası zemini | **Plazma Kanatları:** Yatay tarama (zıplanarak geçilir) ve dikey tarama (kayarak geçilir). **Tüy Yağmuru:** Hedef işaretli plazma tüyleri (dash ile kaçınılır). Sırtında 4 soğutma çekirdeği, enerji kalkanı altında. | Vektor yerçekimi dalgası kalkanı söker → çekirdekleri Kodiak/Wraith ile vur. Her çekirdek kırıldığında Sterling 3 sn sendeler. |
| **2: Yükseliş** (%66–33) | Oda tavanı kırılır, Seraphim havalanır. Zemin parçalanır; cam ve mermer platformlar bulutların üzerinde süzülür. | Sterling havada, platformlar arasında uçar. **Güneş Işını:** Platformu ikiye bölen sürekli ışın, 1,5 sn telegraph. Kerubim dronları sürü halinde. | Çift zıplama ve dash ile platformlar arası geçiş. ARC-9 zinciri dronlardan Sterling'e sıçrar. Chrono-Reflex ile ışın arasından geçiş. |
| **3: Düşüş** (%33–0) | Seraphim hasarlı, Kule çatısındaki helikopter pistine çakılır. Kokpit camı çatlak, Sterling'in yüzü görünür. | Çaresiz ve öngörülemez: tüm saldırıların hızlandırılmış karışımı + **Çöküş:** Kendi etrafında patlama dalgası (Hidrolik Çakılma ile karşılanırsa sönümlenir, yoksa zıplanarak atlanır). | ARC-9 Tekillik Küresi enkazı Sterling'e çeker. Breacher yakın mesafede kokpit camını kırar. Son 5%: **Sterling sendeler, F ile senaryolu infaz.** |

- **Senaryolu infaz:** Kaelen Seraphim'in göğsüne tırmanır, kokpit kapağını hidrolik eldivenle söker. İçeride Sterling yaralı, kanlı. Kaelen onu yakasından çeker.
- **L13:** Sterling'in son bakışı Kaelen'e değil, aşağıda, Başkanlık Odası'nın kırık tavanından görünen tahttaki Kerem'e kayar. Dudakları "Sen…" der; ses yoktur (ses miksajında bilinçli olarak kesilir, rüzgâr sesi bastırır). Kaelen işini bitirir.
- Seraphim-01 zırhı infilak eder (Kaelen patlamadan önce aşağı atlar ve Hidrolik Çakılma ile Başkanlık Odası'na iner).

#### 7.5.9 Final sinematiği ve gizli son (17:00–18:30)
**Çekim listesi [ZORUNLU, LS_Ch5_Outro_Lantern]:**

| # | Süre | Çekim | Ayrıntı |
|---|---|---|---|
| 1 | 4 sn | Geniş | Duman, yanan Seraphim enkazı, tavandan süzülen güneş ışığı. Kaelen tahta yürür. |
| 2 | 6 sn | Yakın, Kaelen'in elleri | Kaelen kabloları tek tek koparır. Kerem'in şakağındaki port kıvılcım çıkarır. Kerem nefes alıp öne düşer. |
| 3 | 4 sn | Orta | Kerem bitkin halde Kaelen'in kollarına yığılır. Gözlüğü kırık. |
| 4 | 6 sn | Yakın, Kerem | Kerem güçlükle başını kaldırır, etrafına bakar: **"Emre… o nerede?"** *(L14)* |
| 5 | 5 sn | Yakın, Kaelen'in avucu | Kaelen bir an duraksar, avucundaki kanlı künyeyi sıkar. |
| 6 | 5 sn | İki kişilik | Kaelen, Kerem'in kolunu omzuna atar: **"O görevini yaptı kardeşim. Hadi eve dönelim."** |
| 7 | 10 sn | Geniş, arkadan | Güneş ışığıyla yıkanan helikopter pistine doğru yürürler. Ufukta Aegis kurtarma gemileri görünür. Müzik: Emre teması, hüzünlü ve umutlu, piyano + yaylılar. **Oyuncu bu noktada oyunun bittiğine inanmalıdır.** |
| 8 | 6 sn | Önden, iki kişilik, yavaş geri çekilen kamera | Kaelen'in kasklı yüzü kameraya, kararlı. Kerem'in başı Kaelen'in omzunda, gözleri kapalı, yorgun. |
| 9 | 3 sn | Kerem'in yüzüne yavaş yaklaşma (Kaelen kadrajın kenarında, bulanık) | Kerem'in gözleri açılır. Yorgunluk ifadesi yavaşça silinir; yüz tamamen sakinleşir. Şakağındaki nöral port **bir kare için** Helios altınıyla parlar. |
| 10 | 4 sn | Aşırı yakın, Kerem'in yüzü | Dudak kenarında yavaşça büyüyen, soğuk bir gülümseme. Burundan bir nefes, ardından alçak, boğuk bir **kahkaha** başlar. Müzik bu anda bozulur (piyano notası perdeden kayar, yaylılar susar). Kahkaha yükselir. Kaelen hiçbir tepki vermez; duymuyor gibi yürümeye devam eder (Kerem'in kahkahası yalnızca oyuncu için miksajlanmıştır: rüzgâr ve helikopter sesi Kaelen'in tarafında). |
| 11 | — | **SERT KESME** | Kahkahanın ortasında görüntü ve ses aynı karede kesilir. Tam siyah. |
| 12 | 0,5 sn | Siyah | Tam sessizlik. |
| 13 | — | Credits | Credits müziği (bkz. 3.4). |

**Kahkaha yönetmen notu (ses kaydı için) [ZORUNLU]:**
- Kahkaha abartılı bir "kötü adam kahkahası" **değildir**. Kendinden memnun, alçak, gırtlaktan gelen, neredeyse özel bir şaka yapmış gibi. İnsanın tüylerini diken diken eden kısım, sakinliğidir.
- Ses oyuncusu kaydı, sahnenin kendisi için "kazandım" duygusuyla yapar. Kaydın 2. ve 3. saniyesi arasında kahkaha hafifçe kontrolden çıkar (bir an gerçekten keyif alır), sonra kesme gelir.
- Altyazı: **"[KEREM — alçak sesle güler]"**. Başka hiçbir altyazı ya da açıklama yoktur.

**Kabul kriterleri (Bölüm 5 ve final)**
- [ ] Vural savaşı test oyuncularının en az %80'i tarafından "katarsis" olarak tanımlanır (oyun testi anketi).
- [ ] Final savaşında oyuncuların en az %75'i 4 ya da 5 silahı kullanır (telemetri).
- [ ] Final sinematiğinin 7. çekiminde test oyuncularının çoğu oyunun bittiğini düşünür.
- [ ] 9–10. çekimler sırasında hiçbir UI, altyazı (kahkaha etiketi hariç), başarım bildirimi ya da sistem pop-up'ı ekranda görünmez. **Başarım bildirimleri credits sonuna kadar kuyruğa alınır.**
- [ ] Hiçbir oyuncu yüzü metinde Kerem'in rolü açıklanmaz (Bölüm 3.2 kontrol listesi).

---

## 8. BOSS ÖZET TABLOSU
| Bölüm | Boss | Can (Operatör) | Faz | Öğrettiği / sınadığı | Ganimet |
|---|---|---|---|---|---|
| 1 | Kaptan "Kanca" Malik | 2500 | 2 | Dash zamanlaması, zayıf nokta | Breacher |
| 2 | Warden Frost | 4000 | 3 | Ortam kullanımı (nitrojen), Emre ile işbirliği | Kodiak |
| 3 | Rourke Haddad / Matkap-Kolos | 5500 | 3 | Dikey hareket, uzun menzil | Vektor |
| 4 | Kastor ve Polluks | 2 × 3000 | 3 | Hedef önceliklendirme, zamanlama | ARC-9 |
| 5a | Vural "Kara Kurt" | 6000 | 3 | Saf beceri + Overdrive katarsisi | — |
| 5b | Sterling / Seraphim-01 | 12000 | 3 | Her şey | — |

- **[ZORUNLU]** Tüm bossların can barı ekranın üstünde, isim ve faz çentikleriyle gösterilir.
- Her boss girişinde 2–3 saniyelik isim kartı (stilize tipografi, örn. **"KAPTAN 'KANCA' MALİK — LİMANIN SAHİBİ"**).

---

## 9. SİNEMATİK VE DİYALOG KURALLARI
- Tüm sinematikler **motor içinde** (Sequencer, Level Sequence). Önceden render edilmiş video yok.
- Oyuncu kontrolünün kesildiği sinematikler toplamda bölüm başına **en fazla 3 dakika**.
- Oyuncu kontrolü mümkün olduğunda kesilmez; kısıtlanır (yürüme hızı düşer, silah indirilir). Örnekler: Bölüm 2 asansörü, Bölüm 5 botanik bahçe.
- Birinci şahıs kamerası sinematiklerde de korunur; yalnızca açılış çekimleri, bölüm geçiş sahneleri ve Vural'ın gizli mesaj kesmeleri üçüncü şahıstır. Final sinematiğinin 8–10. çekimleri üçüncü şahıstır (Kerem'in yüzünü görmek için zorunlu).
- **Altyazı:** Varsayılan açık, konuşmacı adı renkli. Boyut ve arka plan opaklığı ayarlanabilir.
- **Küfür:** Vural ve düşman barklarındaki küfür karakter rengidir. Ayarlar menüsünde "Küfür filtresi" (bip yerine bastırılmış ses kaydı alternatifi) bulunur.
- **Telsiz efekti:** Vural'ın sesi hafif bant geçiren filtre + statik. Bölüm 5'te Vural yüz yüze konuştuğunda filtre kalkar (ilk kez "gerçek" sesini duyarız).

---

## 10. SES VE MÜZİK
- **Teknoloji [ÖNERİLEN]:** MetaSounds; müzik için dikey katmanlama (keşif / gerginlik / çatışma / yoğun çatışma) ve bölüm sonu stingerları. Quartz ile ritme senkronize geçişler.
- **Dinamik müzik durumları:** Keşif → Gizlilik (algılama göstergesi doldukça gerilim katmanı) → Çatışma (AI Director'ın yoğunluğuna bağlı 2 kademe) → Boss.
- **Silah sesleri:** Her silahın yakın / orta / uzak katmanı ve iç/dış mekân yankısı. Silah sesleri miksajın en üstündedir; oyuncunun güç fantezisi buna bağlıdır.
- **Leitmotifler:**
  | Motif | Kullanım |
  |---|---|
  | Aegis teması (piyano, 4 nota) | Ana menü, güvenli odalar |
  | Emre teması (Aegis temasının majör, umutlu varyasyonu) | Emre'nin sahneleri, ölümü, final yürüyüşü, credits |
  | Helios teması (koro, altın, "kutsal") | Helios tesislerinin "yardım" yüzü, Sterling |
  | Vural teması (distorsiyonlu bas, ağır) | Bölüm 5'te açığa çıkar; daha önce yalnızca telsiz sahnelerinde çok gizli tını olarak |
  | **LANTERN teması** **[GİZLİ]** | Helios temasının 3 notalık, ters çevrilmiş bir parçası. Oyun boyunca yalnızca L-ipucu anlarında, miksajın altında çok kısık çalar (bilinçaltı). Final kahkahasında müzik bozulurken bu 3 nota tek başına, net duyulur. |
- **Sessizlik bir araçtır:** Bölüm 1'deki boş hücre, Bölüm 5'teki Emre'nin ölümü ve finaldeki kesme müziksizdir.

---

## 11. GÖRSEL YÖN VE UE5 RENDER
- **Render [ÖNERİLEN]:** Lumen (GI ve yansımalar), Nanite (çevre geometrisi), Virtual Shadow Maps, TSR. Hacimsel sis tüm bölümlerde atmosferin temelidir.
- **Bölüm renk kimlikleri:** Her bölümün baskın bir rengi vardır ve post-process LUT ile güçlendirilir: 1 kırmızı/turuncu, 2 kobalt mavisi, 3 altın/kızıl, 4 mor/zehir yeşili, 5 beyaz/altın.
- **Okunabilirlik kuralları [ZORUNLU]:**
  - Düşmanlar çevreden her zaman ayrışır: rol rengi aksanları (Saldırgan turuncu, Destek camgöbeği, Kırılgan kırmızı lazer). Rol renkleri bölümden bölüme **değişmez**.
  - Toplanabilir renkleri (yeşil can, turuncu mermi, mavi zırh) çevrede başka hiçbir amaçla kullanılmaz.
  - Düşman mermileri yüksek kontrastlı, oyuncu mermilerinden farklı renkte (düşman: kırmızı-pembe, oyuncu: beyaz-sarı).
- **Silah görünümü:** Silah modeli ekranın sağ alt %25'inden fazlasını kaplamaz. FOV slider'ı (80–120) ve "silah FOV'u" ayrı ayarlanabilir.

---

## 12. KULLANICI ARAYÜZÜ VE HUD
- **Diegetic HUD:** Tüm HUD öğeleri Valkyrie vizörünün içinde gibi tasarlanır (hafif eğrilik, vizör kenarına yaslanma, parazit efektleri).
- **HUD öğeleri:**
  | Öğe | Konum |
  |---|---|
  | Can + zırh plakaları | Sol alt |
  | Silah, şarjör, havuz, ikincil şarj | Sağ alt |
  | Chrono barı + dash çentikleri | Nişangâhın altında, yay şeklinde (oyuncu gözünü merkezden ayırmadan görür) |
  | Stil göstergesi | Sağ üst (kapatılabilir) |
  | Boss can barı | Üst orta |
  | Telsiz portresi + altyazı | Sol üst / alt orta |
  | Algılama göstergeleri | Düşmanın üzerinde + ekran kenarında yön oku |
- **Menüler [ÖNERİLEN]:** CommonUI. Gamepad ve fare ile tam uyum.
- **Tezgâh ekranı:** Sol tarafta 3D döndürülebilir silah/zırh, sağda mod ağacı, altta kaynaklar. Her modun yanında kısa bir "ne işe yarar" önizleme videosu ya da animasyonu.

---

## 13. ERİŞİLEBİLİRLİK [ZORUNLU]
- Tüm tuşlar yeniden atanabilir. Basılı tut / aç-kapa seçenekleri (Chrono, nişan, çömelme, E etkileşimleri).
- Renk körlüğü modları (protanopi, deuteranopi, tritanopi). Rol renkleri renk dışında şekil ikonlarıyla da ayrılır.
- Altyazı boyutu, arka planı, konuşmacı adı; SFX altyazıları (yön göstergeli).
- Kamera sallanması, ekran parazitleri, kromatik sapma, hareket bulanıklığı ayrı ayrı ayarlanabilir/kapatılabilir.
- Chrono-Reflex ve vizör parazitleri için "yanıp sönme azaltma" modu.
- Oyun hızı ayarı (%50–100, yalnızca Acemi ve Operatör'de).
- Hedef işaretçisi ve yön bulma yardımı (varsayılan kapalı).
- Boss faz checkpoint'leri (isteğe bağlı).
- Şiddet seviyesi ve küfür filtresi.

---

## 14. TEKNİK MİMARİ (UE5)

### 14.1 Genel ilkeler [ZORUNLU]
1. **Veri odaklı tasarım:** Ayarlanabilir hiçbir sayı (hasar, hız, süre, eşik, maliyet) koda gömülmez. Primary Data Asset ya da Data Table kullanılır.
2. **C++ çekirdek, Blueprint içerik:** Sistemler (hareket, yetenekler, silahlar, ganimet, algılama, kayıt) C++'tadır. Seviye senaryosu, sinematik tetikleri, düşman varyantları ve ince ayar Blueprint'te yapılır.
3. **Gameplay Ability System (GAS)** tüm yetenekler ve özellikler (attributes) için kullanılır.
4. **Her sistemin konsol komutu vardır** (hata ayıklama ve test için, Bölüm 14.6).
5. **Twist gizliliği:** Bölüm 3.2/6 kuralları kod ve asset adlandırmasında da geçerlidir.

### 14.2 Modüller
| Modül | İçerik |
|---|---|
| `AegisCore` | Oyun modu, oyuncu durumu, kayıt sistemi, alt sistemler, yardımcı kütüphaneler |
| `AegisGameplay` | Karakter, hareket bileşeni, GAS (yetenekler, attribute set'ler, efektler), silahlar, ganimet, etkileşim |
| `AegisAI` | Düşman kontrolcüsü, StateTree görevleri, EQS testleri, saldırı jetonları, AI Director, algılama |
| `AegisUI` | HUD, CommonUI menüleri, tezgâh ekranı, altyazılar |
| `AegisEditor` | Editör araçları (sadece editör): seviye doğrulama, toplanabilir sayacı, ekonomi raporu |

### 14.3 Temel sınıflar (öneri)
| Sınıf | Görev |
|---|---|
| `AAegisPlayerCharacter` | Oyuncu karakteri, ASC sahibi, birinci şahıs kollar |
| `UAegisCharacterMovementComponent` | Kayma, dash, çakılma, coyote time, mantle, momentum zincirleri |
| `UAegisAttributeSet_Vitals` | Health, MaxHealth, Armor, MaxArmor |
| `UAegisAttributeSet_Combat` | ChronoEnergy, DashCharges, StyleScore |
| `UGA_Dash`, `UGA_ChronoReflex`, `UGA_GloryKill`, `UGA_StealthTakedown`, `UGA_GroundSlam`, `UGA_Overdrive` | Yetenekler |
| `AAegisWeaponBase` + `UAegisWeaponData` | Silah aktörü + veri asseti (atış modu, hasar, RPM, saçılma, geri tepme eğrisi, modlar) |
| `UAegisWeaponModData` | Mod tanımı: maliyet, ön koşul, GameplayEffect ya da stat değiştiricileri |
| `UAegisLootSubsystem` | Bölüm 4.7 algoritması |
| `UAegisEconomySubsystem` | Nano/Biyo-Polimer, parçalar, satın alma |
| `AAegisEnemyBase` + `UAegisEnemyData` | Düşman, rol, can ölçekleme, ganimet tablosu, Glory Kill animasyon seti |
| `AAegisAIController` + `UAegisDetectionComponent` | Algılama modeli (Bölüm 4.9), alarm durumu |
| `UAegisAttackTokenSubsystem` | Saldırı jetonları |
| `AAegisArenaDirector` | Arena kilidi, dalga bütçesi, spawn noktaları |
| `AAegisCompanion_Emre` | Yoldaş yapay zekâsı |
| `AAegisWorkbench` | Tezgâh etkileşimi |
| `UAegisSaveGame` | Kayıt verisi |
| `UAegisNarrativeSubsystem` | Telsiz kuyruğu, diyalog öncelikleri, barklar |

### 14.4 Gameplay Tag örnekleri
```text
State.Chrono.Active
State.Overdrive.Active
State.Invulnerable.Dash
State.Invulnerable.Execution
Enemy.Role.Rusher | Enemy.Role.Support | Enemy.Role.GlassCannon | Enemy.Role.Elite
Enemy.State.Staggered | Enemy.State.Frozen | Enemy.State.Linked
Alert.Hidden | Alert.Suspicious | Alert.Searching | Alert.Combat
Damage.Type.Kinetic | Damage.Type.Energy | Damage.Type.Fire | Damage.Type.Cryo | Damage.Type.Shock
Loot.BioGel | Loot.Ammo.Universal | Loot.ArmorShard | Loot.NanoFragment | Loot.BioPolymerFragment
```

### 14.5 Klasör yapısı ve adlandırma
```text
/Source/Aegis/
    AegisCore/  AegisGameplay/  AegisAI/  AegisUI/  AegisEditor/
/Content/Aegis/
    Core/            (GameMode, PlayerController, Input: IA_*, IMC_*)
    Characters/
        Player/      (Valkyrie kolları, ABP_, animasyonlar)
        Enemies/     (Ch1_Cartel/, Ch2_Arctic/, Ch3_Hazmat/, Ch4_BioOps/, Ch5_Elite/)
        Bosses/      (Malik/, Frost/, Haddad/, Twins/, Vural/, Sterling/)
        Companions/  (Emre/)
        Story/       (Kerem/, Lantern/)
    Weapons/         (Wraith/, Breacher/, Kodiak/, Vektor/, ARC9/)
    Data/            (DA_*, DT_*: hareket, silah, mod, düşman, ganimet, ekonomi, zorluk)
    Levels/          (L_Ch1_RustyRain/, L_Ch2_WhiteSilence/, L_Ch3_CrimsonTemple/, L_Ch4_NeonAbattoir/, L_Ch5_GoldenCage/)
    Cinematics/      (LS_Ch1_Intro, LS_Ch1_Interrogation, ..., LS_Ch5_Outro_Lantern)
    Audio/           (MS_ MetaSounds, Music/, VO/, SFX/)
    VFX/             (NS_ Niagara)
    UI/              (WBP_)
    Materials/       (M_, MI_, MF_)
```

| Önek | Tür |
|---|---|
| `BP_` | Blueprint sınıfı |
| `ABP_` | Animation Blueprint |
| `WBP_` | Widget Blueprint |
| `DA_` / `DT_` | Data Asset / Data Table |
| `GA_` / `GE_` | Gameplay Ability / Gameplay Effect |
| `IA_` / `IMC_` | Input Action / Input Mapping Context |
| `LS_` | Level Sequence |
| `M_` / `MI_` / `MF_` | Malzeme / Örnek / Fonksiyon |
| `NS_` | Niagara sistemi |
| `MS_` | MetaSound |
| `SM_` / `SK_` | Static / Skeletal Mesh |
| `L_` | Seviye |
| `ST_` | StateTree |
| `EQS_` | Ortam sorgusu |

**Seviye yapısı [ÖNERİLEN]:** Her bölüm bir persistent level + bölge başına stream edilen alt seviyeler (`L_Ch1_RustyRain_P`, `L_Ch1_Yard`, `L_Ch1_Labyrinth`, ...). Sinematik alt seviyeleri ayrıdır. Bölgeler arası geçiş koridorları, yükleme ekranı olmadan stream'i gizler.

### 14.6 Hata ayıklama konsol komutları [ZORUNLU]
```text
aegis.God 0|1                    Ölümsüzlük
aegis.GiveAllWeapons             Tüm silahlar
aegis.GiveResources N B          N Nano-Alaşım, B Biyo-Polimer
aegis.Chrono.Infinite 0|1        Sonsuz Chrono barı
aegis.Overdrive 0|1              Overdrive aç/kapa
aegis.AI.Freeze 0|1              Tüm yapay zekâyı dondur
aegis.AI.ShowDetection 0|1       Algılama konileri ve göstergeleri
aegis.AI.ShowTokens 0|1          Saldırı jetonlarını göster
aegis.Arena.Skip                 Mevcut arenayı bitir
aegis.Checkpoint.Next|Prev       Checkpoint atla
aegis.Chapter N                  Bölüm N'nin başına git (kanonik envanterle)
aegis.Loot.Debug 0|1             Ganimet algoritması kararlarını ekrana yaz
aegis.Economy.Report             Seviyedeki tüm zulaları ve toplamı yazdır (Bölüm 4.12 ile karşılaştır)
aegis.Style.Debug 0|1            Stil puanı ayrıntısı
```

### 14.7 Performans hedefleri
| Hedef | Değer |
|---|---|
| Önerilen sistemde kare hızı | 60 FPS sabit (1440p, Yüksek, TSR) |
| Yüksek yenileme modu | 120 FPS hedefi (Orta ayarlar, isteğe bağlı) |
| Girdi gecikmesi | Mümkün olan en düşük (Reflex/benzeri desteği değerlendirilir) |
| Aynı anda aktif düşman | En fazla 14 (arena), 20 (senaryolu anlar, basitleştirilmiş AI ile) |
| Niagara parçacık bütçesi | Bölüm başına profillenir; Chrono-Reflex sırasında ek bütçe |
| Bölüm yükleme | SSD'de 15 sn altı; bölüm içinde yükleme ekranı yok |

---

## 15. GELİŞTİRME YOL HARİTASI

| Kilometre taşı | İçerik | Bitiş kriteri |
|---|---|---|
| **M0: Prototip (gri kutu)** | Hareket seti, Wraith + Breacher, Glory Kill, Chrono-Reflex, 1 düşman rolü, gri kutu arena | Hareket ve vuruş hissi oyun testinde "eğlenceli" bulunur. Hareket değerleri kilitlenir. |
| **M1: Çekirdek sistemler** | 3 düşman rolü + saldırı jetonu + AI Director, ganimet algoritması, algılama/gizlilik, tezgâh ve ekonomi, kayıt/checkpoint, HUD | Gri kutu bir bölümde Gölge ve Fırtına rotaları uçtan uca oynanır. |
| **M2: Dikey dilim = Bölüm 1** | Bölüm 1 tam görsel kalite, Malik, sorgu sahnesi, sinematikler, ses ve müzik | Bölüm 1 "yayınlanabilir kalite"de. Tüm kabul kriterleri sağlanır. |
| **M3: İçerik üretimi** | Bölüm 2–4 (gri kutu → final), Kodiak/Vektor/ARC-9, bosslar, Emre yapay zekâsı | Bölümler uçtan uca oynanır, süre bütçeleri tutar. |
| **M4: Final** | Bölüm 5, Vural, Sterling, Overdrive, final sinematiği (LANTERN) | Oyun baştan sona oynanır. |
| **M5: Cila** | Ekonomi dengesi, zorluk seviyeleri, erişilebilirlik, performans, yerelleştirme | Tam oyun testi: ortalama süre 80–100 dk, ekonomi %60 ± 5. |

**Kural [ZORUNLU]:** Bir kilometre taşının bitiş kriteri sağlanmadan sonrakine geçilmez. Bölüm 2–5'in sanat üretimi, Bölüm 1 dikey dilimi onaylanmadan başlamaz.

---

## 16. CLAUDE CODE İÇİN ÇALIŞMA DİREKTİFLERİ

Bu bölüm, bu dokümanı kullanarak kod yazan bir yapay zekâ asistanı (Claude Code) için doğrudan talimattır.

### 16.1 Genel kurallar
1. **Önce oku, sonra yaz.** Bir sistemi uygulamadan önce bu dokümandaki ilgili bölümü ve Bölüm 14'ü oku. Çelişki varsa kod yazmadan önce belirt.
2. **Kilometre taşı sırasına uy** (Bölüm 15). Kullanıcı aksini söylemedikçe M0'dan başla.
3. **Sayıları koda gömme.** Bu dokümandaki tüm [AYAR] değerleri Data Asset ya da Data Table varsayılanı olarak girilir. C++'ta yalnızca güvenli yedek varsayılanlar bulunur.
4. **Her sistemle birlikte:** (a) Bölüm 14.6'daki ilgili konsol komutu, (b) kısa bir test haritası ya da otomasyon testi, (c) kodun başına bu dokümanın hangi bölümünü uyguladığını belirten bir yorum (`// GDD §4.5 Chrono-Reflex`).
5. **Adlandırma kurallarına uy** (Bölüm 14.5). Yeni bir önek gerekiyorsa önce sor.
6. **Kapsam dışına çıkma.** Bölüm 1.4'teki [YASAK] özellikler eklenmez. Dokümanda olmayan bir özellik gerekirse önce öner, onay alınmadan uygulama.
7. **Twist gizliliği (Bölüm 3.2):** Oyuncu yüzü stringlerde, asset adlarında, yorumlarda ve commit mesajlarında Kerem'in rolünü açıklayan kelime kullanma. Bu konudaki tüm içerik için `Lantern` kod adını kullan.
8. **Oyuncuya görünen tüm metinler** String Table'larda (`ST_UI`, `ST_Dialogue_ChN`, `ST_Barks`) tutulur. Kodda ya da Blueprint'te düz metin yazılmaz.
9. **Sinematik ve diyalog metinleri** bu dokümandan birebir alınır. Değişiklik önerisi varsa ayrı belirtilir.

### 16.2 İlk görev listesi (M0)
1. UE5 C++ proje iskeleti: Bölüm 14.2 modülleri, klasör yapısı, Enhanced Input (Bölüm 4.1 aksiyonları ve `IMC_Default`).
2. `AAegisPlayerCharacter` + birinci şahıs kamera + vizör çerçevesi overlay'i.
3. `UAegisCharacterMovementComponent`: koşu, çift zıplama, coyote time, zıplama tamponu, kayma (momentum + kayma-zıplama zinciri), dash (2 şarj + i-frame), Hidrolik Çakılma, iniş şok dalgası, mantle. Değerler `DA_MovementTuning`'den.
4. GAS kurulumu: `UAegisAttributeSet_Vitals`, `UAegisAttributeSet_Combat`, hasar `GameplayEffect`'i (zırh %70 / can %30 bölüşümü).
5. `AAegisWeaponBase` + `UAegisWeaponData`; Wraith (hitscan, otomatik) ve Breacher (saçma, yarı/tam otomatik).
6. Gri kutu düşman (Saldırgan rolü, basit StateTree: algıla → koş → yakın saldırı), sendeleme durumu, `UGA_GloryKill` (yer tutucu animasyonla).
7. `UGA_ChronoReflex` (global time dilation + oyuncu telafisi, post-process, ses low-pass).
8. `UAegisLootSubsystem` (Bölüm 4.7, debug çıktısıyla).
9. Gri kutu test arenası `L_Test_Movement` ve `L_Test_Arena`.
10. Bölüm 14.6'daki M0 kapsamındaki konsol komutları.

### 16.3 Repo entegrasyonu için öneri
Bu dosyayı repoda `docs/GDD.md` olarak sakla ve proje kökündeki `CLAUDE.md` dosyasına şunları ekle:
```markdown
# Proje: AEGIS: ZERO HOUR (UE5, C++)
- Kanonik tasarım kaynağı: docs/GDD.md. Bir sistemi uygulamadan önce ilgili bölümü oku.
- Ayarlanabilir sayıları koda gömme; Data Asset / Data Table kullan (GDD §14.1).
- Adlandırma ve klasör yapısı: GDD §14.5. Konsol komutları: GDD §14.6.
- Kilometre taşı sırası: GDD §15. Talimatlar: GDD §16.
- Gizli final içeriği için yalnızca "Lantern" kod adını kullan; GDD §3.2 kurallarına uy.
```

---

## 17. AÇIK SORULAR (karar bekleyenler)
1. **Silah lisansları:** M1014 ve AK-74M adları gerçek askerî tanımlamalardır. Yayın öncesi kurmaca adlara (örn. "MK-14X Breacher", "K-74 Kodiak") geçilsin mi? Varsayılan öneri: kurmaca adlar.
2. **Yaş sınıflandırması:** Sorgu sahnesi ve Glory Kill'ler yüksek bir yaş sınırı (PEGI 18 / ESRB M) gerektirir. "Azaltılmış şiddet" modu bu sınıflandırmayı değiştirmez; bu kabul ediliyor mu?
3. **Yeni Oyun+:** Sıfır Saat zorluğunda yükseltmeler taşınsın mı? (İkinci oynanış, LANTERN ipuçlarının keşfi için önemli; taşınması önerilir.)
4. **İngilizce seslendirme:** Vural'ın küfürlü karakteri İngilizcede nasıl yerelleştirilecek? (Birebir çeviri yerine kültürel uyarlama önerilir.)
5. **Kahkaha kaydı:** Kerem'in ses oyuncusu oyunun büyük kısmında yalnızca eski kayıtlarda ve finalde konuşur. Rol dağılımında twist ses oyuncusuna ne zaman açıklanacak? (Öneri: yalnızca final kayıt seansında.)

## 18. OYUN TESTİ REVİZYONU — 21.12.2026 (Karahan)

Bu bölüm 21.12.2026 oyun testinden çıkan kararları toplar. Daha eski bir bölümle çelişirse **bu bölüm geçerlidir** (ilgili bölümde not var). Sıra, uygulama sırasıdır; her madde ayrı ayrı bitirilir, PIE'de oynanarak doğrulanır ve ayrı commit'lenir.

### 18.1 Emre — yoldaş yapay zekâsı 2.0 (Elizabeth modeli + gerçek çatışma) [ZORUNLU]
Referans: BioShock Infinite'teki Elizabeth (kaynak atma, oyuncuyu asla engellememe, sahnede "canlı" durma) + The Last of Us'taki Ellie (gerçek çatışma katkısı). Emre bir eskort yükü değil, **oyuncunun ikinci silahı ve can simididir**. §4.13'teki "düşük hasarlı tabanca, asla öldürmez" kuralı **kaldırılmıştır**.

**18.1.1 Silah ve çatışma**
- Emre'nin elinde her zaman görünür bir silah vardır: kompakt makineli tabanca (Wraith'in sivil sürümü, kendi modeli, el kemiğine takılı). Kılıfsız; gizlilikte namlu aşağıda taşınır.
- **Hedef seçimi (puanlama) [AYAR]:** oyuncuya ateş eden düşman +40, oyuncuya 8 m'den yakın yakın-dövüşçü +35, oyuncuyu kuşatan (oyuncunun görüş konisi dışında) +30, Kırılgan nişancı lazeri açık +50, canı az (%30 altı) +15, Emre'ye uzaklık −1/m. Görüş hattı yoksa elenir. Hedef 1,5 sn'de bir yeniden seçilir; hedef değiştirme 0,4 sn tepki gecikmesiyle olur (insansı).
- **Atış:** 3–6 mermilik seriler, seriler arası 0,35–0,8 sn. İsabet olasılığı mesafeyle düşer (5 m: %75, 25 m: %35). Mermi başına 9 hasar (Operatör), DPS ≈ oyuncunun Wraith DPS'inin %30'u. **Öldürebilir.** Glory Kill için sendeleyen düşmanı **öldürmez** (oyuncuya bırakır, "Abi, senin!" barkı).
- **Mevzi:** Emre oyuncunun 4–9 m yanında/arkasında, oyuncunun nişan konisinin (±25°) dışında, siper değeri olan bir nokta seçer (EQS benzeri örnekleme: 16 aday nokta; görüş hattı, siper yüksekliği, oyuncuya mesafe, düşmanlara mesafe puanlanır). Mevzi 2 sn'de bir değerlendirilir; yerinde iyi bir siper varsa kalır.
- **Siper davranışı:** Siper arkasında çömelir, ateş ederken kenardan eğilir/doğrulur, şarjör değiştirirken (2,2 sn, 30 mermi) tam siper alır ve barkı vardır ("Şarjör!").
- **Düşmanlar Emre'yi hedef almaz** (Elizabeth modeli; oyuncunun dikkati bir eskortu korumaya bölünmez). Emre ölümsüzdür; yine de mermi sesi ve yakın patlamada siper alır, sinerek "Ah! Kafamı uçuruyorlardı!" der ve çatışmaya döner, böylece sahnede canlı görünür.
- **[YASAK]** Emre oyuncunun yolunu kapatmaz, oyuncunun nişan hattına girmez (nişan konisine girerse 0,2 sn içinde yana çekilir), kapı ağzında durmaz.

**18.1.2 Kaynak verme ("Abi, tut!") — kamera kilidi**
- **Tetik [AYAR]:** oyuncu canı ≤ %35 → can paketi; elindeki silahın toplam mermisi ≤ %20 → mermi kutusu. Bekleme: can 45 sn, mermi 30 sn (birbirinden bağımsız). Emre oyuncuya 18 m'den uzaksa önce yaklaşır.
- **Sahne (toplam ≈ 1,3 sn):**
  1. Emre bağırır ("Abi, tut!" / "Al şunu!" — her tür için 4+ varyasyon) ve atış animasyonuna başlar.
  2. Oyuncunun kamerası Emre'ye **kilitlenir**: 0,25 sn'lik yumuşak dönüş (ease-out), Emre'nin göğüs hizasına bakar. Kilit boyunca oyuncu ateş edemez, dönemez; hareket edebilir.
  3. Paket havada parlak bir iz bırakarak gelir (0,5 sn yay), oyuncu yakalar (FP sol el yakalama hareketi + ses), etki anında uygulanır: can +60 / mermi: elindeki silah havuzunun %50'si.
  4. Kilit kalkar; kamera oyuncunun kilitten önce baktığı yöne 0,2 sn'de geri döner.
- **Dokunulmazlık:** Kilidin başından sonuna + 0,5 sn tampon; oyuncu hiçbir kaynaktan hasar almaz (ekranda ince mavi kenar parıltısı bunu belli eder).
- Gizlilikte, sinematiklerde ve boss intro'sunda kaynak verme yapılmaz (beklemeye alınır).

**18.1.3 Yere düşme ve EMP ile kaldırma (Elizabeth "revive" modeli)**
- Emre'nin bulunduğu bölümlerde oyuncunun canı 0'a indiğinde, kaldırma hazırsa (**bekleme 300 sn [AYAR]**) oyuncu ölmez, **yere düşer**:
  - Kamera 0,4 sn'de yere iner (göz 45 cm), hafif yan yatar; ekran gri-kırmızı, kalp atışı sesi, bulanık kenarlar.
  - Silah kullanılamaz, yetenek yok; yalnızca yavaşça bakınabilir ve 60 cm/sn sürünebilir.
  - Yerdeyken oyuncu hasar almaz; **kan kaybı süresi 25 sn** (ekranda dairesel sayaç). Süre biterse normal ölüm (checkpoint).
- **Emre'nin kurtarması:**
  1. Emre koşarak oyuncuya yönelir ("Abi! Dayan, geliyorum!").
  2. 8 m içine girince bir **EMP bombası** atar: 0,6 sn uçuş, patlamada mavi elektrik küresi + şok dalgası, 1200 cm yarıçap.
  3. EMP etkisi: alandaki tüm düşmanlar **5 sn sersemler** (titrer, silah indirir, elektrik kıvılcımları), oyuncudan uzağa doğru **itilir** (merkeze yakınlık ile 600–1200 cm/sn itme, yere düşer ve kalkar). Bosslar sersemlemez, yalnızca 1,5 sn yavaşlar.
  4. Emre oyuncunun yanına diz çöker, 2,5 sn kaldırır (oyuncu ekranında Emre'nin eli uzanır, kamera kalkar).
  5. Oyuncu %50 can ile kalkar, 2 sn dokunulmazlık.
- Kaldırma bekleme sürecindeyse (300 sn dolmamışsa) ölüm normaldir. HUD'da küçük bir "Emre — KALDIRMA HAZIR / 4:12" göstergesi vardır.
- Bölüm 1'de (Emre yok) yere düşme yoktur.

**18.1.4 Canlılık**
- Boşta: etrafa bakar, silahını kontrol eder, oyuncu uzun süre durursa yorum yapar. Oyuncu ona bakınca bakışlarına karşılık verir (baş takibi).
- Çatışma barkları: düşman uyarısı, öldürme ("İndirdim!"), oyuncu öldürünce övgü, oyuncu hasar alınca endişe. Aynı bark 20 sn içinde tekrar etmez.

**Test kriterleri:**
- [ ] Bir arenada Emre en az bir düşmanı öldürür ve oyuncunun nişan konisine 1 sn'den fazla girmez.
- [ ] Can %35 altına düşünce 2 sn içinde kaynak verme sahnesi başlar; kilit boyunca alınan hasar 0'dır.
- [ ] Yerdeyken EMP düşmanları sersemletir ve iter; oyuncu %50 canla kalkar; ikinci düşüş 300 sn dolmadan normal ölümdür.

### 18.2 Bosslar: denize düşme ve giriş sinematiği [ZORUNLU]
- **Denize düşme yasak:** Hiçbir oyuncu karakteri ve hiçbir boss denize/boşluğa düşemez.
  - Rıhtım ve iskele kenarları görünmez **pawn engelleyici** duvarlarla (Pawn kanalı Block, Visibility Ignore — mermi geçer) çevrilir; 300 cm yüksekliğinde.
  - Güvenlik ağı: Bir pawn deniz seviyesinin altına inerse (boss ve oyuncu) son güvenli zemin noktasına geri konur (oyuncu: 10 hasar + kısa siyah geçiş; boss: navmesh üzerindeki en yakın noktaya ışınlanır). Boss'un itilmesi/kancayla yer değiştirmesi asla navmesh dışına bitmez.
- **Boss giriş sinematiği (ilk karşılaşma):**
  - Oyuncu boss arenasına girdiğinde kontrol 4,5 sn alınır; tüm düşmanlar ve boss beklemede, oyuncu dokunulmaz.
  - Sinema çubukları (letterbox) 0,3 sn'de açılır. Kamera **alçak açıdan** (bel hizası, yukarı bakar) boss'a yaklaşan bir dolly ile yakın çekim yapar; hafif el kamerası sarsıntısı, alan derinliği.
  - Boss bir **hükmetme hareketi** yapar (Malik: kancasını yere vurur ve zinciri çeker; Frost: buz kalkanını yere çakar, buhar). Darbe anında kamera sarsıntısı + düşük frekanslı vuruş sesi + müzik vuruşu.
  - İsim kartı (§8): büyük stilize tipografi, ekranın sol altından kayar: **"KAPTAN 'KANCA' MALİK — LİMANIN SAHİBİ"** / **"WARDEN FROST — BEYAZ SESSİZLİĞİN BEKÇİSİ"**.
  - Kamera oyuncuya 0,5 sn'de geri döner, çubuklar kapanır, boss saldırıya geçer. Checkpoint'ten tekrar denemede sinematik 1,5 sn'lik kısa sürüme iner ve herhangi bir tuşla geçilebilir.

### 18.3 Bölüm 2 boss enerji duvarı (lazer ızgarası) [ZORUNLU]
- **Sorun (21.12.2026):** Lazer ızgarası hiçbir şekilde aşılamıyordu; oyuncunun ne yapacağı belirsizdi.
- **Kural:** Faz 1'deki lazer ızgarası yalnızca Emre'nin 3 terminali hack'lemesiyle iner (§7.2). Hack, yakındaki düşmanlar yüzünden **sonsuza dek duramaz**: muhafız dalgası sırasında hack yavaşlar (×0,4) ama durmaz; Emre hack sırasında saldırıya uğramaz.
- **Netlik:**
  - Faz 1 başında Emre: *"Abi, bu lazerler terminallere bağlı! Ben açarım, sen beni koru!"*; VALKYRIE hedef metni: **"EMRE'Yİ KORU — LAZER ŞERİDİ 1/3"**.
  - Her terminalden lazer şeridine giden yerde parlayan kablo ışıkları; aktif terminalin üstünde dünyaya yerleşik ilerleme halkası (yüzde).
  - Şerit kapanınca kıvılcım + "ŞERİT KAPANDI" sesi, kalan şerit sayısı HUD'da.
- **Test:** `ch2play` botu Frost'a erişene kadar ızgarayı aşar; insan oyuncu ilk denemede ne yapacağını 10 sn içinde anlar.

### 18.4 Gökyüzü [ÖNERİLEN → ZORUNLU]
- Her bölümün kendi gece gökyüzü küresi: prosedürel yıldız alanı (3 katman, farklı parlaklıkta, hafif titreşim), Samanyolu bandı, ay ve hâlesi, yavaş kayan bulut katmanı (yıldızların bir kısmını örter).
- Bölüm 1 (Paslı Yağmur): yağmur bulutları arasında yer yer açıklık; ay turuncu liman ışıklarının üstünde soğuk mavi kontrast.
- Bölüm 2 (Beyaz Sessizlik): açık kutup gecesi, yoğun yıldız + yeşil-mor kutup ışıkları (aurora), dış avlularda görünür.
- Gökyüzü sahneyi aydınlatmaz (yalnızca görsel); pozlama ile yanmaz (emissive ≈ sahne pozlamasına göre ayarlı).

### 18.5 Patlayıcı kırmızı variller [ZORUNLU]
- Haritalardaki tüm kırmızı variller patlayıcıdır (yakıt etiketi, alev uyarı işareti, hafif hasarlı görünüm).
- **Tetik:** Herhangi bir kurşun/patlama/yakın dövüş isabeti varili tutuşturur; 0,15 sn sonra patlar (yakındaki variller zincirleme, aralarında 0,25 sn).
- **Etki [AYAR]:** 650 cm yarıçap. Merkezde 450 hasar, kenarda 120 (doğrusal düşüş, görüş hattı gerekmez ama duvar arkası ×0,3).
  - Saldırgan, Destek ve Kırılgan sınıfları yarıçapın 2/3'ü içinde **tek patlamada ölür**; ölüm patlama ölümüdür: 2–4 uzuv kopar (patlama yönünde fırlar), gövdede ağır kan, büyük kan patlaması + duvar/zemin sıçratmaları.
  - Ağır/elit/boss: hasar alır, sendeleyebilir; bosslar ×0,5.
  - Oyuncu: kendi patlamasından en fazla 60 hasar (yakın), itme.
- **Görsel ve ses:** Ateş topu, şok halkası, kıvılcım ve yanan parçalar, kara duman sütunu (8 sn), zeminde yanık izi, kısa süreli turuncu ışık; varil gövdesi yırtılmış halde savrulur. Patlama sesi + metal gıcırtısı, kamera sarsıntısı mesafeye göre.

### 18.6 Gore ses efektleri [ZORUNLU]
- Ayrı ses kümeleri (her biri 4+ varyasyon, rastgele perde ±%8): kemik kırılması/kopması, uzuv parçalanması (ıslak yırtılma), kan fışkırması, kanın yere sıçraması/damlaması, kafa patlaması, et darbesi (kurşun isabeti).
- Kaynak: ücretsiz, hesap gerektirmeden indirilebilen ve ticari kullanıma izin veren siteler (CC0 / kendi serbest lisansı). Her ses için kaynak + lisans `ThirdPartyLicenses/` içinde kayıt altına alınır.
- Ses sınıfı SFX, gore sesleri mesafeyle hızlı söner (yakın 25 m), aynı anda en fazla 6 gore sesi.

### 18.7 Gizli öldürme (takedown) animasyonları [ZORUNLU]
- Arkadan gizli öldürme artık tam bir birinci şahıs sahnesidir (toplam 1,6 sn, oyuncu dokunulmaz):
  1. Kaelen'in sol eli düşmanın ağzını kapatır/boynunu kavrar (kamera hafifçe düşmana çekilir).
  2. Sağ el bilek bıçağıyla boyun/kaburgaya saplar (2 varyasyon: boyun, sırt); kan fışkırır, düşman çırpınır.
  3. Düşman sessizce yere indirilir (kamera aşağı eşlik eder), ragdoll'a geçer.
- Düşman tarafında senkron tepki animasyonu (kasılma, çırpınma, diz çökme). Oyuncu ve düşman birbirine göre hizalanır (arkada 70 cm).
- Ses: boğuk nefes, bıçak saplanma, kemik çatırtısı (18.6), sessiz yere iniş.

### 18.8 Glory Kill arayüzü ve animasyonları [ZORUNLU]
- **Arayüz:** "GLORY KILL (F)" yazısı kaldırılır. Yerine sendeleyen düşmanın başının üstünde dünyaya bağlı bir **infaz işareti**:
  - Dönen, nabız atan turuncu elmas çerçeve + ortasında tuş glifi [F]; çerçevenin etrafında kalan sendeleme süresini gösteren dairesel bir sayaç.
  - Menzile (250 cm) girince işaret büyür, beyazlaşır ve hafif "kilit" sesi çalar; menzil dışında yarı saydam.
  - Ekran kenarındaysa ekran kenarına yapışan bir ok olarak görünür.
- **Animasyonlar** (§4.8 kütüphanesini günceller, öncelik sırasıyla):
  1. **Kafa koparma (ön):** sol el kafayı saçından/kaskından kavrar, sağ yumruk göğse çakar, sol el kafayı gövdeden koparır; boyundan kan fışkırması (2 sn), kafa elde kalır sonra atılır.
  2. **Hidrolik yumruk (ön):** yüze yumruk, kafa patlar.
  3. **Bıçak (arka):** ense/sırta bilek bıçağı, düşman öne çöker.
  4. **Uzuv koparma (yan):** kolu yakalayıp omuzdan koparma, kolu düşmana vurma.
- Kamera: tek ve sert bir kamera hareketi, 0,8–1,1 sn, sonunda 0,15 sn blend ile önceki bakışa döner (§4.8).

### 18.9 Çevre nesnelerinin ölçeği [ZORUNLU]
- Workbench, masa, sandalye, dolap vb. çevre nesneleri gerçek dünya ölçüsüne getirilir (oyuncu göz yüksekliği 170 cm):
  - Workbench tezgâh yüzeyi 95 cm, masa 75 cm, sandalye oturağı 45 cm, kapı 210 cm, dolap 180–200 cm.
- Ölçek, nesnenin mesh sınırlarından otomatik ölçülerek düzeltilir; düzeltme betiği tekrar çalıştırılabilir olmalı.

### 18.10 Diyalog ve müzik dengesi [ZORUNLU]
- Bir seslendirme çalarken müzik **−9 dB** (×0,35), ortam −4 dB (×0,63) kısılır (ducking). Atak 0,15 sn, bırakma 0,8 sn.
- Seslendirme sınıfı her zaman 2D, merkezde, sıkıştırmalı ve +2 dB; telsiz konuşmaları hafif bant geçiren filtreli.
- Ayarlar menüsündeki Ses (Voice) kaydırıcısı ducking'i değiştirmez.

### 18.11 Bölüm 1 binaları [ZORUNLU]
- Bölüm 1'deki kutu görünümlü binalar Blender'da yeniden modellenir: pencere çerçeveleri ve girintileri, kat silmeleri, çatı parapetleri ve korkulukları, yangın merdivenleri, borular, klima üniteleri, pahlı kenarlar, kapı girintileri ve sundurmalar.
- Orta detay (bina başına 2–8k üçgen), oyunun mevcut liman malzemeleri (M_PortWeathered) ile uyumlu UV'ler (dünya ölçekli kutu UV).
- Kaynak dosyalar (.blend + .fbx) repoya yüklenir (`Tools/Content/Models/Buildings/`), içeri aktarma bir betikle yapılır; mevcut binaların konum/boyut/çarpışması korunur.


## 19. OYUN TESTİ REVİZYONU 2 — 22.12.2026 (Karahan)

Bu bölüm önceki bölümlerle çelişirse **bu bölüm geçerlidir**.

### 19.1 Silahlar [ZORUNLU]
- **Wraith (SMG):** atış hızı dörtte bir düşer: 820 → **615 RPM**.
- **Breacher (pompalı):** orta sınıf bir düşman gövdeye **2**, kafaya **1** atışta ölür (0–10 m). Ölümcül atış düşmanı **50 cm** geriye savurur; ölümcül kafa atışında kafa parçalanır. Vuruş sarsıcıdır: kısa hit-stop, kamera sarsıntısı, kan bulutu, ağır ses.
- **Nişan (sağ tık):** kamera hiçbir silahta modelin içine girmez; nişangâh ekran ortasındadır.
- **Yürüme:** kollar ve silah titremez; adımla uyumlu, yumuşak ve düşük genlikli tek bir salınım vardır.

### 19.2 Düşman okunabilirliği [ZORUNLU]
- Düşman modelinin tamamını boyayan renkler kaldırılır (vurulunca beyaz, saldırıdan önce sarı).
- Saldırı uyarısı: silahın ya da vuran elin ucunda kısa, küçük, **sarı bir mercek parlaması** (0,25–0,35 sn). Göze batmaz.
- §5.2'deki "telegraph" kuralının süresi değişmez, yalnızca görüntüsü değişir. Glory Kill işareti (§18.8) kalır; sendeleyen düşmanın gövdesi turuncuya boyanmaz (22.12.2026).

### 19.3 Ragdoll [ZORUNLU]
- Ceset hiçbir durumda havada donmaz: fizik ancak vücut yerde ve durgunken kapanır; kapanırken konum değişmez (ışınlanma yok).
- Vücudun ağırlığı vardır: gerçekçi parça kütleleri, eklem sınırları ve sönüm; ölümden sonraki ilk an kaslar kısmen direnir (Euphoria benzeri: dizler çözülür, eller yaraya ya da yere gider), sonra gevşer.

### 19.4 Kan ve mermi izleri [ZORUNLU]
- Mavi kan tamamen kaldırılır. Sibernetik düşmanlar da kırmızı kan ve kıvılcım verir.
- Yerdeki ve duvardaki kan boya gibi durmaz: ince kenar, koyulaşan orta, pürüzlülük farkı (ıslak parlaklık), damlacıklar, zamanla kuruma.
- Mermi izleri derinlikli görünür (parallax): delik, kırık kenar, yüzeye göre beton / metal / ahşap / cam / buz türleri.

### 19.5 Harita sınırları ve ışıklar [ZORUNLU]
- Oyuncu hiçbir bölümde haritanın dışına çıkamaz (görünmez duvarlar; mermiler geçer).
- Havada asılı duran ışık kaynağı kalmaz: her ışığın bir armatürü olur ya da ışık kaldırılır; parlaklık sahneye göre kısılır.

### 19.6 Kontrol tanıtımı [ZORUNLU]
- Bölüm 1'in başında tuşları tanıtan bir HUD kartı: hareket, koşma, kayma, atılma, çift zıplama, nişan, yakın dövüş, **Chrono-Reflex**, Glory Kill, gizli öldürme, etkileşim. Tuşlar gerçek atamalardan okunur.
- Chrono-Reflex ilk kez kullanılabilir olduğunda ve ilk ihtiyaç anında ayrıca hatırlatılır. Duraklatma menüsünde aynı liste bulunur.

### 19.7 Atmosfer [ZORUNLU]
- Her bölümün kendi hava kimliği vardır; efekt yoğunluğu bugünkünün **en az 2 katı**.
- **Bölüm 1:** daha hızlı ve oyuncunun yüzüne doğru eğimli yağmur, ekranda akan damlalar, silahın üzerinde su damlaları, sıçramalar, zeminde akan su, sis, uzak şimşek.
- **Bölüm 1 finali:** helikopter inerken yer sarsılır, rüzgâr iter, su ve toz halkası yayılır, çevredeki parçalar savrulur.
- **Bölüm 2:** kar fırtınası, savrulan kar, nefes buharı, vizörde buzlanma.
- **Bölüm 3:** altın ışık huzmeleri, uçuşan kum, sıcak hava dalgalanması, kum fırtınası.

### 19.8 Bölüm 2 başlangıcı [ZORUNLU]
- İniş alanı bir buzul gibi hissettirir: buzul duvarları, buz sivrileri, çatlaklar, kar yığınları, donmuş araç ve kamp kalıntıları, uzakta dağ silueti (Blender modelleri repoda).

### 19.9 Yeni infazlar [ZORUNLU]
- Kafa koparma (mevcut, **değiştirilmez**) örnek alınır. Eklenecekler: kol koparma (iki yeni tür), **bacak koparma**, **yere itip kafasını ezme**, boğaz / gövde parçalama. Üslup acımasız ve ağırdır.

### 19.10 NVIDIA DLSS ve Reflex [ZORUNLU]
- Ayarlar menüsünde DLSS (Kapalı / Kalite / Dengeli / Performans / Ultra Performans / DLAA) ve Reflex (Kapalı / Açık / Açık + Boost). Desteklenmeyen kartta seçenek gri görünür ve oyun mevcut yöntemle (TSR) çalışır.

### 19.11 Bölüm 3 [ZORUNLU]
- §7.3 eksiksiz uygulanır; kalite en az Bölüm 1 ve 2 kadardır.


---

## 20. OYUN TESTİ REVİZYONU 3 (Emrecan, 22.12.2026)

### 20.1 Jet ile süzülme [ZORUNLU]
- Yüksekten düşerken **Space basılı tutulursa** zırhın jetleri düşüşü yavaşlatır; bırakınca normal düşüş devam eder. Ctrl ile yere çakılma hâlâ çalışır. Değerler `DA_MovementTuning` içindedir **[AYAR]**.

### 20.2 Ayak sesleri [ZORUNLU]
- Oyuncu, Emre, düşmanlar ve bosslar sekiz yüzeyde gerçek kayıtlı ayak sesi çıkarır. Oyuncunun adımı gerçek hıza ve yöne, düşmanlarınki animasyondaki ayağın yere değdiği ana bağlıdır. Zıplama ve inişin kendi sesi vardır; Tank ve bosslar ağırdır.

### 20.3 Tabanca ve plazma kılıcı [ZORUNLU]
- Oyuncu elindeki silahtan bağımsız olarak **her zaman** bir tabanca (2) ve iki elle tutulan bir plazma kılıcı (3) taşır; toplanan 5 silah sınırına girmezler, kayda yazılmazlar.
- **Tabanca:** 12'lik şarjör, sınırsız yedek mermi, tek tek ateş, 34 hasar. Zayıf ama hep hazır: mermi bitince oyuncu asla silahsız kalmaz. Kızak ve şarjör hareketlidir. Şarjör değişimi 1,5 saniyedir: eski şarjör düşer, yenisi takılır, kızak çekilir; her adımın kendi sesi vardır.
- **Plazma kılıcı:** yaklaşık 1,5 metrelik, iki elle tutulan bir kılıç: boynuzlu siyah kabza, ortasında yanan bir göz, dikenli çeneler arasında alev gibi akan bir namlu. Ele alınınca ateşlenir, uğuldar, çevreyi turuncuya boyar, savrulunca ışık izi bırakır.
  - **Sol tık:** üçlü geniş savurma (90 hasar, arkadan 2 kat, 2,8 m, en çok 4 düşman). Öldüren kesik, uzuvları kesik çizgisi boyunca ayırır.
  - **Sağ tık:** ağır yarma (200 hasar, 3 m) ve ileri fırlayan bir **plazma dalgası** (70 hasar, 11 m).
  - **Kendi infazları:** kılıç eldeyken F, rig infazları yerine kılıcınkileri oynatır: önden 4, arkadan 2, havadan 2 infaz ve 2 sessiz alt etme (§4.8, §4.9 kuralları aynen geçerli).
- Değerler `DA_Weapon_Pistol` / `DA_Weapon_Knife` **[AYAR]** (kılıcın silah kimliği kod ve kayıtlarda `Knife` olarak kaldı).

### 20.4 Daha çok mermi [ZORUNLU]
- Düşmanlar daha sık mermi düşürür (`DT_LootRules`: Rusher %55, Support %50, Glass Cannon %70, Elit %100); küçük kutu 20, evrensel şarjör 50 mermi; ihtiyaç düşüşü %45'in altında başlar.
- Üç bölümde açık **mermi sandıkları** vardır: arenalardakiler 50 saniyede bir yeniden dolar, yol üzerindekiler bir kez verir. Işığı yanan sandık doludur (`Tools/Env/place_ammo.py`).

### 20.5 Açılış [ZORUNLU]
- Oyun açılınca yaklaşık 18 saniyelik bir açılış oynar: ekip adları, yağmurda üç plan ve "ZERO HOUR" geri sayımı; sıfırda logo çizilir ve başlık ekranına geçilir. Herhangi bir tuş atlar; ana menüye dönünce tekrar oynamaz. Süreler ve metinler: Project Settings > Game > Aegis Opening **[AYAR]**.

### 20.6 Ölüm ekranı [ZORUNLU]
- Oyuncu ölünce silah elden düşer, görüş yere yıkılır ve **oyun durur**: düşmanlar, mermiler ve sesler ekranın arkasında devam etmez. Ateş, şarjör, savurma ve Chrono o anda biter. Yaklaşık 3 saniye sonra oyuncu son kontrol noktasında (yoksa bölüm başında) tam canla ve çalışan silahıyla döner. Ölüyken duraklatma menüsü açılmaz.


---

## 21. OYUN TESTİ REVİZYONU 4 — 23.12.2026 (Karahan)

Bu bölüm önceki bölümlerle çelişirse **bu bölüm geçerlidir**. Sıra, yapım sırasıdır: önce oyunu bozan hatalar, sonra her an ekranda olan şeyler (eller, silahlar, Emre), sonra bosslar, sonra haritalar, en son sunum. Her madde **oyunda oynanıp ekran görüntüsüne bakılmadan** bitmiş sayılmaz.

### 21.0 Ortak kalite ölçütü [ZORUNLU]
- Referanslar: Ultrakill (boss ritmi ve sahne), Trepang2 (silah tutuşu), Doom Eternal (infaz ağırlığı), kendi bot ara sahnemiz (kamera ve animasyon düzeyi).
- **Animasyon:** hiçbir hareket iki poz arasında düz geçiş değildir. Hazırlık → hız → darbe → taşma → oturma vardır; büyük kütle yavaş hızlanır, geç durur.
- **Efekt:** her darbe en az üç katmandır (parlama, parçacık, duman/toz) ve ışık ile ses taşır. Düz renkli dikdörtgen ya da küre bırakılmaz.
- **Model:** yeni modeller Blender'da kendimiz yaparız (kaynak betikleri repoda); kenarlar pahlı, yüzeylerde panel, vida, aşınma ve pürüzlülük farkı vardır.

### 21.1 Kontrol noktası ve ölüm [ZORUNLU]
- Ölünce dünya **durur** ve kontrol noktasına dönülünce bölüm **gerçekten o ana döner**: kontrol noktasından sonra ölen düşmanlar yeniden vardır, arenalar baştan başlar, kapılar ve bulmacalar o andaki hâlindedir. Kontrol noktasından önce yapılanlar yapılmış kalır.
- Uygulama: harita yeniden yüklenir (yükleme ekranının kısa hâli), kontrol noktasında alınan **ilerleme kaydı** geri uygulanır. Aynı kayıt diske yazılır, yani ana menüdeki CONTINUE da aynı ana döner.

### 21.2 Oynanış hataları [ZORUNLU]
- Pompalı hareket hâlinde ateş edince oyuncuyu geriye ışınlamaz (geri tepme yalnızca görüşte ve silahtadır).
- Düşman oyuncunun gözü önünde belirmez: doğuş noktası görüş alanında ve 25 m'den yakınsa başka nokta seçilir; hepsi görünüyorsa düşman bir kapıdan, attan ya da ışınlanma efektiyle girer. Dar, çıkışsız yerdeki doğuş noktaları kaldırılır; 20 sn oyuncuya ulaşamayan düşman görünmeyen başka bir noktadan yeniden girer.
- Tabanca, plazma kılıcı ve mermi sandıkları **kaldırılır** (§20.3, §20.4 iptal). Mermi bitince çözüm Glory Kill ve düşman düşüşleridir; sandık yerine düşüş oranı ayarlanır.

### 21.3 Eller ve silah tutuşu [ZORUNLU]
- Birinci şahısta tüm kol değil, **zırhlı eller ve ön kolun yarısı** görünür (Trepang2). Silah kadraja yakın, sağ alttadır, namlu hafifçe ortaya bakar.
- Kollar baştan modellenir: kalın plakalı eldiven, parmak zırhları, bilek contası, ön kol zırhı, dirsek ve üst kol. Parçalar kemiklere **katı** bağlıdır; infazlarda esnemez, incelmez.

### 21.4 Silahlar [ZORUNLU]
| Silah | Yeni tasarım | Hareketli parça | Nişan |
|---|---|---|---|
| Wraith | Kompakt SMG, delikli namlu kılıfı | Sürgü, şarjör, tetik | Mini holo |
| Breacher | Teknolojik pompalı: çift raylı, enerji bobinli, dipçikli | Pompa, kovan kapağı, bobin halkaları, soğutma kapakları | Kırmızı nokta |
| Kodiak | Ağır tüfek, **dürbün yok** | Sürgü, şarjör, namlu freni | **Kırmızı nokta** |
| Vektor | Yerçekimi silahı | Dönen halka, açılan çeneler | Holo çerçeve |
| ARC-9 | Ark tüfeği (artık kendi modeli var) | Kondansatör halkaları, elektrotlar | Kırmızı nokta |
- Beşi de Blender'da sıfırdan, sert yüzey olarak yapılır; yapay zekâ üretimi modeller kaldırılır.
- **Sağ tık her silahta nişandır.** Eskiden sağ tıkta olan ikincil ateş ayrı tuşa taşındı (C / orta tık): Breacher tam otomatik, Kodiak şok bombası, Vektor dalga, ARC-9 küre. Kodiak'ın çift dokunuşu kalktı; hızlı nişan alırken yanlışlıkla bomba atıyordu.
- **İnceleme:** her yeni silah ilk alındığında o silaha özel bir hareket oynar (silah çevrilir, mekanizması çalıştırılır), arka plan **odak dışı** kalır. Aynı hareket bir tuşla istenince de oynar; ateş, nişan ya da hasar hareketi keser.

### 21.5 Ana karakter [ZORUNLU]
- Kaelen'in bulanık modeli keskinleştirilir: dokular yükseltilir, zırh plakaları gerçek geometriyle yeniden yapılır, ellerin parmakları düzgün modellenir.
- **Uygulama:** zırh Blender'da betikle yeniden modellendi (`Tools/Content/Models/Kaelen`): eski modelin ölçüleri ışınla alınır, üstüne yaklaşık 200 ayrı plaka, vizörlü kask, omuzluk, dizlik, bot ve kılıf gelir. İskelet aynıdır, bütün animasyonlar çalışır. Kollar ve eller birinci şahıstakiyle aynı parçalardır; tekme ve ezmede görünen bacak da bu modeldendir.

### 21.6 Glory Kill [ZORUNLU]
- Hareketler yavaşlar: kol hızı insanüstü değil, ağır; kopma anından önce **direnç** görülür. Yeni infazlar eklenir ve aynı infaz **arka arkaya gelmez** (son iki infaz çekilişten çıkar).
- **Uygulama:** hız ölçüyle sınırlıdır (uzanan el ort. 1,5 m/sn, vuran el 3,3 m/sn, bakış 85°/sn); direnç anı eskisinin 1,55 katıdır; bir infaz en çok 2,8 sn sürer. 21 infaz vardır. Yeniler: **kafatası ezme, kafa atma, aparkat** (ön), **bel kırma, bıçakla baş kesme** (arka), **düşerken kafa koparma** (hava).

### 21.7 Emre [ZORUNLU]
- Durma, yürüme, koşma, dönme, siper, ateş, şarjör, zıplama ve yaralı kaldırma animasyonları vardır; ayakları kaymaz.
- **Kurtarma:** oyuncu düşünce Emre koşar; çevrede düşman varsa **EMP bombası** kurar, dalga düşmanları oyuncudan geriye savurur ve sersemletir, sonra diz çöker, **elini uzatıp** oyuncuyu kaldırır. Oyuncu Emre'nin elini birinci şahıstan görür.
- **Düşman uyarısı:** Emre "sağda", "yukarıda" dediğinde yön **oyuncunun bakışına göredir** ve söylediği düşmanın başında 4 sn bir işaret görünür (ekran dışındaysa kenarda ok).

- *Uygulama (23.12.2026):* `UAegisLocomotionAnim` + `DA_Loco_Rifle`; silahı Wraith; kurtarma 2,5 sn, el 0,95. saniyede tutulur; EMP modeli Blender'da yapıldı. Yönü yanlış olacak replik söylenmez.

### 21.8 Bosslar: imza [ZORUNLU]
| Bölüm | Boss | İmza (yalnızca onda var) |
|---|---|---|
| 1 | Malik | **Liman:** vinçten konteyner düşürür, zinciriyle yakıt varili savurup yeri yakar, kancayla oyuncuyu çeker |
| 2 | Frost | **Dondurma:** buz ışını ya da dalgası oyuncuyu dondurur; donukken yalnızca donma hasarı işler, kimse ateş etmez, **F'ye 3 kez** basmak buzu kırar. Ayrıca yerden buz dikenleri |
| 3 | Kolos | §21.9 |
| 4 | Kastor ve Polluks | **Bağ:** aralarındaki elektrik zinciri arenayı tarar; biri düşünce öteki onun silahını kapar |
| 4 | Vural | **Kurt:** duman perdesi ve sahte görüntüler, işaretli dalış, sırtına ışınlanma |
| 4 | Sterling | §21.10 |

### 21.9 Bölüm 3 bossu: KOLOS [ZORUNLU, EN YÜKSEK ÖNCELİK]
**Fikir:** Matkap çukurunun arkasındaki uçurumdan yalnızca **kafası** görünen dev bir mekanik heykel. Bölüm boyunca bir anıt sanılır. Haddad onu uyandırır ve içinden konuşur. Eski "Matkap-Kolos" zırhının yerini alır.

- **Ölçek:** kafa yaklaşık 9 m, omuz genişliği yaklaşık 38 m, ayağa kalkınca arenanın üstünde yaklaşık 40 m. Oyuncu hep **aşağıdan** bakar.
- **Model:** kızıl taşa gömülmüş dövme demir ve pirinç; yarık yüz maskesi, iki göz, göğüste fırın ızgarası. Çalışan parçalar: sol omuzda **pistonlar**, sağ omuzda dönen **dişliler ve volan**, boyunda körük, göğüste türbin, sırtta egzoz bacaları.
- **Uyanış sahnesi:** süre müziğin kendisidir (`Colossal War Horn`, ölçülen 39,6 sn):

| Müzik (sn) | Ses | Görüntü |
|---|---|---|
| 0–2,3 | sessizlikten bas | Uzak plan: çukur ve arkadaki kafa. Kamera **yaklaşık 10 m** süren yavaş bir yaklaşmaya başlar |
| 2,4 | ilk metal sesi | Gözlerin içinde ilk kıpırtı; omuzlardan kum dökülür |
| 6,5–12 | sürtünen metal, org | Dişliler ağır ağır döner, pistonlar basınç alır |
| 12,5–16,5 | alçalan bas, sessizlik | Her şey durur. Kamera gözün önünde |
| **17,0** | **büyük darbe** | Gözler **kırmızı** patlar. Sağ el uçurumun kenarına iner, kenar kırılır |
| 17–25 | ağır vuruşlar, sönüş | Gövde yükselmeye başlar, taş ve kum akar |
| **26,2** | **ikinci darbe** | Sol el iner; kollar gövdeyi yukarı iter |
| 28,0–35 | **savaş borusu** | Ayağa kalkar, bacalardan buhar fışkırır, başını kaldırıp kükrer |
| 35,5 | bas düşüşü | Tam boy, arenanın üstüne eğilir; isim kartı |
| 39,6 | biter | Kontrol oyuncuda, `BOSS3SONG` başlar ve döner |

- **Saldırılar:** kaya fırlatma (yerden söker, 1,6 sn hazırlık, düşeceği yer işaretli), **yumruk** (gölgesi yere düşer, şok halkası zıplanarak geçilir), iki yumrukla vurma (iki halka), kolla süpürme (kayılarak ya da çift zıplanarak geçilir), göz ışını (3. faz). Her yumruk ekranı sarsar, tozu kaldırır, çevredeki parçaları zıplatır; kol bir süre yerde kalır ve vurulabilir.
- **Açık nokta:** ısınınca (her 3–4 saldırıda bir) öne eğilir, sırtından bir **diken** çıkar, ucunda **enerji çekirdeği** vardır: buhar, kızıl parlama, damlayan metal. Çekirdeğe vurmak **%50 fazla** hasar verir. İlk isabetten **5 sn** sonra, hiç vurulmazsa **10 sn** sonra geri çekilir. Zırha verilen hasar normaldir.
- **Kaynak:** verilen her %6 hasarda bir küçük düşüş (can ya da mermi, hangisi eksikse); iki düşüş arasında en az 7 sn; yerde aynı anda en çok 3.
- **Ağırlık kuralları:** yumruk hazırlığı en az 1,1 sn; darbeden sonra 0,12 sn duruş; kamera sarsıntısı uzaklıkla azalır; ses darbeden önce uğultuyla gelir.
- **Bitiş:** pistonlar patlar, gözler söner, gövde kenara yığılır ve uçuruma kayar.
- **Yapımda netleşenler (Karahan 23.12.2026):** süpürme ikiye ayrıldı: yüksek süpürme (altından kay ya da eğil) ve alçak süpürme (çift zıpla). Çift yumruk 2. fazda, göz ışını 3. fazda açılır. Can 11.000. Isınınca kenara yığılır, diken yana yatık çıkar: çekirdek arenanın hemen her yerinden vurulabilir. Çukurun doğusu gerçek bir uçurumdur, Vektor'un kasası kuzeydedir. İkinci denemede uyanışın yalnızca son 6 saniyesi oynar. Haddad yalnızca sesiyle vardır (son sözü yıkılış sahnesinde).

### 21.10 Final bossu: SERAPHIM [ZORUNLU]
- **Tasarım (kendi modelimiz):** beyaz ve altın şövalye zırhı, yüzsüz miğfer ve ışık halesi, uzun etek plakaları, **mavi enerji kanatları**, altın kabzalı ışık kılıcı. Ultrakill'deki Gabriel ile aynı tasarım dili, ama kopyası değil.
- **Tanıtım:** tahtta oturur. Oyuncu yaklaşınca kılıcını alır, kalkar, kanatlarını tüy tüy açar, göğe yükselir; yükselince salonda rüzgâr çıkar, perdeler, yapraklar ve toz savrulur.
- **Saldırılar:** kafadan **dalış** (yer işaretli), **kılıçta güç toplama** ve enerji dalgası, avuçtan art arda **küçük enerji topları**, üçlü kılıç kombosu, ışınlanıp arkadan vuruş; 2. fazda gökten kılıç yağmuru. Yerde ve havada dövüşür, havadayken de vurulabilir.

### 21.11 Bölümler [ZORUNLU]
- **Bölüm 1:** konteynerlerin arkasındaki boşluk ve düz kare zemin kalkar: liman uzar (rıhtım, vinçler, istifler, depolar, demirli gemiler, uzak şehir), zeminde ray, su birikintisi ve seviye farkı olur. Helikopter pistindeki konteyner kalkar.
- **Bölüm 2 ve 3:** boş alanlar doldurulur. Bölüm 3'te ters merdivenler düzelir, tapınak merdivenlerinin son basamağına takılınmaz, pürüzlü zeminlerin **çarpışması düzdür** (görünüş kalır).
- **Bölüm 3 bulmacası:** tek tuşluk ayna çevirme yerine **gerçek ışık yolu**: aynalar elle döndürülür, ışın canlı yansır, birden fazla göz sırayla yakılır, yanlış açı da görünür sonuç verir.
- **Kum fırtınasının bastırdığı bölümde** `Heatwave_Front` çalar.
- **Bölüm 4:** uçuşan yapraklar, kelebekler, ışık huzmeleri, bahçe esintisi; boş yerler doldurulur.
- **Bot ara sahnesi:** geminin dokuları ve deniz yeniden yapılır (dalga, köpük, yansıma, dümen suyu).
- **Bölüm 3 → 4 geçişi:** bulutların üstüne çıkış ve cennete ilk giriş epik bir ara sahnedir.

### 21.12 Arayüz ve sunum [ZORUNLU]
- Düz yazı hâlindeki bütün arayüz öğeleri ortak bir dile geçer (kesik köşeli panel, ikon, ince ışık çizgisi, giriş/çıkış hareketi).
- **HUD (Karahan, 23.12.2026 ek isteği) [ZORUNLU]:** can, zırh, mermi, Chrono/dash, nişangâh, boss barı, görev ve altyazı baştan tasarlanır; Crysis tarzı, kaskın içinde duran bir görüntü.
  - *Perspektif:* sol alt grup sola, sağ alt grup sağa doğru derinliğe eğik panellerdir (yaklaşık 20–25°); gerçek perspektif izdüşümü, düz yazı kaydırması değil. Paneller hafif bir kavis üstünde durur.
  - *Hareket:* kamera dönünce HUD yaylı bir gecikmeyle geriden gelir ve yerine oturur; zıplama/iniş, koşma, dash ve ateş geri tepmesi de iter; hasar alınca kısa titreme ve renk kayması olur. Nişangâh her zaman ekranın ortasında sabittir. "Kamera sarsıntısı" erişilebilirlik ayarı hareketi de kısar.
  - *Dil:* parçalı (segmentli) can ve zırh göstergeleri, kaybın arkada kısa süre kalan izi, büyük mermi rakamı + şarjör şeridi + silah silueti, düşük can/mermide nabız atan uyarı; hologram ışıması, ince tarama çizgisi; açılış ve silah değişiminde giriş hareketi.
  - *Ölçüt:* 1080p ve 1440p'de keskin yazı, 16:9 ve 21:9'da taşma yok, HUD maliyeti 0,5 ms altında.
- **Ganimet bildirimi:** kutu açılınca ne kazanıldığı ikon, ad ve miktarla ekranda görünür.
- **Yükleme ekranı:** bölüm görseli, bölüm adı, ipucu, gerçek ilerleme.
- **Ana menü:** Kaelen boş durmaz; arka planda sırayla acımasız infaz pozları görülür (kafa ezme, kol koparma, bıçak).
- **Açılış sesleri:** sentez yerine gerçek kayıtlardan (CC0) katmanlı tasarım: metal, yağmur, gök gürültüsü, nabız, saat.
- **Efektler:** namlu alevi, isabet, patlama, buhar ve enerji efektleri §21.0 ölçütüne çıkarılır.


---

*Doküman sonu. Sürüm 2.4 (23.12.2026: §21 oyun testi revizyonu 4 eklendi; 22.12.2026: §20 oyun testi revizyonu 3 eklendi, §19 oyun testi revizyonu 2 eklendi; 21.12.2026: §18). Bu dokümandaki değişiklikler sürüm numarası artırılarak ve değişiklik özetiyle kaydedilir.*
