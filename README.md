# Shadowrocket Configuration

Универсальные конфигурации маршрутизации и автообновляемые списки правил для **Shadowrocket** (iOS / iPadOS / macOS / tvOS), вдохновлённые проектом [misha-tgshv/shadowrocket-configuration-file](https://github.com/misha-tgshv/shadowrocket-configuration-file).

Не содержат привязки к конкретным серверам, прокси-узлам или приватным адресам — подходят к любому серверу или подписке.

## Установка в 1 касание (iPhone / iPad / Mac)

Откройте страницу установки на устройстве в Safari (кнопки `shadowrocket://config/add/...` + копирование ссылок):

- **Страница быстрой установки:** https://driarius-ux.github.io/shadowrocket-config/

Или отсканируйте QR-код камерой iPhone / встроенным сканером Shadowrocket:

| `sr_ru_geo.conf` *(рекомендуется)* | `sr_ru_geo_adblock.conf` | `sr_ru_basic.conf` | `sr_ru_whitelist.conf` |
|---|---|---|---|
| ![QR sr_ru_geo](docs/qr/sr_ru_geo.png) | ![QR sr_ru_geo_adblock](docs/qr/sr_ru_geo_adblock.png) | ![QR sr_ru_basic](docs/qr/sr_ru_basic.png) | ![QR sr_ru_whitelist](docs/qr/sr_ru_whitelist.png) |

Прямые deeplink-ссылки:

```text
shadowrocket://config/add/https://cdn.jsdelivr.net/gh/driarius-ux/shadowrocket-config@main/conf/sr_ru_geo.conf
shadowrocket://config/add/https://cdn.jsdelivr.net/gh/driarius-ux/shadowrocket-config@main/conf/sr_ru_geo_adblock.conf
shadowrocket://config/add/https://cdn.jsdelivr.net/gh/driarius-ux/shadowrocket-config@main/conf/sr_ru_basic.conf
shadowrocket://config/add/https://cdn.jsdelivr.net/gh/driarius-ux/shadowrocket-config@main/conf/sr_ru_whitelist.conf
```

## Готовые конфигурации

| Профиль | Описание | jsDelivr (рекомендуется для РФ) | GitHub Raw |
|---|---|---|---|
| **sr_ru_geo.conf** *(основной)* | Гео-режим (`FINAL,PROXY`): сервисы на Cloudflare/AI/Meta/Telegram/медиа (YouTube, Spotify, Netflix, Vimeo) и популярные зарубежные инструменты принудительно в `PROXY`; локальные сети RFC1918, **Apple/iCloud (`17.0.0.0/8`)**, вендоры с антифродом (`huawei.com`, `zebra.com`), российские домены, чекеры IP в РФ-приложениях и автообновляемые РФ-подсети (`ips_ru_direct.list`) — напрямую (`DIRECT`). | `https://cdn.jsdelivr.net/gh/driarius-ux/shadowrocket-config@main/conf/sr_ru_geo.conf` | `https://raw.githubusercontent.com/driarius-ux/shadowrocket-config/main/conf/sr_ru_geo.conf` |
| **sr_ru_geo_adblock.conf** | Всё из `sr_ru_geo.conf` + блокировка рекламы (`Advertising.list → REJECT`). | `https://cdn.jsdelivr.net/gh/driarius-ux/shadowrocket-config@main/conf/sr_ru_geo_adblock.conf` | `https://raw.githubusercontent.com/driarius-ux/shadowrocket-config/main/conf/sr_ru_geo_adblock.conf` |
| **sr_ru_basic.conf** | Выборочный режим (`FINAL,DIRECT`): весь трафик напрямую, через `PROXY` идут только списки зарубежных сервисов, сообщества, мессенджеры, медиа и голосовые порты; Apple/iCloud и RFC1918 всегда `DIRECT`. | `https://cdn.jsdelivr.net/gh/driarius-ux/shadowrocket-config@main/conf/sr_ru_basic.conf` | `https://raw.githubusercontent.com/driarius-ux/shadowrocket-config/main/conf/sr_ru_basic.conf` |
| **sr_ru_whitelist.conf** | Белые списки РФ + Apple/iCloud напрямую (`DIRECT`), остальное в `PROXY`. | `https://cdn.jsdelivr.net/gh/driarius-ux/shadowrocket-config@main/conf/sr_ru_whitelist.conf` | `https://raw.githubusercontent.com/driarius-ux/shadowrocket-config/main/conf/sr_ru_whitelist.conf` |
| **sr_ru_extended.conf** | Шаблон для локальных пользовательских правил (внутренние домены, подсети, IP-исключения). Подключается через `include` и не перезаписывается при автообновлении. | `https://cdn.jsdelivr.net/gh/driarius-ux/shadowrocket-config@main/conf/sr_ru_extended.conf` | `https://raw.githubusercontent.com/driarius-ux/shadowrocket-config/main/conf/sr_ru_extended.conf` |

## Быстрая установка в Shadowrocket

1. На вкладке **Home** добавьте ваш сервер или подписку.
2. Откройте https://driarius-ux.github.io/shadowrocket-config/ в Safari на устройстве и нажмите **«Установить в Shadowrocket»** на нужном профиле (или отсканируйте QR-код выше, либо добавьте URL вручную через **Config → «+»** → **Download**).
3. Нажмите на скачанный конфиг → **Use Config**.
4. На главном экране выберите **Global Routing → Config**.
5. Для фонового автообновления включите **Settings → Config → Auto Background Update** (URL `update-url` уже прописан в каждом профиле).
6. **Настраивать `GeoLite2 Database` вручную не требуется:** в `sr_ru_geo.conf` и `sr_ru_geo_adblock.conf` подключён ежедневно обновляемый список российских IPv4-подсетей `rules/ips_ru_direct.list` (плюс встроенный `Country.db` в Shadowrocket). При желании можно дополнительно указать внешние базы в **Settings → GeoLite2 Database**:
   - **Country:** `https://cdn.jsdelivr.net/gh/Loyalsoldier/geoip@release/Country-without-asn.mmdb`
   - **ASN:** `https://cdn.jsdelivr.net/gh/Loyalsoldier/geoip@release/GeoLite2-ASN.mmdb`
7. *(Опционально)* Скачайте `sr_ru_extended.conf` (или создайте локальный конфиг с таким именем) и добавьте в его `[Rule]` свои личные/локальные домены и IP — они не затрутся при обновлении основного профиля.

## Списки правил (`rules/`)

- `force_proxy.list` — сервисы с принудительным маршрутом через `PROXY` до российских IP: OpenAI/ChatGPT, Anthropic/Claude, xAI/Grok, Bybit, Instagram, Facebook, Threads, WhatsApp, Telegram, TikTok, Habr, `net.coffee`.
- `force_proxy_ips.list` — Telegram DC подсети (`91.108.0.0/16`, `149.154.160.0/20`, `185.76.151.0/24`) с `no-resolve`.
- `services_proxy.list` — популярные зарубежные и рабочие сервисы (GitHub, Discord, X/Twitter, Canva, Framer, Fal.ai, Runway, Notion, Passwork, YouTube, Spotify, Netflix, Vimeo, AOL, Microsoft Downloads/Dev и др.).
- `apple_direct.list` — домены Apple/iCloud (`icloud.com`, `icloud-content.com`, `apple.com`, `aaplimg.com`, `cdn-apple.com`, `mzstatic.com` и др.), чтобы App Store и видео iCloud шли напрямую через ближние CDN.
- `vendors_direct.list` — вендоры с жёстким антифродом Akamai (`huawei.com`, `zebra.com`), которые режут прокси-выходы и должны идти напрямую (`DIRECT`).
- `ru_direct.list` — `.ru`, `.su`, `.рф` (`xn--p1ai`) и крупные российские сервисы (`vk`, `yandex`, `mail.ru`, `ok.ru`, `avito.ru`, `ozon.ru`).
- `ips_ru_direct.list` — автообновляемый список российских IPv4-подсетей из `MetaCubeX/meta-rules-dat` (`geoip/ru.list`, без `no-resolve`, заменяет ручную настройку `GeoLite2 Database`).
- `domains_ipchecker.list` — чекеры IP в российских приложениях (`checkip.amazonaws.com`, `ipify.org`, `ifconfig.me`, `eu.2gis.com`, `ping.ozon.kz`, `x5static.net`) → `DIRECT` в `sr_ru_geo.conf`.
  > Обратите внимание: из-за этого `api.ipify.org` в `sr_ru_geo.conf` показывает ваш прямой IP. Для проверки выхода прокси используйте `ip.net.coffee`, `2ip.io`, `browserleaks.com` или `whoer.net`.
- `domains_geo_detect.list` — автообновляемый список сервисов определения IP/гео (из `MetaCubeX/meta-rules-dat`).
- `domains_community.list` — автообновляемый список сообщества из `misha-tgshv/shadowrocket-configuration-file`.
- `domains_banking.list` — автообновляемый список доменов российских банков с `cbr.ru`.
- `voice_ports.list` — порты голосовых/видеозвонков (WhatsApp, Telegram, Google Meet).

## Локальная сборка и автообновление

Сборка работает на стандартном Python 3 без внешних зависимостей:

```bash
chmod +x tools/build.sh
./tools/build.sh
```

GitHub Actions (`.github/workflows/build-and-publish.yml`) запускается ежедневно в 03:00 MSK, при ручном запуске (`workflow_dispatch`) и при изменениях в `source/` или `tools/`. Коммит создаётся только при реальных изменениях в правилах или конфигах (без пустых коммитов ради метки времени).
