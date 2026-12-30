# Lista zmian (CHANGELOG)

Wszystkie istotne zmiany w publicznym wydaniu **OpenUltron PL** (`Sn6000w/OpenUltron`).

## v1.1.0 — Pełny hardening 40 punktów bezpieczeństwa i łaty CVE (Windows)

### Bezpieczeństwo
- **`owner_lock.py`:** klucz właściciela przechowywany wyłącznie jako hash `SHA-256` (`sha256:...`) porównywany przez `secrets.compare_digest`, z zablokowanym ACL NTFS (`SYSTEM`, `Administratorzy`, bieżący użytkownik; `0600` na POSIX).
- **`phone_link.py`:** zablokowany ACL NTFS (`0600` na POSIX) dla pliku `phone.key`.
- **`middleware.py`:** wzmocniony `Content-Security-Policy` o `object-src 'none'; base-uri 'self'; frame-ancestors 'none'`.
- **`ultron_brain.py`:** zastąpiono 3 ostatnie nietypowane endpointy (`POST /v1/ultron/history`, `/presence`, `/desktop-settings`) ścisłymi modelami Pydantic (`extra="forbid"`, `strict=True` na `/desktop-settings`) i dodano `Cache-Control: no-store` na `/history` i `/desktop-settings`.
- **Skan zależności (`pip-audit` + `npm audit`):** `npm audit --omit=dev` → `0` podatności; zaktualizowane `setuptools` (`84.2.1`, łaty `PYSEC-2026-3447`, `GHSA-xmj3-9gf7-h52w`) i `transformers` (`5.27.1`, łata `CVE-2026-145808`). Pozostaje wyłącznie `pillow 13.0.0` (`CVE-2026-137940`, brak wydanej łatki upstream).

## v1.0.5 — Audyt bezpieczeństwa i spójności kodu (Windows)

### Poprawki bezpieczeństwa i jakości
- **`cloud_router.py`:** klucz `GEMINI_API_KEY` przeniesiony z parametru URL (`?key=`) do nagłówka `x-goog-api-key`, aby nie mógł wyciec w logach zapytań lub wyjątków.
- **`upload_router.py`:** dodana ochrona CSRF (`_check`), `extra="forbid"`, limit rozmiaru pliku `10 MB` (odczyt strumieniowy → HTTP `413`), limit `10` plików naraz, sanitacja nazw plików (`Path.name`) oraz dekodowanie `cp1250` dla polskich plików `.txt`/`.csv`.
- **`app.py`:** domyślna lista CORS rozszerzona na pełny zakres lokalnych portów HUD (`5173–5182` oraz `8000–8009`, bez `*`).
- **`middleware.py`:** `Permissions-Policy` zmieniona na `camera=(self), microphone=(self), geolocation=()`, aby tryb wizji (kamera) działał na tym samym hoście przy zablokowanych stronach trzecich.
- **`ultron_safety.py`:** dodane polskie wzorce redagowania haseł i kodów OTP (`hasło`, `sekret`, `klucz API`, `kod jednorazowy`, `kod weryfikacyjny`).
- **Spójność modelu i czystość paczki:** domyślny `OMNIROUTE_LOCAL_FALLBACK` ujednolicony do `qwen3.5:9b` w `ultron_brain.py` i `openai_compat_engines.py`; usunięte martwe pliki `learning/optimize/` oraz `spec_search/external_adapter.py` zależne od wyciętego `evals` (`0` uszkodzonych importów w całym repozytorium).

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
