#!/usr/bin/env python3

import json
import argparse
import sys
import re
from itertools import product

PLACEHOLDER_TO_KEY = {
    "word": "words", "words": "words",
    "year": "years", "years": "years",
    "number": "numbers", "numbers": "numbers",
    "special": "specials", "specials": "specials",
    "month": "months", "months": "months",
    "season": "seasons", "seasons": "seasons",
}


def load_config(config_path):
    try:
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f"[ERROR] Config file not found: {config_path}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"[ERROR] Invalid JSON: {e}")
        sys.exit(1)
    if "patterns" not in config:
        print("[ERROR] Config must contain a 'patterns' key.")
        sys.exit(1)
    return config


def resolve_key(placeholder, config):
    if placeholder in PLACEHOLDER_TO_KEY:
        return PLACEHOLDER_TO_KEY[placeholder]
    if placeholder in config:
        return placeholder
    if placeholder + "s" in config:
        return placeholder + "s"
    return placeholder


def generate_wordlist(config):
    results = []
    for pattern in config["patterns"]:
        placeholders = re.findall(r"\{(\w+)\}", pattern)
        if not placeholders:
            results.append(pattern)
            continue
        value_lists = []
        skip = False
        for ph in placeholders:
            values = config.get(resolve_key(ph, config), [])
            if not values:
                skip = True
                break
            value_lists.append(values)
        if skip:
            continue
        for combo in product(*value_lists):
            word = pattern
            for ph, val in zip(placeholders, combo):
                word = word.replace("{" + ph + "}", val, 1)
            results.append(word)
    return results


def main():
    parser = argparse.ArgumentParser(description="Wordlist Generator")
    parser.add_argument("-c", "--config", required=True)
    parser.add_argument("-o", "--output", default="wordlist.txt")
    parser.add_argument("--min-length", type=int, default=0)
    parser.add_argument("--max-length", type=int, default=0)
    parser.add_argument("-e", "--exclude", action="append", default=[])
    parser.add_argument("--exclude-file", type=str, default=None)
    parser.add_argument("--dedupe", action="store_true")
    parser.add_argument("--sort", action="store_true")
    parser.add_argument("--stats", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config)
    wordlist = generate_wordlist(config)
    total_generated = len(wordlist)

    if args.min_length > 0 or args.max_length > 0:
        before = len(wordlist)
        min_l = args.min_length if args.min_length > 0 else 0
        max_l = args.max_length if args.max_length > 0 else float("inf")
        wordlist = [w for w in wordlist if min_l <= len(w) <= max_l]
        print(f"[+] Length filter: removed {before - len(wordlist)} entries (min={min_l}, max={max_l if max_l != float('inf') else 'none'})")

    exclude_patterns = []
    for raw in args.exclude:
        for part in raw.split("||"):
            part = part.strip()
            if part:
                exclude_patterns.append(part)
    if args.exclude_file:
        try:
            with open(args.exclude_file, "r", encoding="utf-8") as ef:
                for line in ef:
                    line = line.strip()
                    if line and not line.startswith("#"):
                        exclude_patterns.append(line)
        except FileNotFoundError:
            print(f"[ERROR] Exclude file not found: {args.exclude_file}")
            sys.exit(1)

    if exclude_patterns:
        compiled = []
        for p in exclude_patterns:
            try:
                compiled.append(re.compile(p))
            except re.error as e:
                print(f"[ERROR] Invalid regex '{p}': {e}")
                sys.exit(1)
        before = len(wordlist)
        wordlist = [w for w in wordlist if not any(rx.search(w) for rx in compiled)]
        print(f"[+] Exclude filter: removed {before - len(wordlist)} entries ({len(exclude_patterns)} pattern(s))")

    if args.dedupe:
        seen = set()
        unique = []
        for w in wordlist:
            if w not in seen:
                seen.add(w)
                unique.append(w)
        wordlist = unique

    if args.sort:
        wordlist.sort()

    with open(args.output, "w", encoding="utf-8") as f:
        for word in wordlist:
            f.write(word + "\n")

    print(f"[+] Generated {total_generated} candidates")
    if args.dedupe:
        print(f"[+] After dedup: {len(wordlist)} unique entries")
    print(f"[+] Saved to: {args.output}")

    if args.stats:
        print(f"\n--- Stats ---")
        print(f"  Patterns: {len(config['patterns'])}")
        for key, values in config.items():
            if key != "patterns" and isinstance(values, list):
                print(f"  {key}: {len(values)} entries")
        lengths = [len(w) for w in wordlist]
        if lengths:
            print(f"  Min length: {min(lengths)}")
            print(f"  Max length: {max(lengths)}")
            print(f"  Avg length: {sum(lengths) / len(lengths):.1f}")


if __name__ == "__main__":
    main()