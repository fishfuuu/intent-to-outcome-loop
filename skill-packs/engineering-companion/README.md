# Engineering companion

Four optional skills provide focused methods as needed. The core installer
installs only the four core skills. This pack is separately packaged.

| Skill | Role |
| --- | --- |
| `grilling` | Explicit challenge of a consequential plan or decision |
| `domain-modeling` | Domain vocabulary and decisions |
| `tdd` | Test-first work with independent expectations and meaningful failure |
| `improve-codebase-architecture` | Evidence-driven architecture diagnosis |

`code-review` is absorbed into existing independent reviewers. `codebase-design`
is available as references within `improve-codebase-architecture`.
The installed architecture package includes those files. A different skill or
reviewer can read them directly when a design question warrants it.

Sources derive from Matt Pocock's `mattpocock/skills` snapshot
`c55ee46073ed923f86ce59a5eb3b6d895095d1b7`. Domain modeling keeps its original
text. Other entry points are local adaptations with reduced process. See
[the manifest](pack-manifest.json) and [license notices](THIRD_PARTY_NOTICES.md).

Test with `python -m unittest discover -s skill-packs/engineering-companion/tests -v`.
