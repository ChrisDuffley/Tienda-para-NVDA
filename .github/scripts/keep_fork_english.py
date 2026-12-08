"""Stop the add-on's resource updater from replacing this fork's English.

On every NVDA start the add-on downloads upstream's translations and
documentation and copies them over the installed ones. Upstream ships its
own English files, so they would replace this fork's English translation.

This script patches an upstream checkout before it is built:

1. actualizadorRecursos.py: _copiarRecursos ignores the idiomas_excluidos
   option when no other language filter is set, so make it skip excluded
   languages itself.
2. __init__.py: pass idiomas_excluidos=["en"] to ActualizadorRecursos.

Every other language still updates. If upstream changes either spot so the
patch no longer applies, the script exits with an error instead of building
an add-on that would lose its English translation.

Usage: python3 -I keep_fork_english.py upstream/addon/globalPlugins/TiendaNVDA
"""

import os
import re
import sys


def fail(message: str) -> None:
	sys.exit(f"keep_fork_english: {message}")


def patch_updater(path: str) -> None:
	with open(path, encoding="utf-8") as f:
		text = f.read()
	if 'codigo_idioma in (self._config["idiomas_excluidos"]' in text:
		print(f"{path}: exclusion check already present.")
		return
	anchor = re.compile(
		r"(?P<indent>[ \t]*)if filtro_idiomas and codigo_idioma not in filtro_idiomas:\n"
		r"(?P<body>(?P=indent)[ \t]+)continue\n"
	)
	matches = list(anchor.finditer(text))
	if len(matches) != 1:
		fail(f"{path}: expected one language filter check in _copiarRecursos, found {len(matches)}.")
	m = matches[0]
	addition = (
		f'{m.group("indent")}if codigo_idioma in (self._config["idiomas_excluidos"] or ()):\n'
		f'{m.group("body")}continue\n'
	)
	text = text[:m.end()] + addition + text[m.end():]
	with open(path, "w", encoding="utf-8") as f:
		f.write(text)
	print(f"{path}: _copiarRecursos now skips excluded languages.")


def patch_plugin(path: str) -> None:
	with open(path, encoding="utf-8") as f:
		text = f.read()
	call = re.compile(r'ActualizadorRecursos\(\s*"hxebolax",\s*"Tienda-para-NVDA",(?P<indent>\s*)')
	matches = list(call.finditer(text))
	if len(matches) != 1:
		fail(f"{path}: expected one ActualizadorRecursos(\"hxebolax\", \"Tienda-para-NVDA\", ...) call, found {len(matches)}.")
	m = matches[0]
	close = text.find(")", m.end())
	if text.startswith('idiomas_excluidos=["en"],', m.end()):
		print(f"{path}: English exclusion already present.")
		return
	if "idiomas_excluidos" in text[m.end():close]:
		fail(f"{path}: upstream now sets idiomas_excluidos itself; check it and update this script.")
	indent = m.group("indent")
	text = text[:m.end()] + 'idiomas_excluidos=["en"],' + indent + text[m.end():]
	with open(path, "w", encoding="utf-8") as f:
		f.write(text)
	print(f"{path}: resource updater no longer installs English.")


def main() -> None:
	if len(sys.argv) != 2:
		fail("usage: keep_fork_english.py <path to globalPlugins/TiendaNVDA>")
	folder = sys.argv[1]
	patch_updater(os.path.join(folder, "actualizadorRecursos.py"))
	patch_plugin(os.path.join(folder, "__init__.py"))


if __name__ == "__main__":
	main()
