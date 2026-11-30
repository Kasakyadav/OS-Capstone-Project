"""Shared helpers: logging, validation, input parsing, table printing."""
import json
import logging
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_FILE = os.path.join(BASE_DIR, "logs", "activity.log")


class ValidationError(ValueError):
    """Raised when user supplied input is invalid."""


def get_logger():
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    logger = logging.getLogger("os_capstone")
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = logging.FileHandler(LOG_FILE)
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        logger.addHandler(handler)
    return logger


log = get_logger()


def load_json(name):
    path = os.path.join(BASE_DIR, "data", name)
    try:
        with open(path) as f:
            data = json.load(f)
        log.info("Loaded dataset %s", name)
        return data
    except FileNotFoundError:
        log.error("Dataset missing: %s", path)
        raise ValidationError(f"Dataset file not found: {name}")
    except json.JSONDecodeError as e:
        log.error("Bad JSON in %s: %s", name, e)
        raise ValidationError(f"Dataset {name} is not valid JSON: {e}")


def parse_int_list(text, label="values", minimum=None):
    """Parse '1 2 3' or '1,2,3' into a list of ints with validation."""
    try:
        nums = [int(t) for t in text.replace(",", " ").split()]
    except ValueError:
        raise ValidationError(f"{label}: only integers are allowed")
    if not nums:
        raise ValidationError(f"{label}: at least one value is required")
    if minimum is not None and any(n < minimum for n in nums):
        raise ValidationError(f"{label}: values must be >= {minimum}")
    return nums


def ask_int(prompt, minimum=None, maximum=None):
    raw = input(prompt).strip()
    try:
        val = int(raw)
    except ValueError:
        raise ValidationError(f"'{raw}' is not a valid integer")
    if minimum is not None and val < minimum:
        raise ValidationError(f"Value must be >= {minimum}")
    if maximum is not None and val > maximum:
        raise ValidationError(f"Value must be <= {maximum}")
    return val


def print_table(headers, rows, title=None):
    """Print and return a plain text table."""
    rows = [[str(c) for c in r] for r in rows]
    widths = [max([len(str(h))] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    out = []
    if title:
        out.append(f"\n== {title} ==")
    out.append(line)
    out.append("| " + " | ".join(str(h).ljust(w) for h, w in zip(headers, widths)) + " |")
    out.append(line)
    for r in rows:
        out.append("| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |")
    out.append(line)
    text = "\n".join(out)
    print(text)
    return text
