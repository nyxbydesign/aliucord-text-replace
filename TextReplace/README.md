# TextReplace 1.0.11

**Attribution Notice** — Nyx modified Cloudburst’s TextReplace 1.0.10 under the [Open Software License 3.0](../LICENSE).

The outgoing rule pass now runs on the content argument of the regular Discord 126.21 message store call. This covers messages constructed by input plugins after the editor hook. Retries reuse their existing text. Edits and forum posts have their own outgoing hooks. The fork leaves pasted input, displayed messages and embeds alone. The old display options stay stored but are hidden.

## Package the plugin

The Kotlin file describes the source change. To preserve the published plugin’s other classes and avoid relying on historical snapshot dependencies, the standalone packaging script applies the same edit directly to the original DEX. It leaves the original Kotlin debug metadata in place and removes the upstream auto-update URL.

Use Python 3 and Apktool 3.0.2 on PATH. Download the [original zip](https://raw.githubusercontent.com/c10udburst-discord/aliucord-plugins/f797bf5385bf14c80714fa005bbcd2d596d1edb7/TextReplace.zip) as TextReplace-original.zip. The script checks its SHA-256 before decoding it. Run from the repository root with an unused output path.

    python TextReplace/repack.py TextReplace-original.zip TextReplace.zip

Install only one copy of TextReplace. Back up the existing plugin before replacing it and restart the client to load the new hook.
