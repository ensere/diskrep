# diskrep

diskrep answers a small question: which top-level directories under a given
path are actually eating the space? It walks each child once, adds up file
sizes, and prints the biggest ones. Handy before you start deleting things in
a home directory full of old `.ssh` backups and config tarballs.

## What it does

- Walks only the immediate children of the root you pass in
- Counts regular files; symlinks are skipped so loops do not blow up
- Filters entries below `--min-mb` before sorting
- Keeps at most `--top` rows (default 15)
- Prints JSON with `--json` for piping into other tools
- Skips unreadable directories instead of crashing the run

## Usage

```
python diskrep.py ~/ --top 5 --min-mb 50
```

```
entry       size   files
---------  ------  -----
projects   1.4 GiB   8210
.ssh       212.0 MiB   64
Downloads  150.3 MiB   12
```

JSON output keeps raw byte counts:

```
python diskrep.py /var --top 3 --min-mb 100 --json
```

## Edge cases worth knowing

- Hard links are counted once per path, not once per inode
- Sparse files report apparent size, not blocks on disk
- A root that is a file just reports that one file
- `--top` below 1 or a negative `--min-mb` exits with status 2

## Tests

```
python -m unittest discover -s tests -t .
```
