# Sdílení PC <=> Mobil

Jednoduchý a moderní lokální webový server v Pythonu (Flask) pro rychlé obousměrné sdílení textu (schránky) a souborů mezi počítačem a mobilním telefonem na stejné Wi-Fi síti. Původně vytvořeno pro snadný přenos dat na OS Ubuntu bez nutnosti použít cloud nebo kabely.

## ✨ Funkce
- **Obousměrné sdílení textu:** Vlož text na PC a zkopíruj ho na mobilu (nebo naopak).
- **Sdílení souborů a fotek:** Nahraj obrázek či vícero dokumentů najednou a rovnou si je stáhni na druhém zařízení.
- **Nahrávání i stahování složek:** Plná podpora přenosu celých složek (z počítače) se zachováním jejich struktury. Veškerý nahraný obsah si navyše můžeš stáhnout jediným kliknutím jako automaticky vytvořený `.zip` archiv.
- **Automatický QR kód:** Po spuštění se na PC automaticky otevře webový prohlížeč s velkým QR kódem pro snadné připojení mobilu.
- **Detekce portů:** Pokud běží víc instancí nebo je port obsazený, aplikace si automaticky najde jiný volný port a nikdy nespadne.
- **Samočištění:** Aplikace se chová slušně k tvému disku. Všechny dočasně nahrané soubory a složky se automaticky smažou při vypnutí serveru.

---

## 🚀 Jak aplikaci rozchodit (Návod pro Ubuntu)

### 1. Stažení projektu
Nejprve si projekt naklonuj z GitHubu nebo si stáhni zdrojové soubory:
```bash
git clone <URL_TVÉHO_REPOSITÁŘE>
cd <NÁZEV_SLOŽKY_PROJEKTU>
```

### 2. Instalace závislostí
Projekt potřebuje ke svému běhu Python 3, `flask` a generátor QR kódů `qrcode`. Závislosti nainstaluješ pomocí pipu:
```bash
pip3 install flask qrcode
```

*(Tip: Pokud ti Ubuntu nahlásí `externally-managed-environment`, můžeš použít virtuální prostředí nebo přidat k instalaci vlajku `--break-system-packages`.)*

### 3. Spuštění serveru
Jakmile jsi ve složce s projektem, zapni server přímo přes Python:
```bash
python3 app.py
```

Ihned poté:
1. Skript detekuje tvou lokální IP adresu.
2. V prohlížeči na počítači se ti sama otevře úvodní stránka s webovým UI.
3. Na obrazovce se objeví vygenerovaný QR kód. Namiř na něj foťák svého mobilu (musíš být připojený na stejnou domácí Wi-Fi) a klikni na odkaz.

### 4. Vypnutí
Pro vypnutí sdílení a uvolnění portu stačí na stránce (na PC) kliknout na tlačítko **🛑 Vypnout server**, nebo v terminálu stisknout známou kombinaci `Ctrl+C`. Při vypnutí se navíc sama promaže složka `/uploads`, takže nezbude žádný nepořádek.

---

### (Volitelné) Tvorba zástupce na Plochu
Pokud tě nebaví zapínat aplikaci přes terminál, můžeš si vytvořit `.desktop` soubor pro rychlé spuštění.
Vytvoř na ploše soubor pojmenovaný např. `Sdílení.desktop` a vlož do něj toto:

```ini
[Desktop Entry]
Version=1.0
Name=Sdílení s mobilem
Comment=Zapne lokální server pro sdílení dat do/z mobilu přes Wi-Fi
Exec=/usr/bin/python3 /absolutní/cesta/k/tomuto/projektu/app.py
Icon=network-transmit-receive
Terminal=false
Type=Application
Categories=Utility;Network;
```
Nezapomeň upravit sekci `Exec` na **svou reálnou cestu** k souboru `app.py`. Pak už jen na zástupce na ploše klikni pravým tlačítkem a zvol "Povolit spouštění". Kdykoliv pak budeš potřebovat něco přenést, stačí na zástupce poklepat jako na normální aplikaci.
