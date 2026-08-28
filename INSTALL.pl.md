<img src="assets/logo_dbg.png" alt="DBG" width="90" align="right">

# Instrukcja — pobieranie danych ze Sprintera

Dla osoby, która chce po prostu zgrać pomiar i nie musi wiedzieć, jak to działa.
Całość zajmuje **kilkanaście minut za pierwszym razem**, a potem około minuty.

**🇬🇧 English version: [INSTALL.md](INSTALL.md)**

Kroki 1 i 2 robisz **raz na danym komputerze**. Później zaczynasz od kroku 3.

---

## Co będzie potrzebne

* Sprinter 150M albo 250M
* kabel USB do Sprintera (ten, który wchodzi w gniazdo w komorze baterii)
* komputer z Windows 10 lub 11
* uprawnienia administratora — tylko do kroku 2

---

## Krok 1. Podłącz i włącz przyrząd

1. **Wyjmij pojemnik z bateriami.** Gniazdo kabla jest pod nim, w komorze baterii.
   Przy podłączonym kablu Sprinter jest zasilany z komputera i z baterii i tak
   nie da się go zasilić.
2. Wepnij kabel w Sprinter i w komputer.
3. **Włącz Sprinter.**
4. Sprawdź ekran: ma pojawić się **ikona USB**, a przyrząd ma **piknąć dwa razy**.

> Nie ma ikony? Wyłącz i włącz Sprinter jeszcze raz, przy podłączonym kablu.
> Czasem trzeba powtórzyć. To normalne, sama Leica o tym pisze w swojej instrukcji.

---

## Krok 2. Sterownik WinUSB — raz na komputer

Windows musi przypisać Sprinterowi sterownik **WinUSB**. Służy do tego darmowy
program **Zadig** — jeden plik, nie instaluje się, po prostu się go uruchamia.

1. Pobierz Zadiga ze strony **https://zadig.akeo.ie/** i uruchom.
   Zgódź się na pytanie o uprawnienia administratora.
2. W menu **Options** zaznacz **List All Devices**.
3. Z listy rozwijanej u góry wybierz pozycję **Sprinter**.
4. W polu po prawej (to ze strzałkami ▲▼) ustaw **WinUSB**.
5. Kliknij **Install Driver** albo **Replace Driver**.
6. Poczekaj. Po chwili pojawi się potwierdzenie — zamknij Zadiga.

To wszystko. Ten krok zmienia sterownik tylko dla Sprintera i niczego innego
w komputerze nie rusza.

> **Uwaga:** po tej zmianie oryginalny *Sprinter Data Loader* Leiki przestanie
> widzieć przyrząd na tym komputerze. Jeśli u Ciebie działał i chcesz go
> odzyskać, patrz sekcja *Powrót do programu Leiki* na końcu.

---

## Krok 3. Pobierz program

Wejdź na stronę **Releases** repozytorium i pobierz plik
**`SprinterDownload.exe`**. Zapisz go gdziekolwiek — na pulpicie jest dobrze.

**Windows może ostrzec, że plik pochodzi od nieznanego wydawcy.** To normalne:
program nie jest podpisany certyfikatem, bo jesteśmy biurem geodezyjnym, a nie
firmą software'ową. Kliknij **Więcej informacji → Uruchom mimo to**.

Jeśli wolisz sprawdzić plik przed uruchomieniem — otwórz PowerShell w folderze
z pobranym plikiem i wpisz:

```powershell
Get-FileHash .\SprinterDownload.exe -Algorithm SHA256
```

Wynik musi zgadzać się z sumą kontrolną podaną przy wydaniu na GitHubie.
Możesz też zbudować program samodzielnie ze źródła — patrz `build_exe.bat`.

---

## Krok 4. Pobierz dane

1. Upewnij się, że Sprinter jest **podłączony i włączony**, z ikoną USB na ekranie.
2. Uruchom **`SprinterDownload.exe`**.
3. Powinieneś zobaczyć u góry nazwę przyrządu i jego numer, na przykład:

   ```
   Instrument: Sprinter250  s/n 2xxxxxx  firmware P08.07.05
   ```

4. Wpisz **`1`** i naciśnij Enter. Pozycja **1** to *Download measurement data* —
   właśnie o nią chodzi.

> Program mówi po angielsku, bo jest udostępniony międzynarodowo. Jeśli wolisz
> polski, uruchom go z wiersza poleceń: `SprinterDownload.exe --lang pl`.
5. Poczekaj. Pobieranie całodziennego pomiaru trwa kilkanaście sekund.

**Nie odłączaj kabla i nie wyłączaj przyrządu w trakcie pobierania.**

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

| Co widzisz | Co zrobić |
|---|---|
| `No Sprinter found on USB` | Sprawdź po kolei: kabel wpięty, przyrząd **włączony**, ikona USB na ekranie. Najczęstsza przyczyna to wyłączony przyrząd — Sprinter sam gaśnie po 15 minutach bezczynności. |
| `Windows has bound it to the '...' driver` | Krok 2 nie został wykonany albo się nie powiódł. Powtórz go Zadigiem. |
| `The instrument did not answer` | Zamknij Sprinter Data Loader, jeśli jest otwarty. Odłącz kabel, odczekaj pięć sekund, podłącz ponownie. |
| Program zamyka się od razu | Uruchom go z wiersza poleceń (`cmd`), żeby zobaczyć komunikat, i wyślij go nam w zgłoszeniu. |
| Ostrzeżenie SmartScreen | „Więcej informacji" → „Uruchom mimo to". Plik nie jest podpisany — patrz krok 3. |

Nadal nie działa? Załóż zgłoszenie (*issue*) w repozytorium i napisz: model
przyrządu, wersję Windows i **dokładną treść komunikatu**.

---

## Powrót do programu Leiki

Jeśli na tym komputerze oryginalny *Sprinter Data Loader* działał i chcesz go
odzyskać, zainstaluj z powrotem sterownik Leiki:

```
Sprinter_DataLoader\Drivers\amd64\dpinst.exe      (uruchom jako administrator)
```

Zadziała to tylko tam, gdzie sterownik Leiki w ogóle się ładuje — czyli na
starszych systemach albo przy wyłączonym Secure Boot. Na świeżo zainstalowanym
Windows 11 z Secure Boot skończy się to **Kodem 39** w Menedżerze urządzeń
i właśnie dlatego to narzędzie powstało.

---

<sub>Dolnośląskie Biuro Geodezyjne · licencja MIT · program działa wyłącznie
lokalnie, nie łączy się z siecią i niczego nie wysyła.</sub>
