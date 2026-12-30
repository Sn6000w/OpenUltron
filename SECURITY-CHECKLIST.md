# Checklista bezpieczeństwa OpenUltron (40 punktów)

Poniższa tabela mapuje oba zestawy 20-punktowych procedur bezpieczeństwa na rzeczywisty stan aplikacji **OpenUltron** (lokalna aplikacja jednostanowiskowa na Windows, wersja `1.1.0`). Elementy oznaczone jako **N/A (lokalna aplikacja)** nie dotyczą architektury bez bazy w chmurze / bez kont użytkowników — zamiast udawać ich istnienie, opisano powód.

## Zestaw 1 (punkty 1–20)

| # | Punkt | Status | Implementacja / uwaga |
| :-: | :--- | :--- | :--- |
| 1 | Hide API keys | Wdrożone | Klucze trzymane wyłącznie w `%USERPROFILE%\.openjarvis\cloud-keys.env`, nigdy w repozytorium. `GET /v1/ultron/providers` zwraca wyłącznie zamaskowane podpowiedzi (`nvapi-••••1234`), a pole wpisywania używa `type="password"`. `cloud_router.py` wysyła `GEMINI_API_KEY` w nagłówku `x-goog-api-key` (nigdy w URL). |
| 2 | Purge Git secrets | Wdrożone | Skan całej historii Git (`git log -p --all`) wykazał `0` prawdziwych sekretów. `cloud-keys.env`, `owner.key`, `phone.key`, `cloud_usage.json` są poza Git. |
| 3 | Use public DB key | N/A | Brak zdalnej bazy typu Supabase/Firebase; aplikacja używa lokalnego SQLite. |
| 4 | Enable row-level security | N/A | Lokalna baza SQLite dla jednego użytkownika na tym samym PC (brak tabeli wielodostępowych). |
| 5 | Encrypt sensitive data | Wzmocnione ACL + hash | Pliki wrażliwe (`cloud-keys.env`, `owner.key`, `phone.key`, `ultron.db`, `audit.db`, `knowledge.db`, `ultron_history.jsonl`, `desktop.json`) chronione ścisłymi uprawnieniami NTFS (`SYSTEM`, `Administratorzy`, bieżący użytkownik; `0600` na POSIX). `owner.key` przechowywany wyłącznie jako hash `SHA-256`. `redact()` ukrywa sekrety i polskie hasła/kody OTP przed logowaniem i chmurą. |
| 6 | Enforce server-side auth | Wdrożone | `AuthMiddleware` (gdy ustawiony `api_key`), `phone_link.guard_middleware` (zdalne żądania wymagają klucza parowania `X-Ultron-Phone`), oraz `owner_lock` (`X-Ultron-Owner` sprawdzany przez `secrets.compare_digest`). |
| 7 | Lock record access | Wdrożone | Endpointy administracyjne (`providers`, `desktop-settings`, `quit`, `owner`, `phone`, `tools`) weryfikują origin, host lokalny (`_local_only`) oraz `owner_lock`. |
| 8 | Block field tampering | Wdrożone | Wszystkie endpointy zapisu (`providers`, `history`, `presence`, `desktop-settings`, `upload/ingest`) używają ścisłych modeli Pydantic z `ConfigDict(extra="forbid")` (`strict=True` na `/desktop-settings`). |
| 9 | Secure session cookies | N/A | Aplikacja nie używa sesyjnych ciasteczek (`0` wywołań `set_cookie`) — autoryzacja odbywa się przez nagłówki HTTP. |
| 10 | Hash passwords | Wdrożone | Brak bazy haseł użytkowników. Klucz właściciela (`owner.key`, 256-bit `secrets.token_hex(32)`) jest przechowywany na dysku wyłącznie jako hash `SHA-256` (`sha256:...`) i weryfikowany przez `secrets.compare_digest`. |
| 11 | Rate limit login | Wdrożone | In-memory sliding-window `_rate_limit()` na `/v1/ultron/*`: `admin` `20/min`, `voice` `40/min`, `chat` `60/min` (zwraca HTTP `429`). |
| 12 | Add bot protection | N/A (loopback) | Brak publicznego formularza rejestracji/logowania w sieci (CAPTCHA nie ma sensu na `127.0.0.1`); ochronę przed automatycznym nadużyciem zapewnia guard CSRF/Origin/Host + rate limit. |
| 13 | Parameterize queries | Wdrożone | Pełny skan AST całego `src/` zweryfikował wszystkie `14` dynamicznych `.execute()` — używają wyłącznie statycznych nazw kolumn i parametrów `?` (zero interpolacji danych użytkownika). |
| 14 | Validate all input | Wdrożone | Ścisła walidacja Pydantic (`conversation_id`, liczba/role/rozmiar wiadomości, `image <= 3 MB`, `daily_cloud_limit` `0..100000`, `history`, `presence`, `desktop-settings`, regex nazw modeli i głosów TTS, blokada `\r`, `\n`, `\x00` w `.env`). |
| 15 | Escape user content | Wdrożone | React escapuje treść JSX; skan `dangerouslySetInnerHTML`, `innerHTML`, `outerHTML`, `eval`, `new Function`, `javascript:` w `frontend/src/` zwrócił `0` trafień. |
| 16 | Restrict file uploads | Wdrożone | Pliki wiedzy (`/v1/connectors/upload/ingest/files`): maks. `10` plików, odczyt strumieniowy do `10 MB` (HTTP `413`), allowlista rozszerzeń, sanitacja `Path.name`, CSRF (`_check`). Próbki głosu (`/v1/ultron/voice`): maks. `5` plików po `5 MB`, PCM strumieniowo do `30 s`. |
| 17 | Trim API responses | Wdrożone | `GET /v1/ultron/providers` nie zwraca kluczy; `ultron_actions` redaguje sekrety przez `redact()` i limituje `limit` (`1..500`); nagłówki `Cache-Control: no-store` na `/providers`, `/diagnostics`, `/actions`, `/owner`, `/phone/keys`, `/history`, `/desktop-settings`, `/speak`, `/reply/stream`. |
| 18 | Add security headers | Wdrożone | `SecurityHeadersMiddleware` dodaje `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection: 1; mode=block`, `Strict-Transport-Security`, `Referrer-Policy`, `Permissions-Policy: camera=(self), microphone=(self), geolocation=()` oraz wzmocnione `Content-Security-Policy` (`object-src 'none'; base-uri 'self'; frame-ancestors 'none'`). |
| 19 | Force HTTPS | Wdrożone | `_validate_api_base()` wymusza `https://` dla każdego zdalnego `ULTRON_API_BASE` (`http://` wyłącznie dla loopback), a skan `src/ultron/server/` wykazał `0` zdalnych adresów `http://`. |
| 20 | Scan dependencies | Wdrożone (1 brak łatki) | `npm audit --omit=dev` → **`0` podatności**. `pip-audit`: zaktualizowane `setuptools` (`84.2.1`) i `transformers` (`5.27.1`) — z `5` podatności została `1` bez wydanej łatki upstream (`pillow 13.0.0`, `CVE-2026-137940`). |

## Zestaw 2 (punkty 1–20)

| # | Punkt | Status | Implementacja / uwaga |
| :-: | :--- | :--- | :--- |
| 1 | hide API keys | Wdrożone | Maskowanie po stronie backendu (`_mask_key`), `type="password"` w HUD oraz `x-goog-api-key` zamiast `?key=` w URL. |
| 2 | check env variables | Wdrożone | Spójne ładowanie i usuwanie kluczy w `cloud_router.py` i `ultron_brain.py` (w tym `NVIDIA_API_KEY`, `OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `ZAI_API_KEY`, `DEEPSEEK_API_KEY`, `ULTRON_API_KEY`). |
| 3 | check keys in git | Wdrożone | Brak sekretów w całej historii commitów (`git log -p --all`) i bieżącym drzewie roboczym. |
| 4 | protect admin routes | Wdrożone | `providers`, `desktop-settings`, `quit`, `owner`, `phone` wymagają lokalnego hosta (`_local_only`), prawidłowego `Origin` oraz (gdy włączony) `owner_lock`. |
| 5 | add auth | Wdrożone | `AuthMiddleware`, `phone_link.guard_middleware`, `owner_lock` (hash `SHA-256`). |
| 6 | check user perms | Wdrożone | `OWNER_ONLY = {"self_dev", "restart", "providers", "desktop_settings", "quit"}` + przełączanie pojedynczych narzędzi w `tools_off.json` + potwierdzenie `"tak"` przed `run_command`/usuwaniem/nadpisywaniem plików w `pc_access.py`. |
| 7 | sanitize user inputs | Wdrożone | `_clean_env_value()`, regexy nazw modeli/głosów, walidacja ról i długości wiadomości, `Path.name`, `redact()` z polskimi wzorcami haseł i kodów OTP. |
| 8 | protect against XSS | Wdrożone | Brak `dangerouslySetInnerHTML`/`innerHTML`/`eval`, wzmocnione `CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`. |
| 9 | SQL injection protect | Wdrożone | Wszystkie zapytania parametryzowane; `0` niezabezpieczonych f-string SQL w całym `src/`. |
| 10 | check DB rules | Wdrożone (lokalne ACL) | Lokalny SQLite w katalogu profilu użytkownika Windows z ograniczonymi uprawnieniami NTFS (`SYSTEM`, `Administratorzy`, bieżący użytkownik). |
| 11 | add rate limiting | Wdrożone | `_rate_limit()` (`20/min` admin, `40/min` voice, `60/min` chat → HTTP `429`). |
| 12 | set spend cap | Wdrożone | `ULTRON_DAILY_CLOUD_LIMIT` (domyślnie `200/dzień`, `0` = bez limitu) zliczane w `~/.openjarvis/cloud_usage.json`; po przekroczeniu zero dalszych zapytań chmurowych i automatyczny fallback do lokalnej Ollamy. |
| 13 | secure file uploads | Wdrożone | Limity rozmiaru (`10 MB` → HTTP `413`), liczby plików (`10`), allowlista rozszerzeń, CSRF, dekodowanie `cp1250`, limity nagrań PCM oraz ochrona path traversal w `spa_catch_all` (`is_relative_to`). |
| 14 | CSRF protection | Wdrożone | `_check()` weryfikuje `Origin` względem `_ALLOWED_ORIGINS`, `Host` (DNS-rebinding) oraz `Content-Type: application/json` na operacjach zapisu (w tym `quit`, `providers`, `desktop-settings`, `upload/ingest`). |
| 15 | check CORS settings | Wdrożone | `app.py` jawnie usuwa `"*"` z `allow_origins` i ogranicza origin do lokalnych portów HUD (`5173–5182`, `8000–8009`) oraz `tauri://localhost`; `allow_methods` zawężone do standardowych metod HTTP. |
| 16 | enable HTTPS | Wdrożone | Wymuszenie `https://` dla zdalnych adresów API (`_validate_api_base`) oraz HSTS w nagłówkach odpowiedzi (lokalny serwer HUD pozostaje na loopback `127.0.0.1`). |
| 17 | add security headers | Wdrożone | `SecurityHeadersMiddleware` (z `object-src 'none'; base-uri 'self'; frame-ancestors 'none'`) + `Cache-Control: no-store` na wrażliwych endpointach. |
| 18 | secure cookies | N/A | Brak ciasteczek sesyjnych. |
| 19 | disable debug mode | Wdrożone | FastAPI uruchamia się z `debug=False`, `docs_url=None`, `redoc_url=None`, `openapi_url=None` (włączane wyłącznie jawnie zmienną `ULTRON_DEBUG=1`). |
| 20 | check prod settings | Wdrożone | Wyłączona telemetria (`[analytics] enabled = false`), wyłączona samomodyfikacja kodu (`ULTRON_SELF_DEV` nieustawione), wyłączona ikona w rogu (`widget: false`), produkcyjny build `frontend` (`tsc --noEmit` `0` błędów, `522/522` testów PASS). |
