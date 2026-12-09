# log2com: write a new Gaussian command file from the last geometry in a predecessor .log file

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25025174.svg)](https://doi.org/10.5281/zenodo.25025174)

Your Gaussian optimization ran out of time, or finished and you now want a
frequency or higher-level job from the final structure. **log2com** copies the
last geometry from the `.log` file into a new `.com` input file, using your
previous input as a template, so you don't have to copy coordinates by hand.

If log2com saves you time, **please consider citing it** in your publications
(see [How to cite](#how-to-cite)). It helps me keep these tools free and maintained.

It comes in two versions that do exactly the same thing. Use whichever you prefer:

| Version | File | Needs |
|---|---|---|
| Python | `log2com.py` | Python 3.6 or newer (no extra packages) |
| Perl | `log2com.pl` | Perl 5 (already installed on macOS and most Linux systems) |

## Download

- **Download log2com (zip):** https://github.com/arnabdaschem/gaussian-log2com/releases/latest/download/log2com.zip
- Or visit the tools page on [arnabdas.net](https://arnabdas.net)

Unzip it and put `log2com.py` or `log2com.pl` in the folder where you run your jobs
(or anywhere on your `PATH`).

## Usage

```
python3 log2com.py old.log template.com new.com
perl    log2com.pl old.log template.com new.com
```

- `old.log` is the Gaussian output to take the geometry from.
- `template.com` is a Gaussian input to copy everything else from. Usually this
  is your previous input, for example a `geom=check` job.
- `new.com` is the new input file to write.

The script:

1. takes the **last** `Input orientation:` geometry in `old.log` (or the last
   `Standard orientation:` if there is none, for example with Z-matrix input),
2. puts it right after the charge/multiplicity line (`0 1` or `0,1`) of the
   template, replacing any coordinates already there,
3. removes `geom=check` or `geom=(check,newredundant)` from the route, and
4. keeps everything else unchanged: `%chk`, `%mem`, the route, the title,
   ModRedundant lines, basis set sections, and so on.

**Placeholder option:** if you prefer, put a line containing only `GEOMETRY`
in the template where the coordinates should go. The script then replaces
just that line and changes nothing else.

## Example

The `examples` folder contains a shortened water optimization log, a template
and the resulting input:

```
cd examples
python3 ../log2com.py water_opt.log water_template.com water_new.com
```

Output on screen:

```
Removed geom=check from the route
Note: water_new.com uses %chk=water.chk (same as the template). Change it if you want to keep the old checkpoint file unchanged.
Wrote water_new.com with 3 atoms from the last geometry in water_opt.log
```

`water_template.com` (input):

```
%chk=water.chk
%mem=2GB
%nprocshared=4
# opt freq b3lyp/6-31g(d) geom=check guess=read

Water: continue from the last geometry

0 1

```

`water_new.com` (output):

```
%chk=water.chk
%mem=2GB
%nprocshared=4
# opt freq b3lyp/6-31g(d) guess=read

Water: continue from the last geometry

0 1
O       0.00000000     0.00000000     0.11730000
H       0.00000000     0.75720000    -0.46920000
H       0.00000000    -0.75720000    -0.46920000

```

## Good to know

- **Check the new file before you submit it.** In particular, decide whether
  the new job should keep using the same `%chk` file.
- If the job stopped while Gaussian was writing the last geometry, the script
  stops with a message instead of writing an incomplete structure.
- Ghost (Bq) atoms are not supported. The script stops and asks you to write
  that input by hand.
- If the template has several jobs (`--Link1--`), only the first one gets
  the new geometry.
- Tested with Gaussian 09 output files. Gaussian 16 prints geometries in the same format.
- Run `python3 log2com.py -h` or `perl log2com.pl --help` to see the usage line.

## How to cite

If log2com helps your research, please consider citing it. Thank you! Click **"Cite this repository"**
on the right side of the GitHub page for a ready-made reference, or use:

> Das, A. (2026). *log2com: write a new Gaussian command file from the last geometry in a predecessor .log file* (Version 1.0.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25025174

BibTeX:

```bibtex
@software{das_log2com,
  author    = {Das, Arnab},
  title     = {{log2com: write a new Gaussian command file from the last geometry in a predecessor .log file}},
  year      = {2026},
  version   = {1.0.0},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25025174},
  url       = {https://doi.org/10.5281/zenodo.25025174}
}
```

This DOI always points to the newest version of log2com.

## Related tools

- [cclib](https://cclib.github.io/) and [GaussSum](https://gausssum.sourceforge.net/) are larger packages for reading Gaussian and other quantum-chemistry output.
- [Gaussian Output Tools](https://gaussot.sourceforge.net/) is a set of Perl scripts for extracting data from Gaussian 03 output.

## License and author

MIT License (see [LICENSE](LICENSE)). Free to use, modify and share, as long as the copyright notice is kept.

Written by **Arnab Das**, Department of Chemistry, University of Massachusetts Amherst · [arnabdas.net](https://arnabdas.net)

Developed with the help of AI coding assistance; tested by the author.

*Gaussian is a registered trademark of Gaussian, Inc. This project is not affiliated with or endorsed by Gaussian, Inc.*
