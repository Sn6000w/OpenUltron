<div align="center">

<img src="assets/banner.svg" alt="OpenUltron PL" width="100%"/>

<br/><br/>

<img src="assets/badges/platform.svg" alt="Windows 10 / 11" height="28"/>
<img src="assets/badges/python.svg" alt="Python 3.13 + React" height="28"/>
<img src="assets/badges/ai.svg" alt="Qwen 3.5 · 9B / 4B + API" height="28"/>
<img src="assets/badges/security.svg" alt="Security Hardened" height="28"/>
<a href="LICENSE"><img src="assets/badges/license.svg" alt="Licencja Apache 2.0" height="28"/></a>

<br/><br/>

**Lekki, bezpieczny i lokalny asystent głosowy oraz tekstowy AI dla Windows (język polski).**<br/>
Działa na **Ollama Qwen 3.5** (`9B` lub szybszy `4B`) albo na opcjonalnych kluczach chmurowych (**NVIDIA**, **OpenRouter**, **Gemini**, **GLM**, **OpenAI**, **Claude**, **DeepSeek**) — z przełączaniem modeli na żywo w Ustawieniach HUD i utwardzonymi procedurami bezpieczeństwa.

<br/>

<a href="Zainstaluj_OpenUltron.cmd"><strong>Instalacja 1-klik</strong></a>
&nbsp;&nbsp;•&nbsp;&nbsp;
<a href="CHANGELOG.md">Lista zmian</a>
&nbsp;&nbsp;•&nbsp;&nbsp;
<a href="SECURITY-CHECKLIST.md">Checklista bezpieczeństwa</a>
&nbsp;&nbsp;•&nbsp;&nbsp;
<a href="SECURITY.md">Polityka bezpieczeństwa</a>
&nbsp;&nbsp;•&nbsp;&nbsp;
<a href="LICENSE">Licencja</a>

</div>

---

## Co potrafi aplikacja?

- **Język polski (mowa i pisanie):** domyślna obsługa `pl-PL` w HUD, rozpoznawanie mowy `faster-whisper-small`, polskie odpowiedzi, synteza głosu `pl-PL-MarekNeural` / `pl-PL-ZofiaNeural` oraz pakiet potwierdzeń i komend [pl.json](src/ultron/languages/pl.json).
- **Pełna kontrola nad komputerem (56 narzędzi):** natywne wywoływanie narzędzi na lokalnym modelu Qwen 3.5 i w chmurze (np. `odpal mi opere`, Discord, Gemini, Spotify, VS Code, mysz/klawiatura w aktywnym oknie i przeglądarce `Opera`/`Chrome`/`Edge`, pliki/foldery `pc_access.py`, schowek, PowerShell z potwierdzeniem, status systemu, pogoda, wyszukiwarka, przypomnienia, pamięć, czytanie ekranu). Ryzykowne operacje (np. PowerShell, usunięcie/nadpisanie pliku, zamknięcie procesu, wysłanie e-maila) wymagają jawnego potwierdzenia.
- **Przełącznik modeli i kluczy AI na żywo:** bez restartu serwera przełączasz się w **Ustawienia → Mózg i klucze AI** między mocniejszym **Qwen 3.5 9B**, szybszym **Qwen 3.5 4B** oraz własnymi kluczami API w chmurze.
- **Czysty pulpit i pełna kontrola:**
  - Pływająca kula (*orb*) w rogu ekranu jest domyślnie **wyłączona** (`"widget": false` w `%USERPROFILE%\.openjarvis\desktop.json`) — można ją włączyć w Ustawieniach lub zasobniku.
  - Przycisk **Wyłącz Ultrona** (ikona zasilania w prawym górnym rogu HUD, w Ustawieniach i w zasobniku) zamyka serwer, okno i proces tła.
- **Kontrola kosztów i bezpieczeństwa:** wbudowany dzienny limit zapytań chmurowych (`ULTRON_DAILY_CLOUD_LIMIT`, domyślnie `200/dzień`) automatycznie cofa Ultrona na lokalną Ollamę po osiągnięciu limitu.

---

## Przełączanie modeli i kluczy API

Otwórz **Ustawienia (ikona koła zębatego) → Mózg i klucze AI (lokalnie / chmura)**:

| Opcja | Tryb | Charakterystyka |
| :--- | :--- | :--- |
| **`qwen3.5:9b`** | Lokalnie (Ollama) | Lepsza jakość odpowiedzi po polsku, narzędzia i vision (~`6.6 GB`) |
| **`qwen3.5:4b`** | Lokalnie (Ollama) | Mniejszy i szybszy model, w pełni w VRAM 8 GB (~`3.3 GB`) |
| **NVIDIA (`NVIDIA_API_KEY`)** | Chmura + lokalny fallback | Darmowy klucz `nvapi-…` (domyślnie `nvidia/nemotron-3.5-lightning-30b-a3b`) |
| **OpenRouter (`OPENROUTER_API_KEY`)** | Chmura + lokalny fallback | Klucz `sk-or-…`, w tym modele `:free` |
| **Google Gemini (`GEMINI_API_KEY`)** | Chmura + lokalny fallback | Domyślnie `gemini-3.8-flash` |
| **Z.ai GLM / OpenAI / Claude / DeepSeek** | Chmura + lokalny fallback | Klucz API wpisywany wyłącznie w polu hasła |
| **Własny (OpenAI-compatible)** | Chmura / localhost | Wymagany `HTTPS` (zwykłe `HTTP` tylko dla `127.0.0.1` / `localhost`) |

> **Ochrona sekretów:** interfejs i API nigdy nie zwracają surowych kluczy (wyłącznie zamaskowane podpowiedzi, np. `nvapi-••••1234`). Zapis odbywa się atomowo poza repozytorium w `%USERPROFILE%\.openjarvis\cloud-keys.env` z uprawnieniami NTFS ograniczonymi do Twojego konta Windows, `SYSTEM` i `Administratorów`.

---

## Jak zainstalować? (3 kroki)

1. Pobierz repozytorium (`git clone https://github.com/Sn6000w/OpenUltron.git` lub **Code → Download ZIP** i rozpakuj).
2. Uruchom **`Zainstaluj_OpenUltron.cmd`** — zainstaluje środowisko Python (`.venv`), zbuduje interfejs HUD i utworzy skróty na Pulpicie oraz w Menu Start.
3. Kliknij skrót **`Ultron`** na Pulpicie (lub uruchom **`Start Ultron.cmd`**).

> **Wymagania:** Windows 10/11, **[uv](https://docs.astral.sh/uv/)**, **Node.js 22+**. Dla pracy 100% lokalnej zainstaluj **[Ollama](https://ollama.com/download)** i pobierz model:
> ```powershell
> ollama pull qwen3.5:9b
> ollama pull qwen3.5:4b   # opcjonalnie szybszy wariant
> ```

---

## Bezpieczeństwo (podsumowanie)

Repozytorium publiczne zawiera **wyłącznie pliki potrzebne użytkownikom do działania aplikacji** (bez plików testowych, dokumentacji deweloperskiej, projektów pobocznych, obrazków promocyjnych ani sekretów).

Pełny audyt 40 punktów znajduje się w **[SECURITY-CHECKLIST.md](SECURITY-CHECKLIST.md)** oraz polityce **[SECURITY.md](SECURITY.md)**:
- **Brak kluczy API, tokenów, danych osobowych, plików deweloperskich i automatycznych aktualizacji** (zero zapytań do GitHub Releases / PyPI w tle).
- `debug=False`, ukryte `/docs`, `/redoc`, `/openapi.json` (włączane wyłącznie przez `ULTRON_DEBUG=1`).
- Rate limiting (`admin`: `20/min`, `voice`: `40/min`, `chat`: `60/min` → HTTP `429`).
- Spend cap (`ULTRON_DAILY_CLOUD_LIMIT` w `cloud_usage.json`).
- `Owner Lock` (`secrets.token_hex(32)` + `secrets.compare_digest()`), ochrona CSRF / DNS-rebinding / ścisły CORS bez wildcard `"*"`.
- Wymuszenie `HTTPS` dla zdalnych `ULTRON_API_BASE`, walidacja Pydantic (`extra="forbid"`), blokada wstrzyknięć `.env` i `Cache-Control: no-store`.
- Nagłówki bezpieczeństwa (`X-Content-Type-Options`, `X-Frame-Options`, `CSP`, `Referrer-Policy`, `Permissions-Policy`, `HSTS`).
- Czysty skan zależności frontendu (`npm audit --omit=dev` — `0` podatności).

---

## Najczęstsze pytania (FAQ)

<details>
<summary><b>Czy moje rozmowy i klucze trafiają do internetu?</b></summary>

<br/>

W domyślnym trybie **`ollama`** (`qwen3.5:9b` / `qwen3.5:4b`) wszystkie zapytania i odpowiedzi przetwarzane są **lokalnie na Twoim komputerze**. Połączenie sieciowe jest używane tylko wtedy, gdy sam włączysz dostawcę chmurowego z własnym kluczem API, korzystasz z wyszukiwarki/pogody albo syntezy mowy Edge TTS.

</details>

<details>
<summary><b>Czy do pisania potrzebuję mikrofonu?</b></summary>

<br/>

Nie — czat tekstowy w HUD działa zawsze, także bez mikrofonu. Do trybu głosowego wymagany jest podłączony mikrofon w systemie Windows.

</details>

<details>
<summary><b>Jak wyłączyć lub włączyć pływającą ikonę (orb) w rogu?</b></summary>

<br/>

Ikona jest domyślnie **wyłączona**. Możesz ją przełączać w **Ustawienia → Aplikacja i ikona w rogu → Pływająca ikona w rogu ekranu (orb)** albo z menu ikony w zasobniku systemowym.

</details>

<details>
<summary><b>Czy ta paczka zawiera pliki deweloperskie lub klucze?</b></summary>

<br/>

Nie. Repozytorium zawiera pojedynczy, czysty commit wyłącznie z plikami potrzebnymi do uruchomienia aplikacji (`src/`, `frontend/`, `configs/ultron/`, `assets/`, instalator i dokumentacja użytkownika). Dane prywatne i klucze przechowywane są wyłącznie lokalnie w `%USERPROFILE%\.openjarvis\`.

</details>

---

## Licencja i atrybucja (Apache License 2.0)

Ten projekt jest modyfikacją oprogramowania open source udostępnionego na licencji **[Apache License 2.0](LICENSE)**. Wymagane prawnie informacje o prawach autorskich, licencji i projektach źródłowych (**OpenJarvis** oraz **OpenUltron**) zostały zachowane w plikach **[LICENSE](LICENSE)** oraz **[NOTICE](NOTICE)**.
