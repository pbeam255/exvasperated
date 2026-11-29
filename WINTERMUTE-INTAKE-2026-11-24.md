# Files moved to wintermute

The intake move began on 2026-11-24. Notes beside the original files record each batch verified at the destination.

Archive directory `patrick@wintermute:/home/patrick/intake/projects/exvasperated/`.

To copy archived files back without overwriting local copies, run this in the original directory.

```sh
rsync -rtHpSX -M--fake-super -s --ignore-existing patrick@wintermute:/home/patrick/intake/projects/exvasperated/ ./
```
