# Host compatibility

Canonical skills use portable `name` and `description` frontmatter. Installed
views may carry host-specific invocation policy. Mechanically verified paths
and metadata require separate runtime validation in each host.

| Host | User install directory | Adapter |
| --- | --- | --- |
| Codex | `.agents/skills` | `evaluate/agents/openai.yaml` keeps evaluation explicit |
| Pi | `.agents/skills` | Shared with Codex, evaluation is explicit by skill instruction |
| Claude | `.claude/skills` | Installed `evaluate` adds `disable-model-invocation` |
| OpenCode | `.config/opencode/skills` | Experimental metadata override for explicit evaluation |
| Antigravity | `.gemini/config/skills` | Experimental canonical files |
| Grok | Host-discovered skill directory | Canonical files readable, native installer target pending |

Paths in the table are relative to the user home. Some installations also
have legacy paths or externally managed skill-library links. Inspect actual
configuration and active discovery before migration. Existing copies can take
precedence or keep retired commands discoverable.

`--scope project` uses the current project directory. Codex, Pi, and Antigravity
use `.agents/skills`, Claude uses `.claude/skills`, and OpenCode uses
`.opencode/skills`. `--destination` is available for isolated verification.
The installer copies only the current core manifest. Retired entries and
external-library registrations require explicit migration cleanup.

Preserve a single canonical source and a shared installed view where possible.
Use a distinct `evaluate` copy where the host requires its policy metadata.
Restart or reload existing sessions before relying on a changed skill catalog.
The experimental hosts still require actual runtime checks for invocation and
metadata enforcement. Existing installer tests establish paths and generated
content.

Reviewer profiles remain owned by the existing host configuration and the
`pi-extensions` repository. ITOL supplies a concise review method and uses those
channels. See [Pi ownership](../hosts/pi/README.md).
