"""Read the local price sheet for explicit updates of existing SQLite catalogues."""
from collections import Counter
from pathlib import Path
import re

PRICE_FILE = Path(__file__).resolve().parents[1] / '.price.txt'


def _match_key(name):
    value = name.strip().casefold().replace('ё', 'е')
    value = re.sub(r'^кулон\s+', '', value)
    return re.sub(r'[«»"\s]+', '', value)


def read_price_rows(path=PRICE_FILE):
    rows = []
    malformed = []
    for number, raw in enumerate(Path(path).read_text(encoding='utf-8').splitlines(), 1):
        if not raw.strip():
            continue
        parts = raw.rsplit('|', 1)
        if len(parts) != 2 or not parts[1].strip().isdigit() or not parts[0].strip():
            malformed.append((number, raw))
            continue
        rows.append((number, parts[0].strip(), int(parts[1].strip())))
    duplicates = {name for name, count in Counter(_match_key(name) for _, name, _ in rows).items() if count > 1}
    return rows, malformed, duplicates


def reconcile_prices(products):
    """Apply unique name matches and report rows requiring review."""
    rows, malformed, duplicates = read_price_rows()
    applied, unmatched, ambiguous = [], [], []
    for line, name, price in rows:
        candidates = [product for product in products if _match_key(product.name) == _match_key(name)]
        if _match_key(name) in duplicates or len(candidates) > 1:
            ambiguous.append((line, name, price, len(candidates)))
        elif len(candidates) == 1:
            candidates[0].price = price
            applied.append((line, name, price, candidates[0].slug))
        else:
            unmatched.append((line, name, price))
    return applied, unmatched, ambiguous, malformed
