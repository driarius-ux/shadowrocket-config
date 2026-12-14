#!/usr/bin/env python3
"""Build Shadowrocket rules and configuration profiles for driarius-ux/shadowrocket-config.

Uses Python 3 standard library only so it runs identically on macOS and Linux CI.
"""

from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

REPO_OWNER = "driarius-ux"
REPO_NAME = "shadowrocket-config"
REPO_SLUG = f"{REPO_OWNER}/{REPO_NAME}"
REPO_URL = f"https://github.com/{REPO_SLUG}"
CDN_BASE = f"https://cdn.jsdelivr.net/gh/{REPO_SLUG}@main"

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "source"
RULES_DIR = ROOT / "rules"
CONF_DIR = ROOT / "conf"

MSK = dt.timezone(dt.timedelta(hours=3), name="MSK")
USER_AGENT = f"{REPO_NAME}/1.0 (+{REPO_URL})"

GEO_DETECT_URL = (
    "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/"
    "category-ip-geo-detect.list"
)
GEOIP_RU_URL = (
    "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geoip/"
    "ru.list"
)
COMMUNITY_URL = (
    "https://raw.githubusercontent.com/misha-tgshv/shadowrocket-configuration-file/"
    "main/source/community.list"
)
CBR_BANKING_URL = "https://www.cbr.ru/banking_sector/credit/cowebsites/"

CBR_EXCLUDED_RE = re.compile(
    r"(t\.me|vk\.com|ok\.ru|telegram|dzen|twitter|youtube|zen\.yandex|rutube|"
    r"linkedin|play\.google|apps\.apple|appgallery|market\.yandex|max\.ru)",
    re.IGNORECASE,
)


def now_msk_str() -> str:
    return dt.datetime.now(MSK).strftime("%Y-%m-%d %H:%M:%S MSK")


def header(name: str, source: str, total: int, updated: str) -> list[str]:
    return [
        f"# NAME: {name}",
        f"# AUTHOR: {REPO_OWNER}",
        f"# REPO: {REPO_URL}",
        f"# UPDATED: {updated}",
        f"# SOURCE: {source}",
        f"# TOTAL: {total}",
    ]


def read_clean_lines(path: Path) -> list[str]:
    lines: list[str] = []
    seen: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line not in seen:
            seen.add(line)
            lines.append(line)
    return lines


def fetch_text(url: str, timeout: int = 25) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


def write_text(path: Path, lines: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")


def build_domain_suffix_list(src_name: str, dst_name: str, updated: str) -> None:
    src = SOURCE_DIR / src_name
    domains = sorted(read_clean_lines(src))
    out = header(dst_name, f"source/{src_name}", len(domains), updated)
    out.extend(f"DOMAIN-SUFFIX,{d}" for d in domains)
    write_text(RULES_DIR / dst_name, out)


def build_ip_cidr_list(src_name: str, dst_name: str, updated: str) -> None:
    src = SOURCE_DIR / src_name
    cidrs = read_clean_lines(src)
    out = header(dst_name, f"source/{src_name}", len(cidrs), updated)
    out.extend(f"IP-CIDR,{c},no-resolve" for c in cidrs)
    write_text(RULES_DIR / dst_name, out)


def build_raw_rule_list(src_name: str, dst_name: str, updated: str) -> None:
    src = SOURCE_DIR / src_name
    entries = read_clean_lines(src)
    out = header(dst_name, f"source/{src_name}", len(entries), updated)
    out.extend(entries)
    write_text(RULES_DIR / dst_name, out)


def build_geo_detect(updated: str, offline: bool) -> None:
    dst = RULES_DIR / "domains_geo_detect.list"
    if offline and dst.exists():
        print("skip domains_geo_detect.list (--offline)")
        return
    try:
        raw = fetch_text(GEO_DETECT_URL)
    except Exception as exc:
        if dst.exists():
            print(f"WARN: failed to fetch {GEO_DETECT_URL} ({exc}); keeping existing {dst.name}")
            return
        raise
    domains: set[str] = set()
    for line in raw.replace("\r", "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^\+\.", "", line)
        line = re.sub(r"^\.", "", line)
        if not line or line.endswith(".ru"):
            continue
        domains.add(line)
    if len(domains) < 500:
        raise RuntimeError(f"domains_geo_detect.list too small ({len(domains)} entries)")
    sorted_domains = sorted(domains)
    out = header(dst.name, GEO_DETECT_URL, len(sorted_domains), updated)
    out.extend(f"DOMAIN-SUFFIX,{d}" for d in sorted_domains)
    write_text(dst, out)


def build_ips_ru_direct(updated: str, offline: bool) -> None:
    dst = RULES_DIR / "ips_ru_direct.list"
    if offline and dst.exists():
        print("skip ips_ru_direct.list (--offline)")
        return
    try:
        raw = fetch_text(GEOIP_RU_URL, timeout=30)
    except Exception as exc:
        if dst.exists():
            print(f"WARN: failed to fetch {GEOIP_RU_URL} ({exc}); keeping existing {dst.name}")
            return
        raise
    nets: list[ipaddress.IPv4Network] = []
    for line in raw.replace("\r", "").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" in line:
            continue
        try:
            nets.append(ipaddress.IPv4Network(line, strict=False))
        except ValueError:
            continue
    collapsed = list(ipaddress.collapse_addresses(nets))
    if len(collapsed) < 5000:
        if dst.exists():
            print(f"WARN: geoip/ru.list too small ({len(collapsed)} CIDRs); keeping existing")
            return
        raise RuntimeError(f"ips_ru_direct.list too small ({len(collapsed)} CIDRs)")
    out = header(dst.name, GEOIP_RU_URL, len(collapsed), updated)
    # Без no-resolve: для доменов вне списков выше Shadowrocket резолвит IP и сверяет с РФ-подсетями,
    # полностью заменяя ручную настройку внешней GeoLite2 Database.
    out.extend(f"IP-CIDR,{net}" for net in collapsed)
    write_text(dst, out)


def build_community(updated: str, offline: bool) -> None:
    dst = RULES_DIR / "domains_community.list"
    if offline and dst.exists():
        print("skip domains_community.list (--offline)")
        return
    try:
        raw = fetch_text(COMMUNITY_URL)
    except Exception as exc:
        if dst.exists():
            print(f"WARN: failed to fetch {COMMUNITY_URL} ({exc}); keeping existing {dst.name}")
            return
        raise
    before_youtube = True
    body: list[str] = []
    seen: set[str] = set()
    count = 0
    for line in raw.replace("\r", "").splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            body.append(line)
            if line.lower() == "# youtube":
                before_youtube = False
            continue
        rule = f"DOMAIN-KEYWORD,{line}" if before_youtube else f"DOMAIN-SUFFIX,{line}"
        if rule not in seen:
            seen.add(rule)
            body.append(rule)
            count += 1
    if count < 50:
        raise RuntimeError(f"domains_community.list too small ({count} entries)")
    out = header(dst.name, COMMUNITY_URL, count, updated) + body
    write_text(dst, out)


def decode_idn(host: str) -> tuple[str, str | None]:
    decoded = urllib.parse.unquote(host).strip().lower()
    parts = decoded.split(".")
    has_non_ascii = any(ord(ch) > 127 for p in parts for ch in p)
    encoded_parts = [
        p.encode("idna").decode("ascii") if any(ord(ch) > 127 for ch in p) else p
        for p in parts
    ]
    puny = ".".join(encoded_parts)
    return puny, (decoded if has_non_ascii else None)


def build_banking(updated: str, offline: bool) -> None:
    dst = RULES_DIR / "domains_banking.list"
    if offline and dst.exists():
        print("skip domains_banking.list (--offline)")
        return
    try:
        html = fetch_text(CBR_BANKING_URL, timeout=30)
    except Exception as exc:
        if dst.exists():
            print(f"WARN: failed to fetch {CBR_BANKING_URL} ({exc}); keeping existing {dst.name}")
            return
        print(f"WARN: failed to fetch {CBR_BANKING_URL} ({exc}); skipping initial banking list")
        return
    hosts: dict[str, str | None] = {}
    for match in re.finditer(r'href="([^"]+)"', html, re.IGNORECASE):
        href = match.group(1).strip()
        if not re.match(r"^https?://", href, re.IGNORECASE):
            continue
        host = re.sub(r"^https?://", "", href, flags=re.IGNORECASE).split("/")[0].lower()
        host = re.sub(r"^www\.", "", host)
        host = host.split(":")[0]
        if not re.match(r"^[a-z0-9%._-]+\.[a-z0-9_-]+$", host):
            continue
        if CBR_EXCLUDED_RE.search(host):
            continue
        try:
            puny, comment = decode_idn(host)
        except Exception:
            continue
        hosts.setdefault(puny, comment)
    if len(hosts) < 50:
        if dst.exists():
            print(f"WARN: cbr.ru returned too few banking domains ({len(hosts)}); keeping existing")
            return
        print(f"WARN: cbr.ru returned too few banking domains ({len(hosts)}); skipping")
        return
    out = header(dst.name, CBR_BANKING_URL, len(hosts), updated)
    for puny in sorted(hosts):
        comment = hosts[puny]
        if comment:
            out.append(f"DOMAIN-SUFFIX,{puny} # {comment}")
        else:
            out.append(f"DOMAIN-SUFFIX,{puny}")
    write_text(dst, out)


def render_general(conf_name: str, *, include_extended: bool = True, update_url: bool = True) -> str:
    text = (SOURCE_DIR / "General.txt").read_text(encoding="utf-8")
    if update_url:
        text = text.replace("__UPDATE_URL__", f"{CDN_BASE}/conf/{conf_name}")
    else:
        text = re.sub(r"^update-url =.*$", "# update-url отключён, чтобы локальные правки не перезаписывались", text, flags=re.MULTILINE)
    if not include_extended:
        text = re.sub(r"^include = sr_ru_extended\.conf$", "# include = sr_ru_extended.conf", text, flags=re.MULTILINE)
    return text.rstrip("\n")


def build_confs(updated: str) -> None:
    CONF_DIR.mkdir(parents=True, exist_ok=True)

    def geo_rule_block(*, with_adblock: bool) -> list[str]:
        rules = [
            "",
            "# Правила маршрутизации (РФ + Apple/вендоры напрямую, остальное через PROXY)",
            "[Rule]",
            "# 0. Частные локальные сети RFC1918 — всегда напрямую",
            "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
            "IP-CIDR,172.16.0.0/12,DIRECT,no-resolve",
            "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve",
        ]
        if with_adblock:
            rules.extend(
                [
                    "",
                    "# Блокировка рекламы (Advertising -> REJECT)",
                    "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Advertising/Advertising.list,REJECT",
                ]
            )
        rules.extend(
            [
                "",
                "# 1. Принудительно в PROXY (ДО российских IP — защита сервисов на Cloudflare/CDN)",
                f"RULE-SET,{CDN_BASE}/rules/force_proxy.list,PROXY",
                f"RULE-SET,{CDN_BASE}/rules/services_proxy.list,PROXY",
                f"RULE-SET,{CDN_BASE}/rules/force_proxy_ips.list,PROXY,no-resolve",
                "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Telegram/Telegram.list,PROXY",
                "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Instagram/Instagram.list,PROXY",
                "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Facebook/Facebook.list,PROXY",
                "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Whatsapp/Whatsapp.list,PROXY",
                "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/YouTube/YouTube.list,PROXY",
                "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Spotify/Spotify.list,PROXY",
                "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Netflix/Netflix.list,PROXY",
                "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Vimeo/Vimeo.list,PROXY",
                "RULE-SET,https://github.com/toneywhitez/zkeen_rules/releases/latest/download/telegram_ips.list,PROXY,no-resolve",
                "RULE-SET,https://github.com/toneywhitez/zkeen_rules/releases/latest/download/meta_ips.list,PROXY,no-resolve",
                "",
                "# 2. Apple / iCloud и вендоры с антифродом Akamai (Huawei, Zebra) — напрямую",
                f"RULE-SET,{CDN_BASE}/rules/apple_direct.list,DIRECT",
                "IP-CIDR,17.0.0.0/8,DIRECT,no-resolve",
                f"RULE-SET,{CDN_BASE}/rules/vendors_direct.list,DIRECT",
                "",
                "# 3. Российские домены, чекеры IP в РФ-приложениях и российские IP — напрямую",
                f"RULE-SET,{CDN_BASE}/rules/ru_direct.list,DIRECT",
                f"RULE-SET,{CDN_BASE}/rules/domains_ipchecker.list,DIRECT",
                f"RULE-SET,{CDN_BASE}/rules/ips_ru_direct.list,DIRECT",
                "GEOIP,RU,DIRECT",
                "",
                "# 4. Всё остальное — через прокси",
                "FINAL,PROXY",
            ]
        )
        return rules

    # 1. sr_ru_geo.conf — основной профиль (РФ + Apple напрямую, всё остальное PROXY)
    geo_general = render_general("sr_ru_geo.conf")
    write_text(
        CONF_DIR / "sr_ru_geo.conf",
        [f"# @{REPO_OWNER} ({REPO_NAME}), built on {updated}", geo_general, *geo_rule_block(with_adblock=False)],
    )

    # 1b. sr_ru_geo_adblock.conf — sr_ru_geo + блокировка рекламы
    geo_adblock_general = render_general("sr_ru_geo_adblock.conf")
    write_text(
        CONF_DIR / "sr_ru_geo_adblock.conf",
        [
            f"# @{REPO_OWNER} ({REPO_NAME}), built on {updated}",
            geo_adblock_general,
            *geo_rule_block(with_adblock=True),
        ],
    )

    # 2. sr_ru_basic.conf — выборочный профиль (только списки в PROXY, остальное DIRECT)
    basic_general = render_general("sr_ru_basic.conf")
    basic_rules = [
        "",
        "# Выборочные правила маршрутизации (в PROXY идут только сервисы из списков, остальное DIRECT)",
        "[Rule]",
        "# 0. Частные локальные сети RFC1918 — всегда напрямую",
        "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
        "IP-CIDR,172.16.0.0/12,DIRECT,no-resolve",
        "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve",
        "",
        "# 1. Apple / iCloud и вендоры с антифродом Akamai — всегда напрямую",
        f"RULE-SET,{CDN_BASE}/rules/apple_direct.list,DIRECT",
        "IP-CIDR,17.0.0.0/8,DIRECT,no-resolve",
        f"RULE-SET,{CDN_BASE}/rules/vendors_direct.list,DIRECT",
        "",
        "# 2. Зарубежные сервисы + списки сообщества + мессенджеры, медиа и голос",
        f"RULE-SET,{CDN_BASE}/rules/force_proxy.list,PROXY",
        f"RULE-SET,{CDN_BASE}/rules/services_proxy.list,PROXY",
        f"RULE-SET,{CDN_BASE}/rules/force_proxy_ips.list,PROXY,no-resolve",
        f"RULE-SET,{CDN_BASE}/rules/domains_community.list,PROXY",
        f"RULE-SET,{CDN_BASE}/rules/voice_ports.list,PROXY",
        "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Telegram/Telegram.list,PROXY",
        "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Discord/Discord.list,PROXY",
        "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Whatsapp/Whatsapp.list,PROXY",
        "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/YouTube/YouTube.list,PROXY",
        "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Spotify/Spotify.list,PROXY",
        "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Netflix/Netflix.list,PROXY",
        "RULE-SET,https://cdn.jsdelivr.net/gh/blackmatrix7/ios_rule_script@master/rule/Shadowrocket/Vimeo/Vimeo.list,PROXY",
        "RULE-SET,https://github.com/toneywhitez/zkeen_rules/releases/latest/download/telegram_ips.list,PROXY,no-resolve",
        "RULE-SET,https://github.com/toneywhitez/zkeen_rules/releases/latest/download/meta_ips.list,PROXY,no-resolve",
        "",
        "# 3. Всё остальное — напрямую",
        "FINAL,DIRECT",
    ]
    write_text(
        CONF_DIR / "sr_ru_basic.conf",
        [f"# @{REPO_OWNER} ({REPO_NAME}), built on {updated}", basic_general, *basic_rules],
    )

    # 3. sr_ru_whitelist.conf — белые списки РФ + Apple напрямую, всё остальное PROXY
    wl_general = render_general("sr_ru_whitelist.conf")
    wl_rules = [
        "",
        "# Режим белых списков РФ + Apple напрямую, всё остальное через прокси",
        "[Rule]",
        f"RULE-SET,{CDN_BASE}/rules/apple_direct.list,DIRECT",
        "IP-CIDR,17.0.0.0/8,DIRECT,no-resolve",
        "RULE-SET,https://github.com/hydraponique/roscomvpn-geoip/raw/refs/heads/master/release/text/whitelist.txt,DIRECT",
        "RULE-SET,https://raw.githubusercontent.com/hxehex/russia-mobile-internet-whitelist/refs/heads/main/whitelist.txt,DIRECT",
        "",
        "FINAL,PROXY",
    ]
    write_text(
        CONF_DIR / "sr_ru_whitelist.conf",
        [f"# @{REPO_OWNER} ({REPO_NAME}), built on {updated}", wl_general, *wl_rules],
    )

    # 4. sr_ru_extended.conf — локальный шаблон для пользовательских правил (без update-url)
    ext_general = render_general("sr_ru_extended.conf", include_extended=False, update_url=False)
    ext_rules = [
        "",
        "# Собственные локальные правила (добавляются на устройстве и не затираются при обновлении)",
        "# Примеры:",
        "# DOMAIN-SUFFIX,internal.example.ru,DIRECT",
        "# IP-CIDR,198.51.100.10/32,DIRECT,no-resolve",
        "# DOMAIN-SUFFIX,some-blocked-site.com,PROXY",
        f"# RULE-SET,{CDN_BASE}/rules/domains_geo_detect.list,PROXY",
        "[Rule]",
    ]
    write_text(
        CONF_DIR / "sr_ru_extended.conf",
        [f"# @{REPO_OWNER} ({REPO_NAME}), built on {updated}", ext_general, *ext_rules],
    )


def validate() -> None:
    valid_rule_prefixes = (
        "DOMAIN,",
        "DOMAIN-SUFFIX,",
        "DOMAIN-KEYWORD,",
        "IP-CIDR,",
        "IP-CIDR6,",
        "GEOIP,",
        "DST-PORT,",
        "RULE-SET,",
        "FINAL,",
    )
    errors: list[str] = []

    for rule_file in sorted(RULES_DIR.glob("*.list")):
        text = rule_file.read_text(encoding="utf-8")
        if "\u200b" in text or "\u2013" in text:
            errors.append(f"{rule_file.name}: contains non-ASCII dash or zero-width space")
        entries = [
            ln.strip()
            for ln in text.splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
        if not entries:
            errors.append(f"{rule_file.name}: empty rule list")
        for idx, entry in enumerate(entries, start=1):
            if not entry.startswith(valid_rule_prefixes):
                errors.append(f"{rule_file.name}:{idx}: invalid rule prefix: {entry}")

    for conf_file in sorted(CONF_DIR.glob("*.conf")):
        text = conf_file.read_text(encoding="utf-8")
        if "__UPDATE_URL__" in text:
            errors.append(f"{conf_file.name}: unresolved __UPDATE_URL__ placeholder")
        if "[General]" not in text or "[Rule]" not in text:
            errors.append(f"{conf_file.name}: missing [General] or [Rule] section")
        for m in re.finditer(rf"{re.escape(CDN_BASE)}/rules/([A-Za-z0-9_.-]+)", text):
            ref = RULES_DIR / m.group(1)
            if not ref.exists():
                errors.append(f"{conf_file.name}: references missing local rule file {ref.name}")

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        sys.exit(1)
    print("Validation OK.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Shadowrocket rules and configs.")
    parser.add_argument("--offline", action="store_true", help="Skip downloading remote lists if cached")
    args = parser.parse_args()

    updated = now_msk_str()
    RULES_DIR.mkdir(parents=True, exist_ok=True)

    build_domain_suffix_list("force_proxy.list", "force_proxy.list", updated)
    build_ip_cidr_list("force_proxy_ips.list", "force_proxy_ips.list", updated)
    build_domain_suffix_list("services_proxy.list", "services_proxy.list", updated)
    build_domain_suffix_list("apple_direct.list", "apple_direct.list", updated)
    build_domain_suffix_list("vendors_direct.list", "vendors_direct.list", updated)
    build_domain_suffix_list("ru_direct.list", "ru_direct.list", updated)
    build_domain_suffix_list("domains_ipchecker.list", "domains_ipchecker.list", updated)
    build_raw_rule_list("voice_ports.list", "voice_ports.list", updated)

    build_geo_detect(updated, offline=args.offline)
    build_ips_ru_direct(updated, offline=args.offline)
    build_community(updated, offline=args.offline)
    build_banking(updated, offline=args.offline)

    build_confs(updated)
    validate()
    print(f"Build finished at {updated}")


if __name__ == "__main__":
    main()
