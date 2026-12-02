# Option 2 verification report

Updated December 2, 2026. This is a static research-library website generated from retained HallResearch.ai source snapshots. All four retained repositories were checked on December 2, 2026 (UTC); the governance collection advanced to a new commit, while the organization profile, assessment collection, and Research Guides source commits were unchanged.

## Current presentation

The site presents the governance and assessment collections as its available public library. The visual system uses the canonical horizontal wordmark, exact colors, and Montserrat typography from the supplied Hall Research identity package. The white masthead and restrained blue-to-cyan accent treatment keep the brand present without competing with the research content.

The Research Guides catalog is explicitly labeled **Coming soon** and **Under construction**. It previews six planned topics but does not link to or generate individual guide pages. Project pages, copied project material, project search entries, and project navigation have been removed.

The governance collection now includes Public-Sector AI Procurement with 55 resources organized under guidance, research, and tender-record subsections. AI Contestability and Redress now contains 46 resources organized under four subsections, including 32 new resources and one relocated existing item. The source’s nested contestability dropdown and the new page-level headings are preserved. Public Library Guidance, the organization profile, and the reorganized assessment taxonomies from prior updates remain in place.

## Current checks

- Internal audit: 25 HTML5 documents, 6,481 internal references, 5,845 anchor references, and 2,714 search entries checked, with no errors.
- Content comparison: all 8 retained source documents are represented, covering 3,750 text blocks, 1 exact source code block, and 2,821 external-link occurrences. No source text, code, or external links are missing.
- Browser layout: 65 checks, including every page at 1440px and ten representative pages at 1280, 768, 375, and 320px. The Institutional AI Governance page is now included in the representative set. No horizontal overflow or JavaScript errors were found.
- Automated accessibility: 35 axe runs covering WCAG A/AA rules through 2.2, with zero reported violations. This is automated testing, not a formal accessibility certification.
- Search and interaction checks cover result navigation, updated source contents and section anchors, nested Public Library Guidance and Contestability navigation, area filtering, pagination, empty results, fetch failure/retry, keyboard skip navigation, mobile menu state and Escape focus, reduced motion, 404 navigation, and no-JavaScript fallbacks.
- Visual review: the updated governance pages were included in the representative desktop and mobile checks. The current screenshots are stored in `verification/`.

## Preview and publication

For a local preview, run `python3 scripts/preview.py` and open <http://127.0.0.1:8000/>. The repository includes the static build script and GitHub Pages workflow. No website was published or deployed during this update.
