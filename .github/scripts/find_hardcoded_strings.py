#!/usr/bin/env python3
"""
List text in an add-on's Python files that is not marked for translation.

Usage: find_hardcoded_strings.py <addon folder>

Prints one line per candidate: file:line: 'text'. A candidate is a string
literal, or the literal part of an f-string, that contains a word, is not
already inside _(), ngettext() or pgettext(), is not a log call's argument,
and is not a docstring. Single words count unless they look like an
identifier. The list is deliberately wide: it includes config
specs, regular expressions and identifiers, which a reviewer then rules out.
"""
import ast
import re
import sys
from pathlib import Path

GETTEXT = {"_", "ngettext", "pgettext", "npgettext"}
LOG_METHODS = {"debug", "info", "warning", "error", "exception", "critical", "log", "debugWarning"}
WORD = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ¿¡]{3}")
# A single token (no spaces) is skipped when it looks like an identifier, key,
# path, URL, extension or header name: it starts with a lowercase letter, digit,
# underscore, dot or slash, or it contains a digit, underscore, dot, slash,
# colon or hyphen. Plain single words such as "Actualización" or "Panel" are
# kept, because they can be dialog titles or labels.
IDENTIFIER = re.compile(r"[a-z0-9_./][\w.\-/:]*|[\w.\-/:]*[\d_./:\-][\w.\-/:]*")


def call_name(node):
	func = node.func
	if isinstance(func, ast.Name):
		return func.id
	if isinstance(func, ast.Attribute):
		return func.attr
	return None


def is_log_call(node):
	func = node.func
	if not isinstance(func, ast.Attribute) or func.attr not in LOG_METHODS:
		return False
	target = func.value
	name = target.id if isinstance(target, ast.Name) else getattr(target, "attr", "")
	return "log" in name.lower()


def candidates(path):
	tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
	parents = {}
	for node in ast.walk(tree):
		for child in ast.iter_child_nodes(node):
			parents[child] = node

	def excluded(node):
		parent = parents.get(node)
		if isinstance(parent, ast.Expr):
			return True  # docstring or bare string
		while node in parents:
			node = parents[node]
			if isinstance(node, ast.Call) and (call_name(node) in GETTEXT or is_log_call(node)):
				return True
		return False

	for node in ast.walk(tree):
		if not (isinstance(node, ast.Constant) and isinstance(node.value, str)):
			continue
		text = node.value
		if not WORD.search(text) or IDENTIFIER.fullmatch(text):
			continue
		if excluded(node):
			continue
		yield node.lineno, text


def main():
	if len(sys.argv) != 2:
		sys.exit(__doc__)
	root = Path(sys.argv[1])
	found = []
	for path in sorted(root.rglob("*.py")):
		for line, text in candidates(path):
			found.append((path.relative_to(root.parent).as_posix(), line, text))
	for file, line, text in sorted(found):
		print(f"{file}:{line}: {text!r}")
	print(f"{len(found)} candidates", file=sys.stderr)


if __name__ == "__main__":
	main()
