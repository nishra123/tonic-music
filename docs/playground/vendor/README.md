# Bundled libraries

Built with esbuild from npm (`--bundle --format=esm --minify --legal-comments=eof`), so the page needs no CDN
for them. Licence texts are in licenses/

| file | packages | licence |
|---|---|---|
| spessasynth.js | spessasynth_core 4.4.16, fflate 0.8.3, stb-vorbis 0.0.8 | Apache-2.0, MIT, Apache-2.0 |
| codemirror.js | codemirror 6.0.2, @codemirror/lang-python 6.2.1, view 6.44.2, state 6.7.6, lint 6.9.8, theme-one-dark 6.1.3 | MIT |

Rebuild: `npm i spessasynth_core@4.4.16 codemirror@6 @codemirror/lang-python@6 @codemirror/theme-one-dark@6
@codemirror/lint@6 esbuild` then bundle `export * from "spessasynth_core"` and the exports app.js imports.
