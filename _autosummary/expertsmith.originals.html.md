# expertsmith.originals

The files a bundle was read from, brought into its `sources/` folder.

`expertsmith build` reads files where they are and records, per source, the name and the
hash of its file. [`gather()`](#expertsmith.originals.gather) finds those files again by name and hash, so what it
brings in is what was read, and puts each under `sources/<book>/` as a copy, a link, or
the file itself, moved.

A move may leave the only copy in the bundle, so losing a file is the error everything here
avoids: a file is made only where there is none, in a folder of the bundle’s own; the
original gives way to a link in one rename, once its copy is on the disk and has the right
hash, and only if it is still as it was read; and a run that stopped leaves every file
readable where it was, for the next run to go on from. (Killed in the middle of a copy, it
also leaves that part of a copy, which nothing uses.)

### Functions

| [`carried`](#expertsmith.originals.carried)(root, manifest)                        | `(files, unnamed)`: the files under the bundle's `sources/`, and those of them that no source of `manifest` names.   |
|-------------------------------------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------|
| [`forget`](#expertsmith.originals.forget)(root, manifest)                         | Drop every `original` when there is no `sources/` folder; whether there was any.                                     |
| [`gather`](#expertsmith.originals.gather)(root, manifest, folders, \*, how, save) | Bring the file of every source of `manifest` into `root`; returns notes for the user.                                |

### expertsmith.originals.carried(root, manifest)

`(files, unnamed)`: the files under the bundle’s `sources/`, and those of them that no
source of `manifest` names. Not the links, nor what a system hides there.

* **Return type:**
  [`tuple`](https://docs.python.org/3/builtins/stdtypes.html#tuple)

### expertsmith.originals.forget(root, manifest)

Drop every `original` when there is no `sources/` folder; whether there was any.

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### expertsmith.originals.gather(root, manifest, folders, `*`, how, save)

Bring the file of every source of `manifest` into `root`; returns notes for the user.

Each source gets `original`: the `path` of its file in the bundle, whether it is a
`link`, and whether it was `moved` there, so that no other copy may exist. `also` are
the paths of files moved there for it before and edited since, which stay. `how` is one of:

- `copy`;
- `link`: to the file where it is;
- `move`: the file comes here and leaves a link in its place, so that `parts.json`
  stays true and an expert that shares the chapter still finds it. A chapter this
  expert only shares (its `role` is `ref`) is linked: it is its own expert’s to
  move. So is a file that is a link already, as one moved into another bundle is.

A file the bundle holds already stays as it is. `save()` writes `manifest`: it is called
after each file, and before a moved one gives way, so what is on the disk always says
what the bundle holds.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)
