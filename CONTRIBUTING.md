# Contributing

Open an issue with the **Add a game or port** template. Include the game's name and original platform, the project's name and upstream repository, and the latest release tag, date, and official release page if available. If the project has no release, say how it is available from source.

Include the port type, supported platforms, status, and whether it needs files from a copy you own. Link to the project's documentation so reviewers can verify those details.

Link only to upstream source code or official project pages, including release notes. Do not link directly to ROMs, ISOs, game assets, commercial game builds, or download mirrors.

If you also submit a data change, edit the appropriate JSON in `data/`, regenerate the README with `python3 scripts/build_readme.py`, and run `python3 scripts/validate.py`. The scripts require Python 3.11 or newer.

The scripts are licensed under the [MIT License](LICENSE). The data in `data/` is licensed under [CC BY 4.0](LICENSE-DATA).
