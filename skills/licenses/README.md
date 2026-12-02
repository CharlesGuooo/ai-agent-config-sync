# Licences of the skills this repository copies

Every skill copied from another repository keeps its licence here, as MIT and Apache-2.0 require:
`<owner>/<name>.txt` holds that upstream's licence file, verbatim, read from GitHub at the newest
commit `skills/sources.json` records for it. A skill with a single upstream may instead keep the
upstream's `LICENSE` in its own folder. `node harness.mjs check` fails when an upstream in
`sources.json` names no licence or has no text in either place.

Files that are not a plain copy, and why:

| File | What it holds |
|---|---|
| `anthropics/skills.txt` | The repository has no licence of its own; each skill folder has one. This is skill-creator's Apache-2.0 file, with a note on which skills it covers. |
| `HughYau/AcademicForge.txt` | The two skills copied from it declare Apache-2.0 in their SKILL.md; the repository's own licence is MIT. Both texts, Apache first. |
| `dxbuyi/qimen.skill.txt` | No licence file upstream; its README and SKILL.md say MIT. The statement and the MIT terms, with no copyright line invented. |
| `ChenLiu-1996/figures4papers.txt`, `bahayonghang/academic-writing-skills.txt`, `daman-ovo-0404/tarot-skill.txt`, `langchain-ai/langchain-skills.txt` | The upstream added its licence after the commit copied here; this is its current licence file. |

Two licences carry conditions beyond attribution:

- **`latex-paper-en`** comes from bahayonghang/academic-writing-skills under the **PolyForm
  Noncommercial License 1.0.0**: research, teaching, personal study and other noncommercial use
  only.
- **`paper-figures`** draws on ChenLiu-1996/figures4papers under **CC BY-NC 4.0**: noncommercial use,
  with attribution.

Not in this repository, because their terms do not allow republishing it: Anthropic's `pdf` skill
(© Anthropic, all rights reserved) and Remotion's `remotion-best-practices` (no licence). Install
them on a machine yourself if you want them (`INSTALL.md`).
