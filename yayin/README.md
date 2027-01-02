# Telefon Deck 4.4.38

[Windows ZIP indir](https://github.com/syfox35/telefon-deck/raw/refs/heads/main/yayin/telefon-deck-windows.zip)

Windows ve Python 3.10+ gerekir. Eski Deck'i kapat. ZIP dosyasına sağ tıklayıp **Tümünü Ayıkla** seç. Çıkan klasörde **telefon-deck.cmd** dosyasına çift tıkla. Uygulama dosyaları yanındaki uygulama klasöründedir. USB hata ayıklamayı kendi bilgisayarın için onayla. CS2 için oyunu daha sonra aç. Wi-Fi için telefon-deck.cmd --wifi kullan.

Başlatıcı ilk çalışmada kendi klasörünü, Masaüstü, Belgeler, İndirilenler ve kullanıcı klasöründeki Deck dizinlerini üç seviye tarar. telefon_deck.py yanında bulduğu en yeni geçerli tus_duzeni.json dosyasını %LOCALAPPDATA%/TelefonDeck/Otomatik içine kopyalar. PATH'te veya uygulamanın kendi klasöründe ADB yoksa Google Android platform-tools paketinden ADB kurar.

## Güncellemeler

Açıkken ilk 60 saniyeden sonra her dakika main dalındaki yayin/surum.json kontrol edilir. Yayın yetkisi bu depoya yazabilen kişilerdedir. Güven modeli GitHub HTTPS ve depo erişimidir. SHA-256 paket bütünlüğünü denetler. Ayrı imza yoktur. Sürüm yükselirken Deck yeniden başlar. Başlatma başarısız olursa önceki pakete döner.

Yayıncı telefon_deck.py içindeki SURUM sayısını artırır. deck.zip kökünde yalnız telefon_deck.py, erisim.py ve arayuz.py bulunur. surum.json içindeki version ve sha256 alanlarını yeni paketle aynı commit içinde günceller. Başlatıcının kendisi ayrı dağıtılır.

## Brave sekmesini taşı

Brave’de brave://extensions adresini açıp geliştirici modunu etkinleştir. Windows paketindeki brave-kur.cmd dosyasına çift tıkla. Açılan pencerede seçili BraveSekme klasörünü uzantılar sayfasına sürükle. Bu klasör bilgisayarına özel bağlantı bilgisi içerir, paylaşma.

Aynı profilde iki ayrı monitörde normal Brave penceresi aç. İstediğin sekmeyi öne getir ve telefonun ana ekranında üst çubuktaki Sekme taşı tuşuna dokun. Diğer monitörde tek bir açık hedef pencere olmalı. Diğer ekrana tuşu tüm pencereyi taşır.

## Sayfalar

Deck ana ekrandır. Sağa kaydırarak Performans, sola kaydırarak Müzik sayfasını aç. Üstteki üç simgeyle doğrudan sayfa seçebilirsin. Performans grafikleri sayfanın açık kaldığı son 60 saniyeyi gösterir. Veri bulunmayan aralıklarda çizgi kesilir. Ses, sarma, düzenleme, galeri ve maç kontrolleri kaydırmadan bağımsızdır.

## Ses mikseri

Üst çubuktaki sürgü simgesi veya CS2 panelindeki Mikser düğmesi ses kanallarını açar. Discord, Brave ve Spotify sabittir. Oyunlar ve diğer uygulamalar Windows ses oturumu oluşturduklarında listelenir. Aynı uygulamanın farklı çıkışlardaki oturumları tek sürgüyle değişir. Brave sekmeleri ve tarayıcıdaki medya Brave kanalını paylaşır.

## Logolar ve sözler

Mikserde uygulama simgesine dokunarak o uygulamayı sustur veya sesini geri aç. Simgeler Windows'tan alınır. Simge bulunamazsa uygulamanın ilk harfi görünür.

Müzik sayfasında Söz düğmesiyle LRC dosyası seçebilir veya düz metin yapıştırıp kaydedebilirsin. Sözler telefondaki tarayıcıda parça ve sanatçı adına göre saklanır. Zaman etiketli satırlar parça ilerledikçe değişir. Düz metni parmağınla kaydırabilirsin. Artı düğmesi kayıtlı sözleri değiştirir.

USB bağlantısında otomatik dokunma kısıtlıysa telefonun kilidini açıp ekrandaki tam ekran düğmesine dokun. Güncelleme denetimi açılıştan 60 saniye sonra başlar.

4.2.2 ile uygulama paketi başlatıcıyı da içerir. Deck açıkken güncelleme alınır. Yazılabilir uygulama klasöründe baslat.py doğrulama sonrası otomatik değiştirilir ve önceki dosya baslat.py.bak olarak saklanır. Yeni başlatıcı bir sonraki açılışta devreye girer. Aynı telefon-deck.cmd dosyasını kullanabilirsin.

4.2.5 ile Libre Hardware Monitor kendi Windows başlangıç ayarını kullanır. Deck Libre’yi başlatmaz ve dosya konumunu kaydetmez. Sensör verilerini önce 8085 portundan, ardından gerekirse Windows WMI üzerinden okur. Libre daha sonra açılırsa Deck verileri otomatik algılar. Performans ekranında sürüm ve bağlantı durumu görünür.


4.2.6 ile ana ekranda uygulama logoları korunur ve büyütülür. Sekme taşı düğmesi sağ panelde ortalanır. Tuş ışıkları, sıcaklık göstergeleri ve kapak renklerine uyum sağlayan medya paneli yenilendi.

4.2.7 ile ses ve medya panelinin yüklenmesi düzeltildi. USB ile otomatik açılış yalnızca Fully Kiosk Browser kullanır. Fully yanıt vermezse başka tarayıcı açılmaz.

4.2.9 ile mikrofon göstergesi Discord masaüstü uygulamasının Sustur düğmesini Windows erişilebilirlik arayüzünden okur. Yeşil, Discord’da susturmanın kapalı olduğunu, kırmızı ise açık olduğunu gösterir. Düğme okunamazsa simge gri olur. Gösterge fiziksel mikrofon anahtarını veya Windows mikrofon ayarını izlemez. Ek kurulum gerekmez. Kısayol aynı kalır.

4.2.10 sürümünde Discord küçültüldüğünde veya tepsiye gizlendiğinde ≈ işareti tahmini durumu gösterir. Deck, Scroll Lock basışlarını ve kendi mikrofon düğmesini son bilinen değere uygular. Scroll Lock ve Ctrl + Shift + F9 Discord’da susturma kısayolu olarak ayarlanmış olmalıdır. Tuş geçmişi kaydedilmez. Discord penceresi açıldığında gösterge yeniden eşitlenir. Başlangıçta okunan son değer eski olabilir. Gri soru işareti durumun bilinmediğini belirtir.

## Otomatik profiller

4.3.0 ile ön plandaki uygulamanın dosya adı eşleştiğinde yalnızca sol üst tuşlar değişir. Sağdaki medya ve ölçümler, alt eylemler ve CS2 maç ekranı korunur. CS2, Spotify ve Brave profilleri hazır gelir.

Telefonda ⇄ Profiller veya etkin profil adına dokun. Yeni ile ad ver, öndeki uygulamayı seç veya .exe adını yaz. Uygulamayı boş bırakmak yalnızca elle seçilen bir profil oluşturur. Listeden 1–10 tuş ekle, oklarla sırala ve Kaydet. Profil adına dokunarak düzenle. Sabitle otomatik geçişi durdurur. Otomatik ile geri dön. Masaüstü mevcut tuş düzenini sabitler. Brave komutları yalnızca Brave öndeyken çalışır.

Profiller bilgisayardaki Otomatik klasöründe profiller.json dosyasında saklanır. Eşleşen istemcilere ön pencerenin uygulama adı iletilir. Pencere başlığı ve dosya yolu profiller için gönderilmez.

4.3.1 ile profil tuşlarına renkli vektör simgeleri eklendi. Oynat ve duraklat simgesi etkin medya durumunu izler.

4.3.2 ile Performans ekranında işlemci, ekran kartı, bellek ve anakart modelleri gösterilir. Küçük disk kartlarında doluluk, sıcaklık, okuma ve yazma hızları bulunur. Disk kartına dokunarak kapasite ve boş alanı, bellek kartına dokunarak modül kodlarını görebilirsin. Hızlar ve sıcaklıklar Libre web sunucusundan gelir. Windows kapasite bilgileri beş dakikada bir yenilenir.

4.3.3 ile performans kartlarının başlıkları model adlarını gösterir. Ekran kartı grafiği ve değerleri kırmızı renktedir. Aynı bellek modülleri adetleriyle birlikte gösterilir.

4.3.4 ile bellek kartında modül sayısı, kapasite ve Windows’un bildirdiği yapılandırılmış hız gösterilir. Model kodları için karta dokun.

4.3.5 ile ses mikserine renkli sürgüler ve her uygulama için ayrı bir sessize alma düğmesi eklendi. Varsayılan Spotify profilinde oynatma kontrolleri üstte, Sözler ve Ses mikseri altta yer alır. Özel tuş dizilimleri korunur.

4.3.6 ile ana ekran, performans, mikser ve müzik sayfaları farklı renkler kullanır. Spotify masaüstünde bir şarkı çalarken müzik ekranında ve varsayılan Spotify profilinde Beğen ve Karıştır düğmeleri bulunur. Beğen düğmesi yalnızca eşleşen parçayı Beğenilen Şarkılar’a ekler. Oynatıcıya erişilemiyorsa Spotify penceresini açıp yeniden dene.

4.3.7 ile Windows medya küçük resimleri YouTube’da geniş biçimde gösterilir. Oynatıcı Spotify’da yeşil, YouTube’da kırmızıdır. Spotify’da Beğenildi düğmesine tekrar dokunarak eşleşen parçayı Beğenilen Şarkılar listesinden kaldırabilirsin. Spotify masaüstü uygulamasındaki menü kısa süreliğine açılabilir.

4.3.8 ile albüm kapaklarında yüksek çözünürlük tercih edilir. YouTube için Deck, çalan başlıkla eşleşen tek tarayıcı penceresinin adres çubuğundan video kimliğini alıp i.ytimg.com üzerinden daha büyük bir kapak arar. Bulamazsa Windows kapağı korunur.

4.3.9 Spotify beğeni durumunu belirsiz olduğunda Beğenilen Şarkılar kutusundan kontrol eder. Bu sırada Spotify liste menüsü kısa süre görünebilir. Okuma sırasında gelen dokunuş bir kez işlenir. Parça değişirse bekleyen dokunuş iptal edilir.

4.3.10 Spotify masaüstünde yalnızca ExpandCollapse destekleyen beğeni düğmelerini de çalıştırır.

4.3.11 Beğeni düğmesi görünürken Spotify durumu yaklaşık üç saniyede bir okunur. Düğme değişince veya Spotify liste menüsü kapandığında Beğenilen Şarkılar seçimi yeniden doğrulanır. Kontrol sırasında menü kısa süre görünebilir.

4.3.12 Otomatik Spotify kontrolleri yalnızca okur. Menü açılmaz. Durum bilinmiyorsa Beğeni yazılır.

4.3.13 Spotify kesin beğeni bilgisi sunmadığında listeye ekli parçalar yeşil kalple Beğenildi gösterilir. Bu gösterim başka listelerdeki parçaları da kapsayabilir.

4.3.14 Spotify ekranında albüm kapağı büyütüldü, oynatma kontrolleri ve beğeni düğmesi yenilendi.

4.3.15 Yatay Spotify ekranına plak grafiği, dalga biçimli ilerleme çubuğu ve büyük oynatma düğmesi eklendi.

4.3.16 Spotify yatay ekranında düz süre çubuğu ve müzik çalarken dönen plak kullanılır.

4.3.17 Yatay Spotify ekranında albüm kapağı plak çapının yüzde 75’ini kaplar ve plakla birlikte döner.

4.3.18 Yatay YouTube ekranında geniş video kapağı, kanal adı, düz kırmızı süre çubuğu ve yeni oynatma tuşları kullanılır.

4.3.19 Eski telefonlar için gizli grafik çizimleri ve yinelenen medya güncellemeleri azaltıldı. Kapak arka planları renk örnekleriyle oluşturuluyor.

4.3.20 Sekme düzenleri hazır tutulur. Geçiş animasyonu kaldırıldı, gölge filtreleri ve gereksiz çizimler azaltıldı.

4.3.21 Ses mikserinde uygulama adından sağa kaydırarak Müzik, sola kaydırarak Performans ekranına geçebilirsiniz. Ses çubukları yalnızca sesi ayarlar.

4.3.22 Performans ekranından sağa kaydırarak Ses Mikseri’ne geçebilirsiniz.

4.3.23 Performans kartlarında CPU ve GPU frekansı, VRAM, boş RAM, son 60 saniyenin grafikleri ve zirve değerleri gösterilir. Ağ kartı en yoğun bağdaştırıcının trafiğini gösterir. Ayrıntılar için kartlara dokunun.

4.3.24 Ses mikserine renkli ve çentikli sürgüler, belirgin sessiz düğmeleri ve kanal sayacı eklendi.

4.3.25 Yatay ana ekranda uygulama tuşları, medya, ses ve sıcaklık göstergeleri yenilendi. Ses mikserinde Steam adı düzeltildi.

4.4.0 Performans → Oyun ile RTSS ölçümleri, yerel ağ geçidi gecikmesi, son oturum raporu ve sıcaklık uyarıları açılır. RTSS otomatik başlatma bilgisayar başına isteğe bağlıdır. Deck bağlantı kesildiğinde karartılır. Ses mikseri → Discord ile mikrofon, sağırlaştırma ve ses kanalından ayrılma kontrollerine erişilir.

4.4.1 Discord, oyun, rapor ve ayarlar panelleri yenilendi. Tanınan oyun öne geldiğinde oyun paneli oturum başına bir kez açılır. Ayarlar üzerinden kapatılabilir.

4.4.2 Son raporda FPS düşüşü ayrıntıları, Performans ekranında kablosuz cihaz bilgileri eklendi.

4.4.3 Yatay Performans ekranında işlemci fanı ve çift fanlı ekran kartı Libre devir verilerine göre hareket eder.

4.4.4 Fan çizimleri büyütüldü, GPU gövdesi ve CPU soğutucusu yenilendi.

4.4.5 Performans ekranına takılı bellek sayısına göre dört adede kadar RAM çizimi eklendi.

4.4.6 RAM kartı çelik mavisine döndü. Bellek çizimi doğrudan kart içinde gösteriliyor.

4.4.7 RAM çizimi yerine kapasite çubuğu eklendi. Performans kartları sadeleştirildi.

4.4.8 USB bağlantısı kurulunca önceden yüklenmiş Deck Yardımcısı varsa ekranı uyandırmak için çağrılır. Android yardımcısı pakete dahil değildir.

4.4.9 Saate göre Deck karartması ve ön plandaki uygulamaya göre tema renkleri eklendi. Ayarlar üzerinden ayrı ayrı kapatılabilir.

4.4.10 Görünmez yön işaretleri içeren YouTube başlıklarında medya kaynağı ve kapak eşleştirmesi düzeltildi.

4.4.11 Yatay ana ekran, medya, performans, ses mikseri, oyun, rapor, Discord, ayarlar ve yardımcı panellerin görünümü yenilendi. Disk göstergeleri %75 ve %90 dolulukta renk değiştirir.

4.4.12 Yatay ana ekranda sabit araç sütunu, mikserde dikey sürgüler, performansta geniş grafikler ve disk sütunu, medyada alt kontrol çubuğu, oyun ve Discord panellerinde yan menü eklendi.

4.4.13 Ana ekranda 0–100 °C sıcaklık halkaları ve iki puanlık ince ayar tuşlarıyla ses sürgüsü yenilendi.

4.4.14 CS2 maç ekranı ve performans verileri birleştirildi. CS2 ölçümü için AMD CNext ile kurulu PresentMon kullanılır. Diğer oyunlarda RTSS otomatik başlatma açıksa Windows yönetici onayı isteyebilir.

4.4.15 CS2 maç ekranında takım renkleri, skor rakamları, tur akışı, performans göstergeleri ve menü tuşları yenilendi.

4.4.16 CS2 ekranında takım renkleri güçlendirildi. Tur geçmişi, maç istatistikleri ve kısayollarda mavi ve turuncu vurgular kullanıldı.

4.4.17 CS2 orta şeridi tur aşamasına göre değişir. Bomba sayacı kurulma anı algılandığında 40 saniye üzerinden tahmin edilir. Hasar yalnızca oyun bildirdiğinde gösterilir.

4.4.18 CS2 maç paneli sadeleştirildi. Aktif silah çizimleri ve küçük CPU/GPU göstergeleri eklendi.

4.4.19 CS2 satın alma şeridi kaldırıldı. CPU ve GPU göstergeleri küçültüldü. CS2 kapak resmi ve AK-47 simgesi yerel Steam kurulumundan okunur.

4.4.20 CS2 maç sonu özeti eklendi. Son tamamlanan maçın skoru ve kişisel istatistikleri Son Rapor üzerinden yeniden açılabilir.

4.4.21 Profil düzenleri ve performans grafikleri yenilendi.

4.4.22 Ana ekranda iki geniş kısayol, 30 saniyelik yük grafikleri ve kapağa uyumlu medya kartı.

4.4.23 Ana ekranda eşit boyutlu 5 × 2 tuş düzeni ve hizalı uygulama simgeleri.

4.4.24 Yatay ana ekranda medya kartı, ses kontrolü ve CPU/GPU göstergeleri yenilendi.

4.4.25 CS2 maç özeti yenilendi. Tur dağılımı, K/D ve MVP kartları eklendi.

4.4.26 CS2 oyun içi skor, tur farkı, istatistikler ve performans paneli yenilendi.

4.4.27 CS2 silah ve ekipman simgeleri yerel oyun arşivinden okunur. Görseller pakete dahil değildir.

4.4.28 CS2 kaplama kodu mevcut olduğunda yerel arşivden renkli silah önizlemesi gösterilir. Görseller dağıtıma dahil değildir.

4.4.29 Discord, ayarlar, oyun modu ve son rapor ekranları yenilendi. Son 60 saniyenin FPS grafiği eklendi.

4.4.30 Modem ping ölçümü ve kare süresi göstergesi kaldırıldı. Oyun modu ve son rapordaki FPS grafiği ve sıcaklık kartları büyütüldü.

4.4.31 Yatay performans ekranında CPU ve GPU grafikleri yan yana, RAM ve disk bilgileri ayrı alanlarda gösterilir.

4.4.32 Yatay ses mikserinde geniş sürgüler, seviye ölçekleri ve ayrı sessiz ve kapalı kanal görünümleri eklendi.

4.4.33 Spotify ve YouTube yatay ekranları yeniden düzenlendi. YouTube için 10 saniye geri ve ileri düğmeleri eklendi.

4.4.34 Yatay masaüstünde 15 eşit tuş, tek satırlı üst menü ve genişletilmiş medya kontrolleri.

4.4.35 Brave, Spotify ve CS2 profillerine 5 × 3 eşit tuş düzeni ve sabit alt sıra eklendi.

4.4.36 Profil oluşturma ve düzenleme ekranı yenilendi. İki tuşa dokunarak yer değiştirme ve kategorilere ayrılmış tuş seçici eklendi.

4.4.37 Performans ekranındaki RAM çubuğu ve grafik noktalarının diğer sekmelerde görünmesi düzeltildi.

4.4.38 Yeni yayın komutuyla ilk dağıtım
