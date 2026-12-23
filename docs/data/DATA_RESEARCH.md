# Independent data options

Metadata review only, 20 December 2026. No external document collection was imported, sent to a model or used for scoring.

| Candidate | Evidence and suitability | Decision |
|---|---|---|
| [DocILE](https://docile.rossum.ai/) | The benchmark covers varied business documents including invoices. The [maintainer repository](https://github.com/rossumai/docile) directs researchers to request access. A code licence does not clear underlying records for reuse. | Exclude original documents. No access request or terms acceptance. Only consider an explicitly authorised blank-layout derivative with synthetic contents. |
| [Castelli and Cruz](https://datasetcatalog.nlm.nih.gov/dataset?q=0002223635) | CC BY 4.0 metadata describes 813 Portuguese invoices and receipts from a private company with tax identifiers. | Exclude despite the open licence. Sensitive source material and a different target field. |
| [UK government sample invoice](https://assets.publishing.service.gov.uk/media/62a21964d3bf7f036750b0d2/plug-in-vehicle-grant-portal-sample-invoice.pdf) | A published example of an operational grant layout. [GOV.UK terms](https://www.gov.uk/help/terms-conditions) generally allow Crown content reuse under the [Open Government Licence](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) subject to attribution and exclusions. | Promising specimen layout, a single example only. Confirm item-specific rights and absence of third-party material or identifiers before any derivative. |
| [FATURA v2](https://zenodo.org/records/10371464) | Independent template generator covering 50 layouts with object annotations. The two backgrounds reuse content. | Synthetic option only. Check the precise data licence and payable labels before use. Keep variants together. |

**Update, 23 December 2026.** The review above missed two sets of real Indian invoices with an open licence:

- [Indian grocery tax invoice images](https://www.kaggle.com/datasets/surajitsadhukhan/indian-grocery-tax-invoice-image-dataset) by Surajit Sadhukhan on Kaggle, CC BY 4.0.
- [Indian pharmacy invoices](https://huggingface.co/datasets/rajdeepsingh67/indian-pharmacy-invoices) by rajdeepsingh67 on Hugging Face, CC BY 4.0, which draws on the Medical Bills Dataset by dhruvasingh.

We made our own payable-amount labels. We covered tax, bank and contact details before any reading, and we do not republish the images. [Result and limits](../results/INDIAN_INVOICES.md). The original conclusion of 20 December follows.

No independent corpus passed every requirement for unrestricted use of genuine layouts with verified non-sensitive contents and payable-now labels. The safest future design is an authorised collection of blank business forms filled with fictional values. Hold out entire form providers, verify printed balances independently, pre-register splits and keep new evidence separate from v4.
