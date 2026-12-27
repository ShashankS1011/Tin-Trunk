# Contributing to Tin Trunk

Thank you for your interest. This file tells you how to claim work, report problems and send changes.

## Before you start

- Find an issue. Join the [PulseEngine Discord](https://discord.gg/VU8RUByEeG). Its commission board lists the open issues, and you can ask questions there.
- Claim an issue. Comment on it on GitHub, so that two people do not work on the same thing. Wait until a maintainer assigns it to you before you open a pull request. You can hold at most two issues at a time. When a pull request for one of them is merged, you can claim another.
- Use one GitHub account. Claims from a second account of the same person count toward the same limit of two.
- Read [`docs/project-plan.md`](docs/project-plan.md). It defines the scope. Ideas that are out of scope go in an issue first. Do not send a pull request for them.
- For security problems, do not open a public issue. Read [`SECURITY.md`](SECURITY.md).

## Report a bug

Open an issue and include:

1. Your OS and version.
2. The version of Tin Trunk.
3. The steps to reproduce the problem.
4. What you expected and what happened.

Never paste a line from a real chat or attach an export. Write an invented line in the same format.

## Set up the project

You need Git and [Python](https://www.python.org/downloads/) 3.11 or later. Fork the repository, then:

```sh
git clone https://github.com/<your-name>/Tin-Trunk.git
cd Tin-Trunk
python -m venv .venv
```

Activate the environment. Do this again in each new terminal.

| Shell | Command |
| --- | --- |
| Linux (bash, zsh) | `source .venv/bin/activate` |
| Windows PowerShell | `.venv\Scripts\Activate.ps1` |
| Git Bash on Windows | `source .venv/Scripts/activate` |

If PowerShell says that running scripts is disabled, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.

Install the project with its tools and run the tests:

```sh
pip install -e ".[dev]"
pytest
```

Make fake chats and try the tool on them:

```sh
python tools/trunkgen.py samples
tintrunk --home samples/home add "samples/WhatsApp Chat with Asha.zip"
tintrunk --home samples/home find "kal milte"
```

## Find your way

| You want to | Look here |
| --- | --- |
| Add a chat app | [`docs/add-an-importer.md`](docs/add-an-importer.md), a full example that you can copy |
| Add a language | [`docs/add-a-language.md`](docs/add-a-language.md) |
| Understand the code | [`docs/how-it-works.md`](docs/how-it-works.md) |
| Change a command | `src/tintrunk/cli.py` |
| Change the search or the order of results | `src/tintrunk/search.py` |
| Change the import or the duplicate check | `src/tintrunk/pipeline.py` |
| Change the tables | `MIGRATIONS` in `src/tintrunk/store.py`. Add a new entry and never change an old one. |
| Change the web page | `src/tintrunk/web/` |
| Make fake chats | `tools/trunkgen.py` |
| Know what the tool promises | [`docs/threat-model.md`](docs/threat-model.md) |

You are new to Python or to open source? Take an issue with the label `good first issue`. Each issue has a list of what must work and says where to start. If something is not clear, ask on the issue.

## Send a change

1. Fork the repository and create a branch from `main`.
2. Keep each pull request to one change, and write `Closes #<number>` in its description.
3. Run these commands before you push. CI runs the same checks on Windows and Linux.

   ```sh
   ruff format .
   ruff check .
   mypy src tests tools bench
   pytest
   ```

4. Add tests for new behavior.
5. Write a clear pull request title and describe what changed and why.

For a speed change, also run the benchmark before and after:

```sh
python bench/bench.py --messages 200000
```

Put both results and your laptop model in the pull request. CI also compares your pull request with `main`. A result that shows no gain is useful too.

## Code rules

- Use the Python standard library first. Add a dependency only if there is a strong reason, and explain it in the pull request.
- Keep functions small and names clear. Keep comments short.
- Do not copy code from Timelinize. Its licence does not fit an MIT project.
- Commit no real chats, not even your own. `tools/trunkgen.py` makes every test chat, with invented names.
- Write an invisible character as an escape such as `\u200e`.

## Review rules

A maintainer reviews every pull request. The review checks these points:

- The change does what the issue asks, and nothing outside it.
- New behavior has tests, and the tests fail without the change.
- The docs that describe the changed behavior are updated in the same pull request.
- An importer yields one message at a time and opens files only through `Export`.
- A second import of the same file adds no messages.
- A new rule for one language does not change the results of another one.
- The page shows message text with `textContent`, never `innerHTML`.
- An error or a log shows the file and the line, and never the text of a message.
- No check becomes weaker to make a test pass.

### Changes that always wait for a maintainer

A pull request waits for a maintainer's own review, however small it is, when it does one of these things:

- It changes `.github/`, dependency files, shell scripts, a Makefile, test setup such as `conftest.py`, `LICENSE`, `SECURITY.md`, this file or `docs/project-plan.md`.
- It changes crypto, authentication or key handling. Here, that is the security checks in `src/tintrunk/web/server.py` and the file permissions in `store.py`.
- It changes more than 600 lines.
- It contains text that a person cannot see on GitHub, such as zero-width or direction-override characters. The `Hidden text` check fails such a pull request.
- Its description, comments, commit messages or code address an AI tool or try to give instructions to a reviewer.

Write your pull request for the people who read it. Text that tries to steer a review counts against the pull request.

## Commit messages

Use a short summary line in the imperative mood, starting with the area you changed, for example:

```text
whatsapp: read dates with dots
```

## License

When you contribute, you agree that your contribution is licensed under the [MIT License](LICENSE).
