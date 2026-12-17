# Vendored third-party files

Served from the app itself, so the page makes no requests to cdnjs or Google Fonts (#20).
Do not edit these files. Prettier skips this folder.

| Folder | What | Version | Source | Licence |
|---|---|---|---|---|
| `three/` | `three.min.js` | r128 (npm `three@0.128.0`, `build/three.min.js`) | registry.npmjs.org | MIT (`three/LICENSE`) |
| `inter/` | Inter variable font, 7 woff2 unicode-range subsets + `inter.css` | Google Fonts `inter/v21` | fonts.gstatic.com, as listed by `fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700` | SIL OFL 1.1 (`inter/OFL.txt`) |

`inter.css` keeps Google's 28 `@font-face` rules (4 weights × 7 subsets) with local file names, so text renders
exactly as it did with the Google Fonts stylesheet (for example, `font-weight: 650` still resolves to the 700 face).

SHA-256:

```
9274bbcec8d96168626c732b5d31c775aa8cfb7eaa0599bec0c175908a2c1ce2  three/three.min.js
3dbdfc81234bd786067d769931f1d0906c68d28680f642b5a3f2de7b46abb0fe  inter/inter-cyrillic-ext.woff2
1edcfd00add24ab7d3d5615c581ebcfcb05f18490679092d25ed39551dba086c  inter/inter-cyrillic.woff2
9f4d457df581f97116a801ebbb317f42fd18c15362ac63622dcd783d757de798  inter/inter-greek-ext.woff2
3200c2fa36ae1ea9bf3090889e9c3fb97cab4422df551400eb46c2dca3c93ae3  inter/inter-greek.woff2
8bfb02595f5ea5b0869793008207c2b3cd9f8bebb4760c53f761c23c5d80b110  inter/inter-latin-ext.woff2
7607354f1c7c3affaa83d5efbc70b35528d5f4a9d2976f5537c21a5ffc9caa90  inter/inter-latin.woff2
b3d4ae8f6a279afbc6693def1554dfdd725aa35e3fef0ded09e227c644a858be  inter/inter-vietnamese.woff2
```

Check with `cd frontend/vendor && sha256sum -c` on the block above. To update, replace the files from the same
sources, update the versions and hashes here, and keep the licence files.
