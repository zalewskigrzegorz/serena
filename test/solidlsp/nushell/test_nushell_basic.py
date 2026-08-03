"""
Basic integration tests for the Nushell language server (`nu --lsp`).

These validate document symbols, go-to-definition (within-file and cross-file)
and find-references using the Nushell test repository.
"""

import os

import pytest

from solidlsp import SolidLanguageServer
from solidlsp.ls_config import LanguageServerId
from test.conftest import find_identifier_pos, get_repo_path, language_server_tests_enabled

pytestmark = [
    pytest.mark.nushell,
    pytest.mark.skipif(
        not language_server_tests_enabled(LanguageServerId.NUSHELL),
        reason="Nushell tests are disabled (`nu` not available on PATH)",
    ),
]

_MAIN = "main.nu"
_MATH = os.path.join("helpers", "math.nu")


def _symbol_names(language_server: SolidLanguageServer, relative_path: str) -> list[str]:
    doc_symbols = language_server.request_document_symbols(relative_path)
    return [s.get("name") for s in doc_symbols.iter_symbols() if s.get("name")]


class TestNushellLanguageServer:
    @pytest.mark.parametrize("language_server", [LanguageServerId.NUSHELL], indirect=True)
    def test_ls_is_running(self, language_server: SolidLanguageServer) -> None:
        assert language_server.is_running()

    @pytest.mark.parametrize("language_server", [LanguageServerId.NUSHELL], indirect=True)
    def test_document_symbols_main(self, language_server: SolidLanguageServer) -> None:
        names = _symbol_names(language_server, _MAIN)
        assert "total" in names, f"'total' not found in {names}"
        assert "main" in names, f"'main' not found in {names}"

    @pytest.mark.parametrize("language_server", [LanguageServerId.NUSHELL], indirect=True)
    def test_document_symbols_math(self, language_server: SolidLanguageServer) -> None:
        names = _symbol_names(language_server, _MATH)
        for expected in ("add", "subtract", "multiply"):
            assert expected in names, f"'{expected}' not found in {names}"

    @pytest.mark.parametrize("language_server", [LanguageServerId.NUSHELL], indirect=True)
    def test_definition_within_file(self, language_server: SolidLanguageServer) -> None:
        # `total` is defined in main.nu and called inside `main`; the call should
        # resolve back to its definition in the same file.
        pos = find_identifier_pos(get_repo_path(LanguageServerId.NUSHELL) / _MAIN, "total", occurrence_index=1)
        assert pos is not None, "could not locate the `total` call site in main.nu"
        line, char = pos
        definitions = language_server.request_definition(_MAIN, line, char)
        assert definitions, f"expected a definition for `total`, got {definitions}"
        assert any(d["uri"].endswith("main.nu") for d in definitions), f"`total` definition not in main.nu: {definitions}"

    @pytest.mark.parametrize("language_server", [LanguageServerId.NUSHELL], indirect=True)
    def test_definition_across_files(self, language_server: SolidLanguageServer) -> None:
        # `add` is defined in lib/math.nu and called in main.nu; the call should
        # resolve across files to the definition in lib/math.nu. We target the call
        # in the body of `main` (occurrence 1); nushell's LSP does not currently
        # resolve go-to-definition from inside a closure block (occurrence 0), even
        # though find-references still reports that call site.
        pos = find_identifier_pos(get_repo_path(LanguageServerId.NUSHELL) / _MAIN, "add", occurrence_index=1)
        assert pos is not None, "could not locate an `add` call site in main.nu"
        line, char = pos
        definitions = language_server.request_definition(_MAIN, line, char)
        assert definitions, f"expected a definition for `add`, got {definitions}"
        assert any(d["uri"].endswith("math.nu") for d in definitions), f"`add` definition not in lib/math.nu: {definitions}"

    @pytest.mark.parametrize("language_server", [LanguageServerId.NUSHELL], indirect=True)
    def test_references_cross_file(self, language_server: SolidLanguageServer) -> None:
        # `add` is defined in lib/math.nu; references must include the call sites in main.nu.
        pos = find_identifier_pos(get_repo_path(LanguageServerId.NUSHELL) / _MATH, "add", occurrence_index=0)
        assert pos is not None, "could not locate the `add` definition in lib/math.nu"
        line, char = pos
        references = language_server.request_references(_MATH, line, char)
        assert references, f"expected references for `add`, got {references}"
        uris = [r["uri"] for r in references]
        assert any(u.endswith("main.nu") for u in uris), f"no cross-file reference to `add` from main.nu: {uris}"
