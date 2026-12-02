# ⚡ Beslenme Takip

PyQt5 ile yazılmış bir beslenme ve kalori takip uygulaması.

### 👉 [**İndirme sayfası: kahraman-efe.github.io/pythonprojesunum**](https://kahraman-efe.github.io/pythonprojesunum/)

[![Windows için indir](https://img.shields.io/badge/Windows%20için-İndir-00e5c4?style=for-the-badge&logo=windows&logoColor=white)](https://github.com/kahraman-efe/pythonprojesunum/releases/latest/download/BeslenmeTakip.exe)
[![Test ve Sürüm](https://github.com/kahraman-efe/pythonprojesunum/actions/workflows/release.yml/badge.svg)](https://github.com/kahraman-efe/pythonprojesunum/actions/workflows/release.yml)

![Ana ekran](docs/img/home.webp)

## Özellikler

- Boy, kilo, yaş ve aktivite seviyesine göre kalori, protein ve su hedefi hesaplama (Harris-Benedict)
- Hazır besin listesinden öğün ekleme; kendi tariflerini ekleyebilme
- Atılan adıma göre yakılan kaloriyi ve alınması gereken kaloriyi hesaplama
- Gün içinde örneğin yeterli karbonhidrat alıp yeterli protein alamadıysan uyarı
- Hedefini üst üste tutturdukça büyüyen seri (streak) sistemi
- matplotlib ile 7 günlük kalori, adım, makro, su ve uyku grafikleri
- Beden ölçüsü ve kilo geçmişi takibi
- Günlük raporu PDF olarak kaydetme (pandas, tabulate)

## Teknik detaylar

- **Arayüz:** PyQt5
- **Veritabanı:** SQLite3. Besin verileri harici bir API yerine yerel olarak önceden yüklenir.
- **Güvenlik:** Şifreler PBKDF2-SHA256 ile tuzlanarak hash'lenir, düz metin saklanmaz.
- **Veri konumu:** Windows'ta `%APPDATA%\BeslenmeTakip`, diğer sistemlerde `~/.local/share/BeslenmeTakip`.
  Veriler sadece kendi bilgisayarında kalır.

## Kaynaktan çalıştırma

```bash
git clone https://github.com/kahraman-efe/pythonprojesunum
cd pythonprojesunum
pip install -r requirements.txt
python main.py
```

Testler:

```bash
pip install -r requirements-dev.txt
pytest
```

## Yeni sürüm yayınlama

`v` ile başlayan bir etiket gönderildiğinde GitHub Actions Windows `.exe` dosyasını üretip
[Releases](https://github.com/kahraman-efe/pythonprojesunum/releases) sayfasına yükler.
İndirme sayfasındaki buton her zaman en son sürümü indirir.

```bash
git tag v2.1.0
git push origin v2.1.0
```

## Lisans

[MIT](LICENSE)
