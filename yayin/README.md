# Telefon Deck 3.3

[TelefonDeck.cmd indir](https://github.com/syfox35/telefon-deck/raw/refs/heads/main/yayin/TelefonDeck.cmd)

Windows'ta Python 3.10 veya üstü ve çalışan python komutu gerekir. Eski Deck'i kapat. Telefonu USB ile bağla ve TelefonDeck.cmd dosyasına çift tıkla. USB hata ayıklamayı kendi bilgisayarın için onayla. CS2 için oyunu daha sonra aç. Wi-Fi seçeneği için komut satırında TelefonDeck.cmd --wifi kullan.

Başlatıcı ilk çalışmada kendi klasörünü, Masaüstü, Belgeler, İndirilenler ve kullanıcı klasöründeki Deck dizinlerini üç seviye tarar. telefon_deck.py yanında bulduğu en yeni geçerli tus_duzeni.json dosyasını %LOCALAPPDATA%/TelefonDeck/Otomatik içine kopyalar. PATH'te veya uygulamanın kendi klasöründe ADB yoksa Google Android platform-tools paketinden ADB kurar.

## Güncellemeler

Açıkken ilk 60 saniyeden sonra her dakika main dalındaki yayin/surum.json kontrol edilir. Yayın yetkisi bu depoya yazabilen kişilerdedir. Güven modeli GitHub HTTPS ve depo erişimidir. SHA-256 paket bütünlüğünü denetler. Ayrı imza yoktur. Sürüm yükselirken Deck yeniden başlar. Başlatma başarısız olursa önceki pakete döner.

Yayıncı telefon_deck.py içindeki SURUM sayısını artırır. deck.zip kökünde yalnız telefon_deck.py, erisim.py ve arayuz.py bulunur. surum.json içindeki version ve sha256 alanlarını yeni paketle aynı commit içinde günceller. Başlatıcının kendisi ayrı dağıtılır. Telefon_Deck.zip ve telefon.deck eski 3.2 kurulumuna aittir.
