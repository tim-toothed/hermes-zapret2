from pathlib import Path

from .zapret2_manager import configure_parser, run_command


def register(ctx):
    root = Path(__file__).parent
    ctx.register_skill(
        "zapret2-operations",
        root / "skills" / "zapret2-operations" / "SKILL.md",
    )
    ctx.register_cli_command(
        "zapret2",
        "Install, update, inspect and roll back zapret2",
        configure_parser,
        run_command,
    )
