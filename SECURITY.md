# Polityka bezpieczeństwa (Security Policy)

Jeśli odkryjesz lukę bezpieczeństwa w **OpenUltron PL**:

- **Nie publikuj** szczegółów podatności ani prawdziwych kluczy/danych w publicznych Issues.
- Zgłoś problem prywatnie przez funkcję **Security → Report a vulnerability** w repozytorium `Sn6000w/OpenUltron` na GitHubie (lub bezpośrednio do właściciela repozytorium).

## Ważne zasady dla użytkowników

1. **Nigdy nie commituj** plików z kluczami (`cloud-keys.env`, `.env`, `owner.key`, `phone.key`, `cloud_usage.json`). Wszystkie powinny pozostawać w `%USERPROFILE%\.openjarvis\`.
2. Używaj **dziennego limitu zapytań chmurowych** (`ULTRON_DAILY_CLOUD_LIMIT`) podczas podłączania kluczy API.
3. Nie uruchamiaj serwera bez `ULTRON_DEBUG=0` (domyślnie wyłączony) i nie wystawiaj portu `8000` bezpośrednio do publicznego internetu (używaj wyłącznie loopback `127.0.0.1` lub parowanego połączenia Tailscale z kluczem `X-Ultron-Phone`).
4. Włącz **Owner Lock** w Ustawieniach HUD, jeśli chcesz ograniczyć zmianę modeli, ustawień aplikacji, samomodyfikację i zamykanie wyłącznie do własnego okna.
5. Pełny przegląd 40 punktów bezpieczeństwa znajduje się w [SECURITY-CHECKLIST.md](SECURITY-CHECKLIST.md).
