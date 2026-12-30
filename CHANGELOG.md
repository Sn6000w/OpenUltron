# Lista zmian (CHANGELOG)

Wszystkie istotne zmiany w publicznym wydaniu **OpenUltron PL** (`Sn6000w/OpenUltron`).

## v1.0.0 — Wydanie publiczne (Windows)

### Nowości
- **Pełne wsparcie języka polskiego** (mowa i pisanie): HUD `pl-PL`, rozpoznawanie mowy `faster-whisper-small`, polskie odpowiedzi, synteza mowy `pl-PL-MarekNeural` / `pl-PL-ZofiaNeural`, pakiet komend i potwierdzeń `src/ultron/languages/pl.json`, polskie nazwy folderów (`Pulpit`, `Pobrane`, `Dokumenty`, `Obrazy`, `Wideo`, `Muzyka`) oraz polskie bramki `read_screen` i `read_clipboard`.
- **Pełny dostęp do komputera (56 aktywnych narzędzi):** uruchamianie i zamykanie aplikacji (m.in. Opera, Gemini, Discord, Spotify, VS Code, z rozmytym dopasowaniem literówek), sterowanie myszą/klawiaturą w aktywnym oknie i przeglądarce (`Opera`/`Chrome`/`Edge`), oraz nowy moduł `pc_access.py` (`list_folder`, `read_file`, `write_file`, `make_folder`, `delete_file`, `write_clipboard`, `run_command` PowerShell z potwierdzeniem).
- **Natywne narzędzia na lokalnym modelu Ollama (Qwen 3.5) oraz chmurze:** adaptacyjne myślenie (`reasoning_effort`: `none`/`low`/`medium` na Gemini, NVIDIA i OmniRoute), podniesione limity tokenów (`1024` lokalnie, `1200–3000` w chmurze), strukturalne odpowiedzi dla pytań/kodu i pamięć ostatnich tur przy korektach.
- **Przełącznik modeli i kluczy API na żywo** w Ustawieniach HUD (`qwen3.5:9b`, szybszy `qwen3.5:4b`, NVIDIA, OpenRouter, Google Gemini, Z.ai GLM, OpenAI, Anthropic Claude, DeepSeek lub własny serwer OpenAI-compatible).
- **Pełna kontrola nad ikoną w rogu i wyłączaniem:** pływający orb wyłączony domyślnie (`widget: false`), przycisk **Wyłącz Ultrona** w HUD, Ustawieniach oraz w zasobniku systemowym.
- **Instalator jednym kliknięciem** (`Zainstaluj_OpenUltron.cmd`) oraz odchudzone repozytorium publiczne bez zbędnych plików deweloperskich, testowych i bez automatycznych aktualizacji (zero zapytań do GitHub / PyPI w tle).

### Bezpieczeństwo
- Wyłączony tryb debug oraz `/docs`, `/redoc`, `/openapi.json` (włączane wyłącznie jawnie przez `ULTRON_DEBUG=1`).
- Wprowadzony dzienny limit zapytań chmurowych (`ULTRON_DAILY_CLOUD_LIMIT`, domyślnie `200/dzień`) z automatycznym powrotem do lokalnej Ollamy.
- Rate limiting (`admin`: `20/min`, `voice`: `40/min`, `chat`: `60/min` → HTTP `429`).
- Rozszerzony `Owner Lock` (`self_dev`, `restart`, `providers`, `desktop_settings`, `quit`), maskowanie kluczy w API/UI, wymuszenie `HTTPS` dla zdalnych adresów API, blokada manipulacji polami (`extra="forbid"`) oraz ochrona przed wstrzyknięciem do `.env`.
- Zobacz pełną checklistę w [SECURITY-CHECKLIST.md](SECURITY-CHECKLIST.md) i politykę w [SECURITY.md](SECURITY.md).
