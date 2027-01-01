# KlasCS update channel

[![Verify manifest](https://github.com/ygtkms/klascs-update/actions/workflows/verify-manifest.yml/badge.svg)](https://github.com/ygtkms/klascs-update/actions/workflows/verify-manifest.yml)

This repo is where the KlasCS Counter-Strike 1.6 launcher gets its updates. On every start the launcher downloads `manifest.json`, compares each listed file with the copy on the player's disk and fetches any file whose size or MD5 differs.

## Layout

| Path | What it is |
|---|---|
| `manifest.json` | Release version, base download URL and one entry per file |
| `version.txt` | The same version string, for quick checks |
| `files/` | The files players download, laid out the way they sit in the game folder |
| `branding/` | Logo images |
| `tools/verify_manifest.py` | Release check, see below |

A manifest entry looks like this. `filename` is relative to `files/` and uses forward slashes. The launcher appends it to `hostname` to build the download URL.

```json
{
  "version": "1.0.15",
  "hostname": "https://raw.githubusercontent.com/ygtkms/klascs-update/main/files/",
  "files": [
    { "filename": "cstrike/cl_dlls/client_mini.dll", "size": 123456, "hash": "<md5 hex>" }
  ]
}
```

## Making a release

Copy the new files into `files/`, then rebuild the manifest with the next version number:

```sh
python tools/make_manifest.py 1.0.16
python tools/verify_manifest.py
```

`make_manifest.py` lists every file under `files/` with its size and MD5, keeps the current `hostname` and writes the version into both `manifest.json` and `version.txt`. To fix a stale entry without bumping the version, use `python tools/make_manifest.py --same-version`.

## Checking a release

A stale hash makes every player download the same file on each start. A missing file breaks the install. Run the check before pushing a new version:

```sh
python tools/verify_manifest.py
```

It fails if:

- a listed file is missing, or its size or MD5 doesn't match
- a file sits in `files/` but isn't in the manifest
- a filename could write outside the game folder (`..`, absolute paths, backslashes)
- two entries differ only by letter case, which is the same file on Windows
- `version.txt` and the manifest disagree, or `hostname` isn't an https URL ending in `/`

GitHub Actions runs the same check and its unit tests on every push and pull request. It also runs `make_manifest.py --same-version` and fails if that would change `manifest.json`, so a hand edit that breaks the sort order or the layout is caught before players download it. It needs only the Python standard library.
