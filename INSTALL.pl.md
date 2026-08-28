<img src="assets/logo_dbg.png" alt="DBG" width="90" align="right">

# Instrukcja — pobieranie danych ze Sprintera

Dla osoby, która chce po prostu zgrać pomiar i nie musi wiedzieć, jak to działa.
Za pierwszym razem zajmuje **kilka minut**, potem około minuty.

**🇬🇧 English version: [INSTALL.md](INSTALL.md)**

---

## Co będzie potrzebne

* Sprinter 150M albo 250M
* kabel USB do Sprintera (ten, który wchodzi w gniazdo w komorze baterii)
* komputer z Windows 10 lub 11
* uprawnienia administratora — tylko raz, na jeden krok, który zrobi się sam

---

## Krok 1. Pobierz paczkę

Wejdź na stronę **Releases** repozytorium i pobierz **`SprinterDownload-win64.zip`**.
Rozpakuj gdziekolwiek — pulpit jest dobry.

W środku znajdziesz:

```
SprinterDownload.exe    właściwy program
SETUP.bat               to uruchamiasz
driver\                 sterownik WinUSB
INSTALL.pl.md           ta instrukcja
```

> **Windows może ostrzec, że plik pochodzi od nieznanego wydawcy.** To normalne:
> program nie jest podpisany certyfikatem, bo jesteśmy biurem geodezyjnym, a nie
> firmą software'ową. Kliknij **Więcej informacji → Uruchom mimo to**.
>
> Jeśli wolisz sprawdzić plik przed uruchomieniem, otwórz PowerShell w folderze
> z paczką i wpisz `Get-FileHash .\SprinterDownload.exe -Algorithm SHA256`.
> Wynik musi zgadzać się z sumą kontrolną podaną przy wydaniu.

---

## Krok 2. Podłącz i włącz przyrząd

1. **Wyjmij pojemnik z bateriami.** Gniazdo kabla jest pod nim, w komorze baterii.
   Przy podłączonym kablu Sprinter jest zasilany z komputera i z baterii i tak
   nie da się go zasilić.
2. Wepnij kabel w Sprinter i w komputer.
3. **Włącz Sprinter.**
4. Sprawdź ekran: ma pojawić się **ikona USB**, a przyrząd ma **piknąć dwa razy**.

> Nie ma ikony? Wyłącz i włącz Sprinter jeszcze raz, przy podłączonym kablu.
> Czasem trzeba powtórzyć — sama Leica o tym pisze w swojej instrukcji.

---

## Krok 3. Uruchom `SETUP.bat`

I to wszystko. Ten jeden plik:

1. sprawdza, czy program widzi przyrząd,
2. jeśli brakuje sterownika — **instaluje go sam**; wtedy raz zapyta o zgodę
   administratora, kliknij **Tak**,
3. uruchamia program.

Gdy pojawi się menu, wpisz **`1`** i naciśnij Enter. Pozycja **1** to
*Download measurement data* — właśnie o nią chodzi.

**Nie odłączaj kabla i nie wyłączaj przyrządu w trakcie pobierania.**
Całodzienny pomiar schodzi kilkanaście sekund.

> Program mówi po angielsku, bo repozytorium jest międzynarodowe. Wolisz polski?
> Uruchom `SprinterDownload.exe --lang pl`.

---

## Gdzie są dane

W folderze **`Dokumenty\Sprinter`**. Powstają trzy pliki:

| Plik | Do czego |
|---|---|
| `E_RECORD_<data>.csv` | **ten otwierasz w Excelu** |
| `E_RECORD_<data>.txt` | ten sam pomiar jako zwykły tekst |
| `E_RECORD_<data>.raw.txt` | dokładna kopia z przyrządu, nietknięta — na wszelki wypadek |

### Ważne przy czytaniu wyników

Wartości liniowe są w **milimetrach**. Zapis `175513.000` oznacza **175,513 m**.

### Zanim wyczyścisz pamięć Sprintera

1. Otwórz plik `.csv` i porównaj z dziennikiem polowym — liczbę punktów
   i kilka wysokości.
2. **Skopiuj folder w drugie miejsce** — chmura, dysk sieciowy, pendrive.

Dopiero potem kasuj pamięć przyrządu. Program niczego w Sprinterze nie zmienia,
więc dane zostają tam do momentu, aż sam je usuniesz.

---

## Gdy coś nie działa

`SETUP.bat` sam rozpozna sytuację i wypisze, co zrobić. Poniżej to samo w tabelce.

| Co widzisz | Co zrobić |
|---|---|
| `No Sprinter found on USB` | Kabel wpięty, przyrząd **włączony**, ikona USB na ekranie. Najczęstsza przyczyna to wyłączony przyrząd — Sprinter sam gaśnie po 15 minutach bezczynności. |
| `The instrument is connected but uses the wrong driver` | Zgódź się na pytanie o uprawnienia administratora. Instalacja sterownika potrwa chwilę. |
| `The instrument did not answer` | Zamknij Sprinter Data Loader, jeśli jest otwarty. Odłącz kabel, odczekaj pięć sekund, podłącz ponownie. |
| `The automatic driver installation did not take` | Patrz sekcja niżej — trzeba raz użyć Zadiga. |

### Awaryjnie: sterownik ręcznie przez Zadiga

Jeśli automat nie dał rady, zrób to raz sam — cztery kliknięcia:

1. Pobierz i uruchom **https://zadig.akeo.ie/** (zgódź się na uprawnienia).
2. Menu **Options → List All Devices**.
3. Z listy u góry wybierz **Sprinter**, a w polu po prawej ustaw **WinUSB**.
4. Kliknij **Install Driver**, zamknij Zadiga i uruchom `SETUP.bat` jeszcze raz.

Nadal nie działa? Załóż zgłoszenie (*issue*) w repozytorium i napisz: model
przyrządu, wersję Windows i **dokładną treść komunikatu**.

---

## Powrót do programu Leiki

Podpięcie WinUSB sprawia, że oryginalny *Sprinter Data Loader* przestaje widzieć
przyrząd na tym komputerze. Jeśli u Ciebie działał i chcesz go odzyskać:

```
Sprinter_DataLoader\Drivers\amd64\dpinst.exe      (uruchom jako administrator)
```

Zadziała to tylko tam, gdzie sterownik Leiki w ogóle się ładuje — czyli na
starszych systemach albo przy wyłączonym Secure Boot. Na świeżo zainstalowanym
Windows 11 z Secure Boot skończy się **Kodem 39** w Menedżerze urządzeń
i właśnie dlatego to narzędzie powstało.

---

<sub>Dolnośląskie Biuro Geodezyjne · licencja MIT · program działa wyłącznie
lokalnie, nie łączy się z siecią i niczego nie wysyła.</sub>
