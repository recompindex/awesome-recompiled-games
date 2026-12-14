"""Validate the public data using the JSON Schema subset in data/schema."""
from datetime import date
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

DATA = Path(__file__).resolve().parents[1] / "data"
JSON_TYPES = {"array": list, "object": dict, "string": str, "boolean": bool}
URL = re.compile(r"(?:[a-z][a-z0-9+.-]*://|www\.)[^\s<>]+", re.IGNORECASE)
BLOCKED_URL = re.compile(r"torrent|\.iso|romsfun|vimm|myrient|xiso|/releases/download/", re.IGNORECASE)


def check_format(value, format_name):
    if format_name == "date":
        return bool(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)) and bool(date.fromisoformat(value))
    if format_name == "uri":
        parsed = urlsplit(value)
        return (
            parsed.scheme in {"http", "https"}
            and bool(parsed.hostname)
            and parsed.username is None
            and not re.search(r'[\s\x00-\x1f\x7f<>"\\]', value)
        )
    raise ValueError(f"unsupported schema format: {format_name}")


def validate(value, schema, path):
    expected = schema["type"]
    if type(value) is not JSON_TYPES[expected]:
        yield f"{path}: expected {expected}"
        return

    if "enum" in schema and value not in schema["enum"]:
        yield f"{path}: expected one of {schema['enum']}"
    if expected == "string":
        if len(value) < schema.get("minLength", 0):
            yield f"{path}: string is too short"
        if "pattern" in schema and not re.search(schema["pattern"], value):
            yield f"{path}: does not match {schema['pattern']}"
        if "format" in schema:
            try:
                valid = check_format(value, schema["format"])
            except ValueError:
                valid = False
            if not valid:
                yield f"{path}: invalid {schema['format']}"
        for match in URL.finditer(value):
            url = match.group()
            decoded = unquote(url)
            while decoded != url:
                url, decoded = decoded, unquote(decoded)
            if BLOCKED_URL.search(url):
                yield f"{path}: prohibited URL"
    elif expected == "array":
        if len(value) < schema.get("minItems", 0):
            yield f"{path}: too few items"
        if schema.get("uniqueItems") and len(value) != len({json.dumps(item, sort_keys=True) for item in value}):
            yield f"{path}: duplicate items"
        for index, item in enumerate(value):
            yield from validate(item, schema["items"], f"{path}[{index}]")
    elif expected == "object":
        properties = schema["properties"]
        for key in schema.get("required", []):
            if key not in value:
                yield f"{path}.{key}: required field is missing"
        for key, dependencies in schema.get("dependentRequired", {}).items():
            if key in value:
                for dependency in dependencies:
                    if dependency not in value:
                        yield f"{path}.{dependency}: required when {key} is present"
        for key, item in value.items():
            if key in properties:
                yield from validate(item, properties[key], f"{path}.{key}")
            elif schema.get("additionalProperties") is False:
                yield f"{path}.{key}: unexpected field"


def validate_links(games, tools):
    for key in ("id", "slug"):
        if len({game[key] for game in games}) != len(games):
            yield f"games.json: duplicate {key}"
    slugs = {game["slug"] for game in games}
    for index, game in enumerate(games):
        expected = f"https://recompindex.com/games/{game['slug']}/"
        if game["site_url"] != expected:
            yield f"games.json[{index}].site_url: expected {expected}"
    for index, tool in enumerate(tools):
        for slug in tool["games"]:
            if slug not in slugs:
                yield f"tools.json[{index}].games: unknown game slug {slug}"


def main():
    datasets = {}
    errors = []
    for name in ("games", "tools"):
        filename = f"{name}.json"
        try:
            schema = json.loads((DATA / "schema" / f"{name}.schema.json").read_text(encoding="utf-8"))
            datasets[name] = json.loads((DATA / filename).read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            errors.append(str(error))
            continue
        errors.extend(validate(datasets[name], schema, filename))

    if not errors:
        errors.extend(validate_links(datasets["games"], datasets["tools"]))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print("Validated games.json and tools.json.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
