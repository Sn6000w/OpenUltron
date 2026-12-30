# Checklista bezpieczeństwa OpenUltron (40 punktów)

Poniższa tabela mapuje oba zestawy 20-punktowych procedur bezpieczeństwa na rzeczywisty stan aplikacji **OpenUltron** (lokalna aplikacja jednostanowiskowa na Windows). Elementy oznaczone jako **N/A (lokalna aplikacja)** nie dotyczą architektury bez bazy w chmurze / bez kont użytkowników — zamiast udawać ich istnienie, opisano powód.

## Zestaw 1 (punkty 1–20)

| # | Punkt | Status | Implementacja / uwaga |
| :-: | :--- | :--- | :--- |
| 1 | Hide API keys | Wdrożone | Klucze trzymane wyłącznie w `%USERPROFILE%\.openjarvis\cloud-keys.env`, nigdy w repozytorium. `GET /v1/ultron/providers` zwraca wyłącznie zamaskowane podpowiedzi (`nvapi-••••1234`), a pole wpisywania używa `type="password"`. |
| 2 | Purge Git secrets | Wdrożone | Skan repozytorium wykazał `0` prawdziwych sekretów (wyłącznie testowe wzorce w `ultron_safety.py` i `errorReport.test.ts`). `cloud-keys.env`, `owner.key`, `cloud_usage.json` są poza Git. |
| 3 | Use public DB key | N/A | Brak zdalnej bazy typu Supabase/Firebase; aplikacja używa lokalnego SQLite. |
| 4 | Enable row-level security | N/A | Lokalna baza SQLite dla jednego użytkownika na tym samym PC (brak tabeli wielodostępowych). |
| 5 | Encrypt sensitive data | Częściowo / lokalne ACL | Pliki wrażliwe (`cloud-keys.env`, `owner.key`) chronione ścisłymi uprawnieniami NTFS (`SYSTEM`, `Administratorzy`, bieżący użytkownik; `0600` na POSIX) — `_restrict_file_acl()`. Brak zapisu sekretów w logach (`redact()`). Pełne szyfrowanie DPAPI można dodać w kolejnym kroku. |
| 6 | Enforce server-side auth | Wdrożone | `AuthMiddleware` (gdy ustawiony `api_key`), `phone_link.guard_middleware` (zdalne żądania wymagają klucza parowania `X-Ultron-Phone`), oraz `owner_lock` (`X-Ultron-Owner` sprawdzany przez `secrets.compare_digest`). |
| 7 | Lock record access | Wdrożone | Endpointy administracyjne (`providers`, `desktop-settings`, `quit`, `owner`, `phone`, `tools`) weryfikują origin, host lokalny (`_local_only`) oraz `owner_lock`. |
| 8 | Block field tampering | Wdrożone | `_ProviderUpdate` ma `ConfigDict(extra="forbid")`, a `POST /v1/ultron/desktop-settings` jawnie odrzuca nieznane pola i nieprawidłowe typy (HTTP `400`). |
| 9 | Secure session cookies | N/A | Aplikacja nie używa sesyjnych ciasteczek — autoryzacja odbywa się przez nagłówki HTTP. |
| 10 | Hash passwords | N/A | Brak bazy haseł użytkowników. Klucz właściciela jest losowym tokenem 256-bit (`secrets.token_hex(32)`) porównywanym w stałym czasie (`compare_digest`). |
| 11 | Rate limit login | Wdrożone | In-memory sliding-window `_rate_limit()` na `/v1/ultron/*`: `admin` `20/min`, `voice` `40/min`, `chat` `60/min` (zwraca HTTP `429`). |
| 12 | Add bot protection | N/A (loopback) | Brak publicznego formularza rejestracji/logowania w sieci (CAPTCHA nie ma sensu na `127.0.0.1`); ochronę przed automatycznym nadużyciem zapewnia guard CSRF/Origin/Host + rate limit. |
| 13 | Parameterize queries | Wdrożone | Skan `src/ultron/server/` i `src/ultron/tools/` nie wykazał zapytań budowanych przez `execute(f...)`. |
| 14 | Validate all input | Wdrożone | Walidacja Pydantic (`conversation_id`, liczba/role/rozmiar wiadomości, `image <= 3 MB`, `daily_cloud_limit` `0..100000`, regex nazw modeli i głosów TTS, blokada `\r`, `\n`, `\x00` w `.env`). |
| 15 | Escape user content | Wdrożone | React escapuje treść JSX; skan `dangerouslySetInnerHTML` w `frontend/src/` zwrócił `0` trafień. |
| 16 | Restrict file uploads | Wdrożone | Wgranie próbek głosu (`/v1/ultron/voice`) ograniczone do `5` plików po maks. `5 MB`, a `/v1/ultron/voice/check` strumieniuje ciało z limitem `30 s` PCM bez buforowania całości w RAM. |
| 17 | Trim API responses | Wdrożone | `GET /v1/ultron/providers` nie zwraca kluczy ani zbędnych danych konfiguracyjnych; `ultron_actions` redaguje sekrety przez `redact()` i limituje `limit` (`1..500`); nagłówki `Cache-Control: no-store`. |
| 18 | Add security headers | Wdrożone | `SecurityHeadersMiddleware` dodaje `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `X-XSS-Protection`, `Strict-Transport-Security`, `Referrer-Policy`, `Permissions-Policy` oraz `Content-Security-Policy`. |
| 19 | Force HTTPS | Wdrożone | `_validate_api_base()` wymusza `https://` dla każdego zdalnego `ULTRON_API_BASE` (`http://` dozwolone wyłącznie dla `localhost`, `127.0.0.1`, `::1`). |
| 20 | Scan dependencies | Wdrożone | `npm.cmd --prefix frontend audit --omit=dev` — `0` wykrytych podatności. |

## Zestaw 2 (punkty 1–20)

| # | Punkt | Status | Implementacja / uwaga |
| :-: | :--- | :--- | :--- |
| 1 | hide API keys | Wdrożone | Maskowanie po stronie backendu (`_mask_key`) i `type="password"` w HUD. |
| 2 | check env variables | Wdrożone | Spójne ładowanie i usuwanie kluczy w `cloud_router.py` i `ultron_brain.py` (w tym `NVIDIA_API_KEY`, `OPENROUTER_API_KEY`, `ZAI_API_KEY`, `DEEPSEEK_API_KEY`, `ULTRON_API_KEY`). |
| 3 | check keys in git | Wdrożone | Brak sekretów w historii commitów i bieżącym drzewie roboczym. |
| 4 | protect admin routes | Wdrożone | `providers`, `desktop-settings`, `quit`, `owner`, `phone` wymagają lokalnego hosta (`_local_only`), prawidłowego `Origin` oraz (gdy włączony) `owner_lock`. |
| 5 | add auth | Wdrożone | `AuthMiddleware`, `phone_link.guard_middleware`, `owner_lock`. |
| 6 | check user perms | Wdrożone | `OWNER_ONLY = {"self_dev", "restart", "providers", "desktop_settings", "quit"}` + przełączanie pojedynczych narzędzi w `tools_off.json`. |
| 7 | sanitize user inputs | Wdrożone | `_clean_env_value()`, regexy nazw modeli/głosów, walidacja ról i długości wiadomości, `redact()` przed logowaniem i wysłaniem wyników narzędzi do chmury. |
| 8 | protect against XSS | Wdrożone | Brak `dangerouslySetInnerHTML`, `CSP`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`. |
| 9 | SQL injection protect | Wdrożone | Zapytania parametryzowane; `0` dynamicznych f-string SQL w serwerze i narzędziach. |
| 10 | check DB rules | N/A | Lokalny SQLite w katalogu profilu użytkownika Windows z ograniczonymi ACL. |
| 11 | add rate limiting | Wdrożone | `_rate_limit()` (`20/min` admin, `40/min` voice, `60/min` chat → HTTP `429`). |
| 12 | set spend cap | Wdrożone | `ULTRON_DAILY_CLOUD_LIMIT` (domyślnie `200/dzień`, `0` = bez limitu) zliczane w `~/.openjarvis/cloud_usage.json`; po przekroczeniu zero dalszych zapytań chmurowych i automatyczny fallback do lokalnej Ollamy. |
| 13 | secure file uploads | Wdrożone | Limity rozmiaru, liczby plików i czasu nagrań PCM oraz ochrona przed path traversal w `spa_catch_all` (`is_relative_to`). |
| 14 | CSRF protection | Wdrożone | `_check()` weryfikuje `Origin` względem `_ALLOWED_ORIGINS`, `Host` (DNS-rebinding) oraz `Content-Type: application/json` na operacjach zapisu (w tym `quit`, `providers`, `desktop-settings`). |
| 15 | check CORS settings | Wdrożone | `app.py` jawnie usuwa `"*"` z `allow_origins` i ogranicza origin do `localhost`/`127.0.0.1` oraz `tauri://localhost`; `allow_methods` zawężone do standardowych metod HTTP. |
| 16 | enable HTTPS | Wdrożone | Wymuszenie `https://` dla zdalnych adresów API (`_validate_api_base`) oraz HSTS w nagłówkach odpowiedzi (lokalny serwer HUD pozostaje na loopback `127.0.0.1`). |
| 17 | add security headers | Wdrożone | `SecurityHeadersMiddleware` + `Cache-Control: no-store` na wrażliwych endpointach. |
| 18 | secure cookies | N/A | Brak ciasteczek sesyjnych. |
| 19 | disable debug mode | Wdrożone | FastAPI uruchamia się z `debug=False`, `docs_url=None`, `redoc_url=None`, `openapi_url=None` (włączane wyłącznie jawnie zmienną `ULTRON_DEBUG=1`). |
| 20 | check prod settings | Wdrożone | Wyłączona telemetria (`[analytics] enabled = false`), wyłączona samomodyfikacja kodu (`ULTRON_SELF_DEV` nieustawione), wyłączona ikona w rogu (`widget: false`), produkcyjny build `frontend` (`tsc -b && vite build`). |
