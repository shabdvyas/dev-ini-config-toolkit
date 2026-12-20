# INI Config Toolkit
# Parse, coerce, interpolate, merge, validate and diff INI configs.
import re

class IniError(ValueError):
    pass

def parse(text):
    config, section, seen = {}, None, set()
    for line_no, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith((";", "#")):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            config.setdefault(section, {})
            continue
        if "=" not in line and ":" not in line:
            raise IniError(f"line {line_no}: expected key = value")
        sep = "=" if "=" in line else ":"
        key, value = (part.strip() for part in line.split(sep, 1))
        if section is None:
            section = "default"
            config.setdefault(section, {})
        marker = (section, key)
        if marker in seen:
            raise IniError(f"line {line_no}: duplicate {section}.{key}")
        seen.add(marker)
        config[section][key] = value.strip("\"'")
    return config

def coerce(value):
    low = value.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    if re.fullmatch(r"-?\d+\.\d+", value):
        return float(value)
    if "," in value:
        return [coerce(part.strip()) for part in value.split(",")]
    return value

def typed(config):
    return {s: {k: coerce(v) for k, v in items.items()}
            for s, items in config.items()}

def interpolate(config):
    pattern = re.compile(r"\$\{([^}.]+)\.([^}]+)\}")
    resolved = {}
    for section, items in config.items():
        resolved[section] = {}
        for key, value in items.items():
            def replace(match):
                s, k = match.group(1), match.group(2)
                if s not in config or k not in config[s]:
                    raise IniError(f"unknown reference {s}.{k}")
                return config[s][k]
            resolved[section][key] = pattern.sub(replace, value)
    return resolved

def merge(base, override):
    merged = {s: dict(items) for s, items in base.items()}
    for section, items in override.items():
        merged.setdefault(section, {}).update(items)
    return merged

def diff(a, b):
    changes = []
    for section in sorted(set(a) | set(b)):
        for key in sorted(set(a.get(section, {})) | set(b.get(section, {}))):
            va, vb = a.get(section, {}).get(key), b.get(section, {}).get(key)
            if va != vb:
                changes.append((f"{section}.{key}", va, vb))
    return changes

def validate(config, required):
    missing = [f"{s}.{k}" for s, k in required
               if k not in config.get(s, {})]
    return missing

def serialise(config):
    lines = []
    for section, items in config.items():
        lines.append(f"[{section}]")
        lines += [f"{k} = {v}" for k, v in items.items()]
        lines.append("")
    return "\n".join(lines).rstrip()

BASE = """
[site]
name = Shin Craft Motion
domain = shincraftmotion.com
url = https://${site.domain}
[shop]
currency = INR
free_delivery = true
tags = website, reel, logo
price_website = 160
"""
OVERRIDE = "[shop]\nprice_website = 199\n[bot]\nenabled = yes\n"

def main():
    base = interpolate(parse(BASE))
    merged = merge(base, parse(OVERRIDE))
    print(serialise(merged))
    print("\nTyped:", typed(merged))
    print("Diff:", diff(base, merged))
    print("Missing:", validate(merged, [("site", "name"),
                                        ("shop", "upi_id")]))
    try:
        parse("[a]\nx = 1\nx = 2\n")
    except IniError as error:
        print("Duplicate caught:", error)

if __name__ == "__main__":
    main()
