# BeMySpace – noindex preview

The read-only public catalogue is loaded directly from Supabase via its publishable key. Only the intentionally published `preview_catalog` table is readable by anonymous or authenticated web users. Raw venues, rooms, evidence and group leaders remain inaccessible. No secret/service-role keys in client code.

No data is embedded as a fallback. Changes to private source records require explicit review and publication to preview_catalog; subsequent page loads pick up the published data. Noindex is not a privacy control: the catalogue and preview URL are public. No accounts, payments, real bookings or automatic messages.

GitHub Actions runs desktop Chromium and mobile WebKit before publishing. The integration checks the live catalogue and handles connection failures without stale listings.
