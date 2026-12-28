# CSV Analysis Tools

Existing Streamlit CSV analysis and visualization tool. Run the original app directly with `pip install -r requirements.txt` and `streamlit run main.py`.

## Packaged distribution and automatic updates

Requires Python 3.12 (with pip/venv) and Internet access for dependencies. Download the versioned ZIP from GitHub Releases, extract it, and run `python launcher.py`. The first run installs an isolated virtual environment, runs the original app's tests, and launches Streamlit locally. No API keys or user files are packaged; configure API credentials in the UI as before.

On later starts the launcher checks the latest stable GitHub release. A newer release is downloaded, SHA-256-checked against GitHub asset metadata, checked for exact archive contents and version, installed into a new isolated directory, and tested before the active pointer is atomically changed. Network or validation failures retain the previous installed version. This is a Python source ZIP distribution, not a native executable or OS installer; digest checking is not code signing.

- `python launcher.py --no-update`: run without checking for updates.
- `python launcher.py --install-only`: install/check without opening Streamlit.
- `python launcher.py --rollback --no-update`: activate the previous successful installation.
- `python launcher.py --home /path/to/app-data`: customize install location.

Keep the extracted launcher as the entry point. Do not start multiple installers against the same install directory simultaneously. The release assets contain application sources and pinned direct dependencies; dependency resolution still uses pip and requires access to its package index.

## Maintainer workflow

Run `python -m unittest -v test_app test_release`, then `python build_release.py` to produce a ZIP/checksum. Increment VERSION for each stable release. GitHub Actions tests on branch pushes and PRs, then publishes new versions from main only after passing tests. Existing releases are not replaced. A manually published release must use the same asset naming scheme and GitHub-provided digest. The current launcher protocol must remain backward compatible or be distributed as a new bootstrap.

The release smoke job exercises the real published v1.0.0 package as a bootstrap, installs it into an isolated directory, downloads the newer stable release through the launcher, checks the active version, and rolls back. v1.0.1 is a release-engineering validation increment; it does not change the app's business features.
