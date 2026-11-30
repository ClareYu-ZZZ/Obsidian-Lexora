# Lexora — 开发者指南

面向想参与开发、自建伴侣服务或自行发版的开发者。普通用户请看 [README](README.md)。

## Repository layout

```
packages/core/       Host-agnostic engine: dictionary, word books, mining,
                     subtitles, lesson segmentation, FSRS/SM-2/Leitner review
packages/obsidian/   The Obsidian plugin (@elp/obsidian), bundled with esbuild
services/worker/     Self-hosted companion worker (FastAPI + faster-whisper,
                     Piper TTS, ffmpeg clipping) — Docker image on ghcr
tools/dictgen/       Self-built dictionary pipeline (wordlists → LLM → shards)
scripts/             Dev scripts (test runner)
```

## Development

```bash
npm install            # workspaces: @elp/core + @elp/obsidian
npx tsc --noEmit       # strict type check
node scripts/test.mjs  # core test suite
cd packages/obsidian && node esbuild.config.mjs production   # build main.js
```

Copy `packages/obsidian/{main.js,manifest.json,styles.css}` into `<vault>/.obsidian/plugins/lexora/` to test locally, or use `node esbuild.config.mjs` for watch mode.

## Worker

The optional self-hosted worker provides transcription (faster-whisper), TTS (Piper), media clipping and subtitle/YouTube endpoints.

```bash
curl -fsSLO https://raw.githubusercontent.com/ClareYu-ZZZ/Obsidian-Lexora/main/services/worker/docker-compose.yml
docker compose up -d
docker compose logs | grep 配对码   # pairing code, valid 15 min
```

Then in Obsidian: Lexora settings → companion worker → **Pair…** — enter the host and the 6-digit code; the URL and token are filled in automatically. Auth: loopback requests are unauthenticated; any non-loopback request requires `Authorization: Bearer $LEXORA_TOKEN` (auto-generated and printed on first start if unset).

## Releasing

- **Plugin**: tag the exact manifest version (no `v` prefix): `git tag 0.15.3 && git push origin 0.15.3`. CI builds and attaches `main.js` / `manifest.json` / `styles.css` to the GitHub Release. Tags containing `-` (e.g. `0.16.0-beta.1`) are marked pre-release (BRAT beta). Keep root `manifest.json`, `packages/obsidian/manifest.json` and `versions.json` in sync when bumping.
- **Worker**: bump `services/worker/VERSION` and push to main (CI creates the `worker-v<version>` tag and publishes `<version>` + `latest`), or tag `worker-v<semver>` to publish `ghcr.io/clareyu-zzz/elp-worker:<semver>` + `latest`; pushes to `main` touching `services/worker/**` publish `:edge`.

## Docs site

```bash
cd docs && npx vitepress dev     # 本地预览文档站
```

文档站源文件在 `docs/guide/`，推送到 main 后由 Actions 发布到 GitHub Pages。

## Pre-submission lint

社区插件目录的自动审查使用 `eslint-plugin-obsidianmd` 规则集，发版前本地跑一遍：

```bash
npx eslint --config eslint.marketplace.config.mjs "packages/obsidian/src/**/*.ts" "packages/core/src/**/*.ts"
```

目标是 0 error / 0 warning。注意这套规则不允许用 `eslint-disable` 关闭 `no-deprecated` 等规则。

## Data & license notes

All code in this repository is MIT-licensed. The proprietary dictionary data pipeline output (`tools/dictgen/raw`, `out`) is a separate commercial data asset and is not part of this repository or its MIT grant.
