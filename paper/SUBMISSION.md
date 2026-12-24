# arXiv submission worksheet

For author review. This worksheet is separate from the source upload. The [source archive](DPC-source.tar.gz) contains only main.tex, including the bibliography and the TikZ figure. The [review PDF](main.pdf) was built locally with Tectonic. Check the page count and figures again in the arXiv preview.

## Title

A Calculus of Dynamic Plugin Composition with Durable State and Irreversible Effects

## Authors

Frank Dai

## Abstract

A build server accepts a job. Its reply is lost, and the plugin that requested the job is replaced. Which parts of the old computation should disappear? We give separate transition rules for releasing resources, preserving object identity and retaining evidence about external effects. In the Dynamic Plugin Calculus (DPC), each component must preserve a host contract even as other components change. We prove a conditional composition theorem and characterize a limit on safe admission when external outcomes are unobservable. For shared capacity, a bound on joint exposure yields a computable sufficient rule. Assuming the actual world remains represented, we characterize when a replacement preserves every downward-closed constraint and how later evidence changes the criterion. In the 648 cases with outstanding work in a shared pool, the conservative rule admitted 232 of 314 provably safe requests with no unsafe admissions. Checking each old request separately admitted 118 unsafe requests. A closed form resolves all cases in this finite study. A controlled schedule in the Sei daemon let a superseded plugin's failure update a workflow after replacement. A candidate transaction guard rejected the same return. We distinguish the checked core, the finite models and the measurements. The contract permits indefinite uncertainty and makes no guarantee of exactly-once execution at a remote provider.

## Comments

23 pages, 2 figures, 6 appendices

## Classification and license

- Primary subject — cs.PL (Programming Languages)
- Cross-list — cs.SE (Software Engineering)
- License — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Affiliation in the manuscript — Sei (sei.dev)
- Correspondence in the manuscript — support@sei.dev

Leave the journal reference, DOI and report number empty unless one is assigned. The public [Sei commit](https://github.com/seidotdev/sei/commit/7314dae4fc372d83b89ed602bf4c0d2d34f362a7) identifies the experimental baseline. The [research repository](https://github.com/seidotdev/dpc) includes the proofs and replication data.

## Author checks before submission

- Verify the byline, institutional details, references, results and limits, including the controlled failure schedule and the distinction between model checks and product measurements.
- Confirm the disclosure of substantial AI assistance at the end of Section 12. The named author accepts responsibility for the content.
- Verify the submitting account and any required endorsement for the primary category. Check the intended cross-list in the submission interface.
- Confirm the distribution rights and irrevocable license. Review the generated PDF and the submission agreement before completing submission.

## arXiv guidance

[Metadata](https://info.arxiv.org/help/prep.html) · [TeX sources](https://info.arxiv.org/help/submit_tex.html) · [Submitting](https://info.arxiv.org/help/submit/index.html) · [Moderation and AI tools](https://info.arxiv.org/help/moderation/index.html#AI-language-tools) · [Endorsement](https://info.arxiv.org/help/endorsement.html) · [Licenses](https://info.arxiv.org/help/license/index.html)
