# 4 December 2026 World News Image

Deterministic Python program for the make.fun contest “Sum up 4 December's world news in one image.”

## Run

```bash
python3 main.py
```

The program writes `/output/entry.png`. It uses only the Python standard library, renders a 1024x1024 RGB image with a built-in stroke font, and encodes PNG bytes directly. It uses no network access, no system fonts, no random values, and no current-time values. Running it twice produces identical bytes.

## Content

The image summarizes three Reuters reports dated 4 December 2026. Source notes and date evidence are in `sources.md`. The US jobs card labels the data as November payrolls because the November report was released on 4 December.

## Tests

```bash
python3 -m unittest -v
```

The tests verify PNG signature and dimensions, the 1 MiB size limit, byte-for-byte determinism, the default output path, and standard-library-only imports.
