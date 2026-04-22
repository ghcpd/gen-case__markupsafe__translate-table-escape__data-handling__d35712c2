import argparse
import subprocess
import sys
import time

# Benchmark scenarios: (name, setup_expression)
SCENARIOS = [
    ("short escape", '"<strong>Hello, World!</strong>"'),
    ("long escape", '"Hello, World!" * 1000'),
    ("short plain", '"Hello, World!"'),
    ("long plain", '"Hello, World!" * 1000'),
    ("long suffix", '"<strong>Hello, World!</strong>" + "x" * 100_000'),
    ("attr escape", '"a=\\"1\\" b=\\'2\\' c=<3> d=&4"'),
    ("mixed unicode", '"<em>\\u3053\\u3093\\u306b\\u3061\\u306f</em> & \\U0001f363"'),
]

# Available escape implementations to benchmark.
IMPLEMENTATIONS = ("native", "speedups")


def _run_pyperf_bench(name: str, setup: str, stmt: str) -> None:
    """Run a single pyperf timeit benchmark in a subprocess."""
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pyperf",
            "timeit",
            "--name",
            name,
            "-s",
            setup,
            stmt,
        ]
    )


def run_escape_benchmarks(
    scenarios: list[tuple[str, str]] | None = None,
    implementations: tuple[str, ...] | None = None,
) -> None:
    """Run escape benchmarks for all combinations of scenarios and
    implementations.

    :param scenarios: List of (name, expression) tuples. Defaults to
        :data:`SCENARIOS`.
    :param implementations: Tuple of module suffixes to benchmark.
        Defaults to :data:`IMPLEMENTATIONS`.
    """
    if scenarios is None:
        scenarios = SCENARIOS
    if implementations is None:
        implementations = IMPLEMENTATIONS

    for name, s in scenarios:
        for mod in implementations:
            setup = (
                "import markupsafe\n"
                f"from markupsafe._{mod} import _escape_inner\n"
                "markupsafe._escape_inner = _escape_inner\n"
                "from markupsafe import escape\n"
                f"s = {s}"
            )
            _run_pyperf_bench(f"{name} {mod}", setup, "escape(s)")


def run_translate_comparison() -> None:
    """Benchmark translate-table vs chained-replace escape strategies.

    The translate-table approach uses :meth:`str.translate` with a
    pre-built mapping, which avoids creating intermediate string objects
    for each replacement step.
    """
    replace_impl = (
        "def escape_replace(s):\n"
        "    return (s.replace('&', '&amp;')"
        ".replace('>', '&gt;')"
        ".replace('<', '&lt;')"
        ".replace(\"'\", '&#39;')"
        '.replace(\'"\', \'&#34;\'))\n'
    )
    translate_impl = (
        "from markupsafe._native import _ESCAPE_TABLE\n"
        "def escape_translate(s):\n"
        "    return s.translate(_ESCAPE_TABLE)\n"
    )
    test_strings = [
        ("short html", '"<strong>Hello!</strong>"'),
        ("long html", '"<div>" + "text & more <b>bold</b> " * 500 + "</div>"'),
        ("no escapes", '"Hello World " * 1000'),
    ]

    for label, expr in test_strings:
        # Replace strategy
        setup = f"{replace_impl}s = {expr}"
        _run_pyperf_bench(f"{label} replace", setup, "escape_replace(s)")

        # Translate strategy
        setup = f"{translate_impl}s = {expr}"
        _run_pyperf_bench(f"{label} translate", setup, "escape_translate(s)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run MarkupSafe escape benchmarks."
    )
    parser.add_argument(
        "--mode",
        choices=["standard", "compare", "all"],
        default="all",
        help=(
            "Benchmark mode: 'standard' runs escape benchmarks across "
            "implementations, 'compare' compares translate vs replace "
            "strategies, 'all' runs both (default)."
        ),
    )
    parser.add_argument(
        "--native-only",
        action="store_true",
        help="Only benchmark the native (pure Python) implementation.",
    )
    args = parser.parse_args()

    impls = ("native",) if args.native_only else IMPLEMENTATIONS

    if args.mode in ("standard", "all"):
        run_escape_benchmarks(implementations=impls)

    if args.mode in ("compare", "all"):
        run_translate_comparison()


if __name__ == "__main__":
    main()
