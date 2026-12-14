# Power source documents

Retrieved 2026-11-11. [sources.json](sources.json) lists each source with its URL, the section relied on, and SHA-256 hashes of the download and local reference. Manufacturer copyright applies. The original PDFs and extracted text are omitted from the public snapshot; consult the linked sources directly.

These support [POWER.md](../../POWER.md) and [docs/ELECTRONICS.md](../../docs/ELECTRONICS.md). They are reference documents, not test results.

Limits of what was retrieved:

- The MPS regulator datasheet came from the manufacturer's `.cn` site. Its URL says `r1.0`, but the PDF itself is revision 1.22 (2018-10-24).
- Fuse and fuse-holder datasheets (Littelfuse, Eaton) and JST connector data could not be retrieved, so no fuse or servo-socket rating is taken from them.
- The Molicel PDF gives 30 A continuous discharge; the product page says 36 A. Neither is a short-circuit limit.
- The Mascot charger's technical table and charge-method note were read. No custom configuration or tolerance statement was obtained.
