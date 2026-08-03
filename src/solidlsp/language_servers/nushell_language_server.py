"""
Provides Nushell specific instantiation of the LanguageServer class.

Nushell ships its language server inside the main ``nu`` binary; it is started
with ``nu --lsp`` over stdio. No separate installation or download is required
beyond having ``nu`` available on PATH.
"""

import logging
import shutil

from solidlsp.ls import SolidLanguageServer
from solidlsp.ls_config import LanguageServerConfig
from solidlsp.lsp_protocol_handler.server import ProcessLaunchInfo
from solidlsp.settings import SolidLSPSettings

log = logging.getLogger(__name__)


class NushellLanguageServer(SolidLanguageServer):
    """
    Provides Nushell specific instantiation of the LanguageServer class.

    The Nushell language server is built into the ``nu`` binary and launched via
    ``nu --lsp`` (stdio). It supports document symbols, goto-definition and
    find-references for custom commands (``def``), aliases, modules and variables.
    """

    def __init__(self, config: LanguageServerConfig, repository_root_path: str, solidlsp_settings: SolidLSPSettings):
        nu_path = self._find_nu()
        super().__init__(
            config,
            repository_root_path,
            ProcessLaunchInfo(cmd=[nu_path, "--lsp"], cwd=repository_root_path),
            "nushell",
            solidlsp_settings,
        )

    @staticmethod
    def _find_nu() -> str:
        """
        Find the ``nu`` executable on PATH.

        :return: path to the ``nu`` executable
        :raises RuntimeError: if ``nu`` is not found
        """
        path = shutil.which("nu")
        if path is None:
            raise RuntimeError(
                "Nushell (`nu`) is not installed or not in PATH.\n"
                "The Nushell language server is built into the `nu` binary and is launched via `nu --lsp`.\n"
                "Install nushell from https://www.nushell.sh/book/installation.html "
                "and make sure the `nu` binary is available on your PATH."
            )
        return path

    def _create_base_initialize_params(self) -> dict:
        """
        Return the language-specific initialize params for the Nushell language server.
        """
        return {
            "capabilities": {
                "textDocument": {
                    "synchronization": {"didSave": True, "dynamicRegistration": True},
                    "definition": {"dynamicRegistration": True, "linkSupport": True},
                    "references": {"dynamicRegistration": True},
                    "documentSymbol": {
                        "dynamicRegistration": True,
                        "hierarchicalDocumentSymbolSupport": True,
                        "symbolKind": {"valueSet": list(range(1, 27))},
                    },
                    "completion": {"dynamicRegistration": True},
                    "hover": {"dynamicRegistration": True, "contentFormat": ["markdown", "plaintext"]},
                },
                "workspace": {"workspaceFolders": True},
            },
        }

    def _start_server(self) -> None:
        """Start the Nushell language server process."""

        def register_capability_handler(_params: dict) -> None:
            return

        def window_log_message(msg: dict) -> None:
            log.info(f"LSP: window/logMessage: {msg}")

        def do_nothing(_params: dict) -> None:
            return

        self.server.on_request("client/registerCapability", register_capability_handler)
        self.server.on_notification("window/logMessage", window_log_message)
        self.server.on_notification("$/progress", do_nothing)
        self.server.on_notification("textDocument/publishDiagnostics", do_nothing)

        log.info("Starting Nushell language server (nu --lsp) process")
        self.server.start()
        initialize_params = self._create_initialize_params()

        log.info("Sending initialize request from LSP client to LSP server and awaiting response")
        init_response = self.server.send.initialize(initialize_params)

        capabilities = init_response["capabilities"]
        log.info(f"Nushell language server capabilities: {list(capabilities.keys())}")
        assert "textDocumentSync" in capabilities, "textDocumentSync capability missing"

        self.server.notify.initialized({})
