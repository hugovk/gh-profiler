"""Main CLI entry point for gh-profiler."""

import argparse
import sys
from importlib.metadata import version
from urllib.parse import urlparse

from . import gh_profiler
from .utils import cli_utils
from .utils.profile_data import profile_data as pdata
from .utils.repo_data import repo_data
from .utils.cli_config import cli_config


DESCRIPTION = """\
Examine a GitHub user's profile, to help quickly decide how much to invest in their contributions.

You can target a GitHub username, or a PR/issue number from the repository you're working in.

Usage as a tool:
`$ uvx gh-profiler ehmatthes`
`$ uvx gh-profiler 8`

Usage when installing gh-profiler:
`$ gh-profiler ehmatthes`
`$ python -m gh_profiler ehmatthes`
  `...`

Bulk concise profiling of most recently opened PRs:
`$ gh-profiler <repo-url>  # 10 most recent PRs`
`$ gh-profiler <repo-url> -n 3`
`$ gh-profiler <repo-url> --table-only`

Look back at most recently merged/closed PRs:
`$ gh-profiler <repo-url> --back`
`$ gh-profiler <repo-url> --back -n 20 --table-only`
"""


def _build_parser():
    """Build the argparse parser for gh-profiler."""
    parser = argparse.ArgumentParser(
        prog="gh-profiler",
        description=DESCRIPTION,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("target", nargs="?", help="A GitHub username, or a PR/issue number.")
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s, version {version('gh-profiler')}",
    )
    parser.add_argument("--concise", action="store_true", help="Show concise output; one flag per category.")
    parser.add_argument("-n", "--num-targets", type=int, default=10, help="Preview: How many PRs to review?")
    # parser.add_argument("--issues", action="store_true", help="Profile contributors of issues rather than PRs.")
    parser.add_argument("--back", action="store_true", help="Look back over recently merged and closed PRs.")
    parser.add_argument(
        "--table-only", action="store_true", help="For bulk processing, only show comparison table."
    )
    parser.add_argument(
        "--generate-workflow",
        action="store_true",
        help="Generate a workflow that will automatically run `gh-profiler --concise` for every new PR and issue.",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Verbose output, including explanations for decisions about flags.",
    )
    parser.add_argument("--redact", action="store_true", help="Redact identifying information.")
    parser.add_argument(
        "--benchmark-fetch", action="store_true", help="Benchmark the code that fetches external data."
    )
    return parser


def main(argv=None):
    """Examine a GitHub user's profile, to help quickly decide how much to invest in their contributions."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    target = args.target
    concise = args.concise
    num_targets = args.num_targets
    back = args.back
    table_only = args.table_only
    generate_workflow = args.generate_workflow
    verbose = args.verbose
    redact = args.redact
    benchmark_fetch = args.benchmark_fetch

    _validate_command(target, concise, num_targets, generate_workflow, verbose, redact, benchmark_fetch)

    # Parse CLI options.
    pdata.concise = concise
    pdata.verbose = verbose
    pdata.redact = redact
    pdata.benchmark_fetch = benchmark_fetch
    pdata.generate_workflow = generate_workflow

    # If --generate-workflow was passed, go straight to that work.
    if generate_workflow:
        gh_profiler.main()
        sys.exit()

    # Check if we're processing a repo URL.
    if "github.com" in target:
        cli_config.url = target
        _parse_repo_options(num_targets, back, redact, table_only)
        _parse_repo_info(target)
        gh_profiler.profile_url()

    # If the main argument is an integer, process the PR/issue number.
    # Otherwise, assume it's the username.
    try:
        pr_issue_num = int(target)
    except ValueError:
        # target is a username.
        pdata.username = target
        gh_profiler.main()
    else:
        # Target is a PR or an issue number.
        cli_utils.process_pr_issue_num(pr_issue_num)
        gh_profiler.main()

def _validate_command(target, concise, num_targets, generate_workflow, verbose, redact, benchmark_fetch):
    """Validate arguments that were passed in the CLI call."""

    # If target is not passed, --generate-workflow must be passed.
    if not target and not generate_workflow:
        msg = "You must either include a target, or the --generate-workflow option."
        msg += "\nA target can be a username, or PR/issue number."
        sys.exit(msg)

    # If target is passed, --generate-workflow can not be passed.
    if target and generate_workflow:
        msg = "Please either include a target or --generate-workflow, but not both."
        sys.exit(msg)
    
    # For any bulk request, you can request up to 100 records.
    if num_targets > 100:
        msg = "You can request up to 100 targets. (-n, --num-targets)"
        sys.exit(msg)

def _parse_repo_options(num_targets, back, redact, table_only):
    """Get options relevant to targeting a repo URL."""
    cli_config.num_targets = num_targets
    # cli_config.issues = issues
    cli_config.back = back
    cli_config.redact = redact
    cli_config.table_only = table_only

def _parse_repo_info(target):
    """Parse info about the repo from the target.

    Looking for owner and repo name.
    """
    parsed_url = urlparse(target)
    url_parts = parsed_url.path.split("/")
    repo_data.owner = url_parts[1]
    repo_data.repo_name = url_parts[2]
