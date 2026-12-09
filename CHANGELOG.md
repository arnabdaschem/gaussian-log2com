# Changelog

## 1.0.0

First public release.

- Python (`log2com.py`) and Perl (`log2com.pl`) versions with identical behaviour.
- Takes the last geometry from a Gaussian `.log` file and writes a new `.com` file from a template.
- Removes `geom=check` / `geom=(check,newredundant)` from the route.
- Accepts charge/multiplicity written as `0 1` or `0,1`.
- Optional `GEOMETRY` placeholder line in the template.
- Clear error messages for missing files, ghost (Bq) atoms and incomplete geometry blocks.
