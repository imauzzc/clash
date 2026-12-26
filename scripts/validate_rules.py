"""Validate the home template and optional upstream snapshots. Python 3.10+."""
import argparse
import ipaddress
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "https://raw.githubusercontent.com/imauzzc/clash/main/rules/"
EXTERNAL_LISTS = {
    "https://raw.githubusercontent.com/TG-Twilight/AWAvenue-Ads-Rule/main/Filters/AWAvenue-Ads-Rule-Surge-RULE-SET.list",
}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def records(path):
    text = path.read_text(encoding="utf-8")
    check(not text.startswith("\ufeff"), f"BOM in {path}")
    return [s for row in text.splitlines() if (s := row.strip()) and not s.startswith(("#", ";"))]


def fields(data):
    """Read the varint and length-delimited fields used by V2Ray GeoSite."""
    pos = 0

    def number():
        nonlocal pos
        value = 0
        for shift in range(0, 70, 7):
            byte = data[pos]
            pos += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value
        raise ValueError("Invalid protobuf integer")

    while pos < len(data):
        tag = number()
        wire = tag & 7
        check(wire in (0, 2), "Unexpected GeoSite encoding")
        value = number()
        if wire == 2:
            end = pos + value
            check(end <= len(data), "Truncated GeoSite database")
            value = data[pos:end]
            pos = end
        yield tag >> 3, value


def verify_geo(path, needed):
    found = set()
    for tag, entry in fields(path.read_bytes()):
        if tag != 1:
            continue
        name = next(v.decode().lower() for k, v in fields(entry) if k == 1)
        attributes = {x.split("@")[1] for x in needed if x.startswith(name + "@")}
        if name not in needed and not attributes:
            continue
        for key, domain in fields(entry):
            if key != 2:
                continue
            found.add(name)
            if not attributes:
                break
            for field, attr in fields(domain):
                if field == 3:
                    label = dict(fields(attr))[1].decode().lower()
                    found.add(name + "@" + label)
                    attributes.discard(label)
    check(not needed - found, f"Missing or empty GeoSite categories: {needed - found}")
    print(f"GeoSite: {len(needed)} categories verified")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--geosite", type=Path)
    parser.add_argument("--telegram", type=Path)
    args = parser.parse_args()
    ini = records(ROOT / "config/Home_Routing.ini")
    urls, geo, order, domains, nets = set(), set(), [], {}, {}
    for line in ini:
        check(line == "[custom]" or line.startswith(("custom_proxy_group=", "ruleset=",
              "enable_rule_generator=", "overwrite_original_rules=")), f"Unexpected line: {line}")
        if not line.startswith("ruleset="):
            continue
        policy, value = line[8:].split(",", 1)
        check(value not in order and policy, f"Duplicate or invalid rule: {line}")
        order.append(value)
        if value.startswith("[]GEOSITE,"):
            geo.add(value.split(",")[1])
            continue
        if value in ("[]GEOIP,CN", "[]FINAL") or value in EXTERNAL_LISTS:
            continue
        if value.startswith("[]DOMAIN-SUFFIX,"):
            rows = [value[2:]]
        else:
            name = value.removeprefix(PREFIX)
            check(value.startswith(PREFIX) and re.fullmatch(r"[\w-]+\.list", name), value)
            urls.add(name)
            rows = records(ROOT / "rules" / name)
            check(rows, f"Empty list: {name}")
            nets[name] = set()
        for row in rows:
            parts = row.split(",")
            kind, addr = parts[:2]
            if kind in ("IP-CIDR", "IP-CIDR6"):
                net = ipaddress.ip_network(addr)
                check(parts[2:] == ["no-resolve"] and net.version == (6 if kind.endswith("6") else 4), row)
                check(not any(net.overlaps(other) for other in nets[name]), f"Overlapping range in {name}: {net}")
                nets[name].add(net)
            else:
                check(kind in ("DOMAIN", "DOMAIN-SUFFIX") and len(parts) == 2
                      and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
                              for label in addr.lower().split(".")), row)
                key = addr.lower()
                check(key not in domains, f"Duplicate domain: {key}")
                domains[key] = kind
    for key in domains:
        parts = key.split(".")
        for i in range(1, len(parts)):
            parent = ".".join(parts[i:])
            check(domains.get(parent) != "DOMAIN-SUFFIX", f"{parent} also covers {key}")
    check(urls == {p.name for p in (ROOT / "rules").glob("*.list")}, "Unreferenced list or missing file")
    check(order[-2:] == ["[]GEOIP,CN", "[]FINAL"], "Bad fallback order")
    apac, us, other = (nets[f"Telegram_{k}.list"] for k in ("APAC", "US", "Other"))
    check(not any(a.overlaps(b) for a in apac for b in us), "Conflicting Telegram regions")
    for net in apac | us:
        check(any(net.version == n.version and net.subnet_of(n) for n in other), f"Check Telegram region: {net}")
    if args.telegram:
        official = {ipaddress.ip_network(x) for x in records(args.telegram)}
        local = other - {ipaddress.ip_network("95.161.76.100/32")}
        check(local == official, f"Review Telegram changes: missing {official-local}, old {local-official}")
        print(f"Telegram: {len(official)} official ranges verified")
    if args.geosite:
        verify_geo(args.geosite, geo)
    print(f"OK: {len(order)} rules, {len(urls)} lists, {len(domains)} domains")


if __name__ == "__main__":
    main()
