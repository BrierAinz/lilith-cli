"""Read small JSON stores defensively and never replace an unreadable one."""

import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from rich.markup import escape

from .render import console


def _read(path: Path, expected: type):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, expected):
        raise ValueError(f"se esperaba {expected.__name__}")
    return data


def read_store(path: Path, default, *, clean=None):
    try:
        data = _read(path, type(default))
        if clean is None:
            return data
        usable = clean(data)
        if usable != data:
            console.print(
                f"[warning]{escape(path.name)} contiene entradas inválidas. "
                "Repara el archivo antes de guardar.[/]", highlight=False,
            )
        return usable
    except FileNotFoundError:
        return default
    except (ValueError, OSError, RecursionError) as exc:
        console.print(
            f"[warning]No se pudo leer {escape(path.name)} ({escape(str(exc))}). "
            "Repara el archivo antes de guardar.[/]", highlight=False,
        )
        return default


def write_store(path: Path, data, *, clean=None, **options) -> None:
    """Check again even for callers that save without loading first."""
    temp = None
    try:
        try:
            current = _read(path, type(data))
            if clean is not None and clean(current) != current:
                raise ValueError("el archivo contiene entradas inválidas")
        except FileNotFoundError:
            pass
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as f:
            temp = Path(f.name)
            json.dump(data, f, indent=2, ensure_ascii=False, **options)
        temp.replace(path)
    except (ValueError, TypeError, OSError, RecursionError) as exc:
        message = f"No se pudo guardar {path.name} ({exc})"
        console.print(f"[error]{escape(message)}[/]", highlight=False)
        raise OSError(message) from exc
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
