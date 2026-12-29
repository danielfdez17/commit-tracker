# Commit tracker

Collect public GitHub activity through the [GitHub CLI](https://cli.github.com/), store snapshots in SQLite, and publish them as a local dashboard, a GitHub Pages site, and a Markdown summary for a profile README.

The live site for this repository is [danielfdez17.github.io/commit-tracker](https://danielfdez17.github.io/commit-tracker/).

## What it tracks

Each collector talks to GitHub through `gh`, prints a short report, and writes a snapshot to `data/tracker.sqlite`.

| Metric | Details |
| --- | --- |
| Contributions | Last-year calendar total and all-time total |
| Streaks | Current streak and longest streak from the contribution calendar |
| Commits | Contribution commits for the last year and all time |
| Weekly commits | Contribution commits grouped by Sunday-start weeks |
| Yearly contributions | Totals for each calendar year |
| Languages | Top languages by byte size in owned, non-fork repositories |
| Public repositories | Count of owned public repositories, split into sources and forks |
| User repositories | Details of each public repository the user owns |
| Pull requests | Pull requests opened by the user |
| Issues | Issues opened by the user |
| Followers | Current follower list, plus who followed and unfollowed since the previous snapshot |
| Following | Accounts and organizations the user follows |
| Organizations | Organizations the user belongs to |
| Starred | Repositories starred by the user |
| Received stars | Stars on the user's own public repositories |

Organization membership for the signed-in account includes private memberships. Queries for another login use the public membership list.

## Requirements

- Python 3 (standard library only)
- Git
- [GitHub CLI](https://cli.github.com/) (`gh`)
- GNU Make, for the Makefile targets

Authenticate once:

```sh
gh auth login
```

## Setup

Clone the repository and initialize the `scripts` submodule. The Makefile uses helpers from that submodule to print banners and status lines.

```sh
git clone https://github.com/danielfdez17/commit-tracker.git
cd commit-tracker
git submodule update --init --recursive
```

If cloning the submodule fails because SSH is unavailable, rewrite GitHub URLs to HTTPS:

```sh
git config --global url."https://github.com/".insteadOf "git@github.com"
```

## Usage

List the Makefile targets:

```sh
make help
```

By default, collectors use the GitHub account signed in to `gh`. To query another login:

```sh
make contributions GH_LOGIN=octocat
python3 -m tracker contributions --login octocat
```

### Collect data

Run a single collector:

```sh
make streak
python3 -m tracker languages
```

Collect the published metrics into the local database:

```sh
make collect-data
```

`collect-data` runs contributions, streaks, languages, commits, pull requests, issues, weekly commits, yearly contributions, public repositories, followers, follower changes, following, and organizations.

The CLI also exposes `starred`, `received-stars`, and `user-repositories`:

```sh
python3 -m tracker starred
python3 -m tracker received-stars
python3 -m tracker user-repositories
```

### Dashboard

After at least one collection, open a local page of the latest stored snapshots:

```sh
make dashboard
python3 -m tracker dashboard --host 127.0.0.1 --port 8765
```

The server prints the URL, for example `http://127.0.0.1:8765`. Stop it with Ctrl+C.

### Publish docs

Collect fresh data and regenerate the GitHub Pages files:

```sh
make update-docs
```

That writes:

- `docs/index.html` — dashboard page
- `docs/style.css` — dashboard styles
- `docs/profile.md` — Markdown summary for a GitHub profile README

Print the profile markdown after regenerating it:

```sh
make profile-readme
```

`docs/profile.md` links to the Pages site at `https://<login>.github.io/commit-tracker/`.

## Automation

`.github/workflows/deploy.yml` deploys `docs/` to GitHub Pages:

- on every push to `main`
- every Sunday at 00:00 UTC
- on manual `workflow_dispatch`

The workflow authenticates `gh` with `GITHUB_TOKEN`, collects data for `GH_LOGIN` (repository variable) or the repository owner, updates the docs site, and deploys the Pages artifact.

## Project layout

```
.
├── tracker/          Python package (`python3 -m tracker`)
├── mk/               Makefile modules
├── docs/             Generated dashboard and profile markdown
├── data/             Local SQLite database (gitignored)
├── scripts/          Shared shell helpers (git submodule)
├── Makefile
└── .github/workflows/deploy.yml
```

`data/` is local history. Commit `docs/` when you want the generated site to change in the repository; the Pages workflow also regenerates those files on deploy.
