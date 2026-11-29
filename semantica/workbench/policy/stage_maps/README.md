# Stage maps

An external methodology is attached to the workbench only through a stage map
in this directory (plan D-10): a YAML file that maps each of its stages onto
zero or more of the nine built-in steps and lists every built-in step it does
not cover. The pipeline itself never changes.

```yaml
methodology: <name>            # required
version: <version>             # required
source: <where the stages are documented>
stages:
  - {stage: <external stage>, steps: [1, 2]}   # built-in step numbers, or [] / [none]
uncovered: [6, 8, 9]           # built-in steps no external stage covers
```

`load_stage_map(path)` in `semantica/workbench/domain/pipeline.py` validates
the file: missing keys, duplicate stages, unknown step numbers and a built-in
step that is neither covered nor listed as uncovered are errors.

No map ships with the package yet. When one is added, cite the public
documentation it was derived from and do not name a real organisation beyond
what that documentation itself states (constraint C-004).
