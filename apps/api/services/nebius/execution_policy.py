"""Explicit execution-mode selection for untrusted repository code."""
import os


def choose_execution_mode(docker_available: bool, environ=None) -> str:
    env = environ if environ is not None else os.environ
    if env.get("USE_DOCKER_SANDBOX", "false").lower() == "true":
        if not docker_available:
            raise RuntimeError("Docker sandbox requested but Docker is unavailable")
        return "docker"
    if env.get("REPOMEDIC_ALLOW_NATIVE_DEMO") == "1":
        return "native_demo"
    raise RuntimeError("Refusing native execution of repository commands; configure Docker sandbox")
