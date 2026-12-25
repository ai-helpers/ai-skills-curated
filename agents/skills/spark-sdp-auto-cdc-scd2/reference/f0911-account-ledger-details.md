---
title: "JDE Schema (920) F0911 table definition"
url: "https://erpref.com/920/Table/Detail/F0911"
topic: "erpref.com"
tags: ["JDE", "SAP", "ERP", "JD", "Edwards", "B1", "Business", "One", "Enterprise", "Resource", "Planning", "System", "Table", "Definitions", "World", "Oracle", "Tables", "Columns", "Indexes", "GLOFM", "GLSFXE", "GLRC5", "GLJPGC", "GLEPGC", "GLAHBU", "GLBUPC", "GLCKNU", "GLDLNID", "GLACR", "GLGPF1", "GLACTB", "GLTXITM", "GLEXR1", "GLTXA1", "GLPRGF", "GLCRRM", "GLBCRC", "GLPM10", "GLPM09", "GLPM08", "GLPM07", "GLPM06", "GLPM05", "GLPM04", "GLPM03", "GLPM02", "GLPM01", "GLITM", "GLABT4", "GLABT3", "GLABT2", "GLABT1", "GLABR4", "GLABR3", "GLABR2", "GLABR1", "GLUPMT", "GLUPMJ", "GLJOBN", "GLPID", "GLUSER", "GLPYID", "GLREG#", "GLTORG", "GLDSVJ", "GLALTY", "GLALID", "GLDOI", "GLHMCU", "GLJBST", "GLJBCD", "GLOPSQ", "GLFNLP", "GLWN", "GLWY", "GLLNID", "GLDCTO", "GLPSFX", "GLPO", "GLWR01", "GLIVD", "GLVINV", "GLBC", "GLASM", "GLCFF2", "GLCFF1", "GLDLNA", "GLALTZ", "GLALTX", "GLALTW", "GLALTV", "GLALTU", "GLALTT", "GLALT0", "GLALT9", "GLALT8", "GLALT7", "GLALT6", "GLALT5", "GLALT4", "GLALT3", "GLALT2", "GLALT1", "GLTNN", "GLPRGE", "GLSUMM", "GLRCND", "GLBRE", "GLASID", "GLDKC", "GLDKJ", "GLCN", "GLAN8", "GLPDCT", "GLOKCO", "GLPKCO", "GLOSFX", "GLODCT", "GLODOC", "GLSFX", "GLR3", "GLR2", "GLR1", "GLEXR", "GLEXA", "GLRE", "GLGLC", "GLUM", "GLU", "GLAA", "GLHDGJ", "GLHCRR", "GLCRR", "GLCRCD", "GLFQ", "GLFY", "GLCTRY", "GLPN", "GLLT", "GLSBLT", "GLSBL", "GLSUB", "GLOBJ", "GLMCU", "GLAID", "GLAM", "GLANI", "GLCO", "GLTICU", "GLDSYJ", "GLDICJ", "GLICUT", "GLICU", "GLPOST", "GLEXTL", "GLJELN", "GLDGJ", "GLDOC", "GLDCT", "GLKCO"]
captured: "2026-12-21T16:47:20+01:00"
---

> [!NOTE]
> **Archival Markdown Snapshot:** Exported verbatim from [ERPRef (`https://erpref.com/920/Table/Detail/F0911`)](https://erpref.com/920/Table/Detail/F0911) strictly for offline convenience and resilience against link rot. It does not claim ownership or endorse redistribution; consult [`ATTRIBUTION.md`](ATTRIBUTION.md) and <https://erpref.com/> for terms, copyright notices, and usage/reproduction rules (subject to prompt removal upon owner request).

Back to [`f0911-account-ledger.md`](f0911-account-ledger.md) · [Reference Index](README.md).

Use the column checkboxes to build your query. Header columns sets/unsets all columns. For Create statements, use Allow Null checkboxes and default values inputs to tailor query as required.

Select SQL

Insert SQL

Update SQL

Create SQL

`SELECT GLKCO, GLDCT, GLDOC, GLDGJ, GLJELN, GLEXTL, GLPOST, GLICU, GLICUT, GLDICJ, GLDSYJ, GLTICU, GLCO, GLANI, GLAM, GLAID, GLMCU, GLOBJ, GLSUB, GLSBL, GLSBLT, GLLT, GLPN, GLCTRY, GLFY, GLFQ, GLCRCD, GLCRR, GLHCRR, GLHDGJ, GLAA, GLU, GLUM, GLGLC, GLRE, GLEXA, GLEXR, GLR1, GLR2, GLR3, GLSFX, GLODOC, GLODCT, GLOSFX, GLPKCO, GLOKCO, GLPDCT, GLAN8, GLCN, GLDKJ, GLDKC, GLASID, GLBRE, GLRCND, GLSUMM, GLPRGE, GLTNN, GLALT1, GLALT2, GLALT3, GLALT4, GLALT5, GLALT6, GLALT7, GLALT8, GLALT9, GLALT0, GLALTT, GLALTU, GLALTV, GLALTW, GLALTX, GLALTZ, GLDLNA, GLCFF1, GLCFF2, GLASM, GLBC, GLVINV, GLIVD, GLWR01, GLPO, GLPSFX, GLDCTO, GLLNID, GLWY, GLWN, GLFNLP, GLOPSQ, GLJBCD, GLJBST, GLHMCU, GLDOI, GLALID, GLALTY, GLDSVJ, GLTORG, GLREG#, GLPYID, GLUSER, GLPID, GLJOBN, GLUPMJ, GLUPMT, GLABR1, GLABR2, GLABR3, GLABR4, GLABT1, GLABT2, GLABT3, GLABT4, GLITM, GLPM01, GLPM02, GLPM03, GLPM04, GLPM05, GLPM06, GLPM07, GLPM08, GLPM09, GLPM10, GLBCRC, GLCRRM, GLPRGF, GLTXA1, GLEXR1, GLTXITM, GLACTB, GLGPF1, GLACR, GLDLNID, GLCKNU, GLBUPC, GLAHBU, GLEPGC, GLJPGC, GLRC5, GLSFXE, GLOFM FROM F0911;`
|  | Col# | Field | Description | Data Type | Edit Type | Length | Decimals | SQL Create Statement | 
|---|---|---|---|---|---|---|---|---|
|  | 1 | GL [KCO](https://erpref.com/920/Column/Detail/KCO) | Document Company | String | Generic Edit | 5 | 0 | NULL? | 
|  | 2 | GL [DCT](https://erpref.com/920/Column/Detail/DCT) | Document Type | String | UDC (00 DT) | 2 | 0 | NULL? | 
|  | 3 | GL [DOC](https://erpref.com/920/Column/Detail/DOC) | Document (Voucher Invoice etc.) | Numeric | Generic Edit | 8 | 0 | NULL? | 
|  | 4 | GL [DGJ](https://erpref.com/920/Column/Detail/DGJ) | Date - For G/L (and Voucher) - Julian | Date | Generic Edit | 6 | 0 |  | 
|  | 5 | GL [JELN](https://erpref.com/920/Column/Detail/JELN) | Journal Entry Line Number | Numeric | Generic Edit | 7 | 0 | NULL? | 
|  | 6 | GL [EXTL](https://erpref.com/920/Column/Detail/EXTL) | Line Extension Code | String | Generic Edit | 2 | 0 | NULL? | 
|  | 7 | GL [POST](https://erpref.com/920/Column/Detail/POST) | G/L Posted Code | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 8 | GL [ICU](https://erpref.com/920/Column/Detail/ICU) | Batch Number | Numeric | Generic Edit | 8 | 0 | NULL? | 
|  | 9 | GL [ICUT](https://erpref.com/920/Column/Detail/ICUT) | Batch Type | String | UDC (98 IT) | 2 | 0 | NULL? | 
|  | 10 | GL [DICJ](https://erpref.com/920/Column/Detail/DICJ) | Date - Batch (Julian) | Date | Generic Edit | 6 | 0 |  | 
|  | 11 | GL [DSYJ](https://erpref.com/920/Column/Detail/DSYJ) | Date - Batch System Date | Date | Generic Edit | 6 | 0 |  | 
|  | 12 | GL [TICU](https://erpref.com/920/Column/Detail/TICU) | Batch Time | Numeric | Generic Edit | 6 | 0 | NULL? | 
|  | 13 | GL [CO](https://erpref.com/920/Column/Detail/CO) | Company | String | Generic Edit | 5 | 0 | NULL? | 
|  | 14 | GL [ANI](https://erpref.com/920/Column/Detail/ANI) | Account Number - Input (Mode Unknown) | String | Generic Edit | 29 | 0 | NULL? | 
|  | 15 | GL [AM](https://erpref.com/920/Column/Detail/AM) | Account Mode - G/L | Character | UDC (H09 AM) | 1 | 0 | NULL? | 
|  | 16 | GL [AID](https://erpref.com/920/Column/Detail/AID) | Account ID | String | Generic Edit | 8 | 0 | NULL? | 
|  | 17 | GL [MCU](https://erpref.com/920/Column/Detail/MCU) | Business Unit | String | Generic Edit | 12 | 0 | NULL? | 
|  | 18 | GL [OBJ](https://erpref.com/920/Column/Detail/OBJ) | Object Account | String | Generic Edit | 6 | 0 | NULL? | 
|  | 19 | GL [SUB](https://erpref.com/920/Column/Detail/SUB) | Subsidiary | String | Generic Edit | 8 | 0 | NULL? | 
|  | 20 | GL [SBL](https://erpref.com/920/Column/Detail/SBL) | Subledger - G/L | String | Generic Edit | 8 | 0 | NULL? | 
|  | 21 | GL [SBLT](https://erpref.com/920/Column/Detail/SBLT) | Subledger Type | Character | UDC (00 ST) | 1 | 0 | NULL? | 
|  | 22 | GL [LT](https://erpref.com/920/Column/Detail/LT) | Ledger Types | String | UDC (09 LT) | 2 | 0 | NULL? | 
|  | 23 | GL [PN](https://erpref.com/920/Column/Detail/PN) | Period Number - General Ledger | Numeric | Generic Edit | 2 | 0 | NULL? | 
|  | 24 | GL [CTRY](https://erpref.com/920/Column/Detail/CTRY) | Century | Numeric | Generic Edit | 2 | 0 | NULL? | 
|  | 25 | GL [FY](https://erpref.com/920/Column/Detail/FY) | Fiscal Year | Numeric | Generic Edit | 2 | 0 | NULL? | 
|  | 26 | GL [FQ](https://erpref.com/920/Column/Detail/FQ) | Fiscal Quarter (Obsolete) | String | UDC (H09 FQ) | 4 | 0 | NULL? | 
|  | 27 | GL [CRCD](https://erpref.com/920/Column/Detail/CRCD) | Currency Code - From | String | Generic Edit | 3 | 0 | NULL? | 
|  | 28 | GL [CRR](https://erpref.com/920/Column/Detail/CRR) | Currency Conversion Rate - Spot Rate | Numeric | Generic Edit | 15 | 0 | NULL? | 
|  | 29 | GL [HCRR](https://erpref.com/920/Column/Detail/HCRR) | Historical Currency Conversion Rate | Numeric | Generic Edit | 15 | 0 | NULL? | 
|  | 30 | GL [HDGJ](https://erpref.com/920/Column/Detail/HDGJ) | Historical Date - Julian | Date | Generic Edit | 6 | 0 |  | 
|  | 31 | GL [AA](https://erpref.com/920/Column/Detail/AA) | Amount | Numeric | Generic Edit | 15 | 2 | NULL? | 
|  | 32 | GL [U](https://erpref.com/920/Column/Detail/U) | Units | Numeric | Generic Edit | 15 | 2 | NULL? | 
|  | 33 | GL [UM](https://erpref.com/920/Column/Detail/UM) | Unit of Measure | String | UDC (00 UM) | 2 | 0 | NULL? | 
|  | 34 | GL [GLC](https://erpref.com/920/Column/Detail/GLC) | G/L Offset | String | Generic Edit | 4 | 0 | NULL? | 
|  | 35 | GL [RE](https://erpref.com/920/Column/Detail/RE) | Reverse or Void (R/V) | Character | UDC (H09 RE) | 1 | 0 | NULL? | 
|  | 36 | GL [EXA](https://erpref.com/920/Column/Detail/EXA) | Name - Alpha Explanation | String | Generic Edit | 30 | 0 | NULL? | 
|  | 37 | GL [EXR](https://erpref.com/920/Column/Detail/EXR) | Name - Remark Explanation | String | Generic Edit | 30 | 0 | NULL? | 
|  | 38 | GL [R1](https://erpref.com/920/Column/Detail/R1) | Reference 1 - JE Voucher Invoice etc. | String | Generic Edit | 8 | 0 | NULL? | 
|  | 39 | GL [R2](https://erpref.com/920/Column/Detail/R2) | Reference 2 | String | Generic Edit | 8 | 0 | NULL? | 
|  | 40 | GL [R3](https://erpref.com/920/Column/Detail/R3) | Reference 3 - Account Reconciliation | String | Generic Edit | 8 | 0 | NULL? | 
|  | 41 | GL [SFX](https://erpref.com/920/Column/Detail/SFX) | Document Pay Item | String | Generic Edit | 3 | 0 | NULL? | 
|  | 42 | GL [ODOC](https://erpref.com/920/Column/Detail/ODOC) | Document - Original | Numeric | Generic Edit | 8 | 0 | NULL? | 
|  | 43 | GL [ODCT](https://erpref.com/920/Column/Detail/ODCT) | Document Type - Original | String | UDC (00 DT) | 2 | 0 | NULL? | 
|  | 44 | GL [OSFX](https://erpref.com/920/Column/Detail/OSFX) | Document Pay Item - Original | String | Generic Edit | 3 | 0 | NULL? | 
|  | 45 | GL [PKCO](https://erpref.com/920/Column/Detail/PKCO) | Document Company (Purchase Order) | String | Generic Edit | 5 | 0 | NULL? | 
|  | 46 | GL [OKCO](https://erpref.com/920/Column/Detail/OKCO) | Document Company (Original Order) | String | Generic Edit | 5 | 0 | NULL? | 
|  | 47 | GL [PDCT](https://erpref.com/920/Column/Detail/PDCT) | Document Type - Purchase Order | String | UDC (00 DT) | 2 | 0 | NULL? | 
|  | 48 | GL [AN8](https://erpref.com/920/Column/Detail/AN8) | Address Number | Numeric | Generic Edit | 8 | 0 | NULL? | 
|  | 49 | GL [CN](https://erpref.com/920/Column/Detail/CN) | Payment Number | String | Generic Edit | 8 | 0 | NULL? | 
|  | 50 | GL [DKJ](https://erpref.com/920/Column/Detail/DKJ) | Date - Check - Julian | Date | Generic Edit | 6 | 0 |  | 
|  | 51 | GL [DKC](https://erpref.com/920/Column/Detail/DKC) | Date - Check Cleared | Date | Generic Edit | 6 | 0 |  | 
|  | 52 | GL [ASID](https://erpref.com/920/Column/Detail/ASID) | Serial Number | String | Generic Edit | 25 | 0 | NULL? | 
|  | 53 | GL [BRE](https://erpref.com/920/Column/Detail/BRE) | Batch Rear End Posted Code | Character | UDC (09 BR) | 1 | 0 | NULL? | 
|  | 54 | GL [RCND](https://erpref.com/920/Column/Detail/RCND) | Reconciled Code | Character | UDC (09 RC) | 1 | 0 | NULL? | 
|  | 55 | GL [SUMM](https://erpref.com/920/Column/Detail/SUMM) | Summarized Code | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 56 | GL [PRGE](https://erpref.com/920/Column/Detail/PRGE) | Purge Code | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 57 | GL [TNN](https://erpref.com/920/Column/Detail/TNN) | Flag for 1099 | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 58 | GL [ALT1](https://erpref.com/920/Column/Detail/ALT1) | G/L Posting Code - Alternate 1 | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 59 | GL [ALT2](https://erpref.com/920/Column/Detail/ALT2) | G/L Posting Code - Alternate 2 | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 60 | GL [ALT3](https://erpref.com/920/Column/Detail/ALT3) | G/L Posting Code - Alternate 3 | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 61 | GL [ALT4](https://erpref.com/920/Column/Detail/ALT4) | G/L Posting Code - Alternate 4 | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 62 | GL [ALT5](https://erpref.com/920/Column/Detail/ALT5) | G/L Posting Code - Alternate 5 | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 63 | GL [ALT6](https://erpref.com/920/Column/Detail/ALT6) | G/L Posting Code - Cash Basis Acct | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 64 | GL [ALT7](https://erpref.com/920/Column/Detail/ALT7) | Commitment Relief Flag | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 65 | GL [ALT8](https://erpref.com/920/Column/Detail/ALT8) | Billing Control | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 66 | GL [ALT9](https://erpref.com/920/Column/Detail/ALT9) | Currency Update | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 67 | GL [ALT0](https://erpref.com/920/Column/Detail/ALT0) | G/L Posting Code - Alternate 0 | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 68 | GL [ALTT](https://erpref.com/920/Column/Detail/ALTT) | G/L Posting Code - Alternate T | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 69 | GL [ALTU](https://erpref.com/920/Column/Detail/ALTU) | G/L Posting Code - Alternate U | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 70 | GL [ALTV](https://erpref.com/920/Column/Detail/ALTV) | Stocked Inventory Commitment | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 71 | GL [ALTW](https://erpref.com/920/Column/Detail/ALTW) | G/L Posting Code - Alternate W | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 72 | GL [ALTX](https://erpref.com/920/Column/Detail/ALTX) | Consumption Tax Cross Reference | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 73 | GL [ALTZ](https://erpref.com/920/Column/Detail/ALTZ) | G/L Posting Code - Account Debit Balance | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 74 | GL [DLNA](https://erpref.com/920/Column/Detail/DLNA) | Delete Not Allowed | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 75 | GL [CFF1](https://erpref.com/920/Column/Detail/CFF1) | Client Free Form - Alternate 1 | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 76 | GL [CFF2](https://erpref.com/920/Column/Detail/CFF2) | Client Free Form - Alternate 2 | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 77 | GL [ASM](https://erpref.com/920/Column/Detail/ASM) | Lease Cost Ledger Posted Code | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 78 | GL [BC](https://erpref.com/920/Column/Detail/BC) | Bill Code | Character | UDC (98 BC) | 1 | 0 | NULL? | 
|  | 79 | GL [VINV](https://erpref.com/920/Column/Detail/VINV) | Supplier Invoice Number | String | Generic Edit | 25 | 0 | NULL? | 
|  | 80 | GL [IVD](https://erpref.com/920/Column/Detail/IVD) | Date - Invoice | Date | Generic Edit | 6 | 0 |  | 
|  | 81 | GL [WR01](https://erpref.com/920/Column/Detail/WR01) | Categories - Work Order 01 | String | UDC (00 W1) | 4 | 0 | NULL? | 
|  | 82 | GL [PO](https://erpref.com/920/Column/Detail/PO) | Purchase Order | String | Generic Edit | 8 | 0 | NULL? | 
|  | 83 | GL [PSFX](https://erpref.com/920/Column/Detail/PSFX) | Purchase Order Suffix | String | Generic Edit | 3 | 0 | NULL? | 
|  | 84 | GL [DCTO](https://erpref.com/920/Column/Detail/DCTO) | Order Type | String | UDC (00 DT) | 2 | 0 | NULL? | 
|  | 85 | GL [LNID](https://erpref.com/920/Column/Detail/LNID) | Line Number | Numeric | Generic Edit | 6 | 3 | NULL? | 
|  | 86 | GL [WY](https://erpref.com/920/Column/Detail/WY) | Fiscal Year - Weekly | Numeric | Generic Edit | 2 | 0 | NULL? | 
|  | 87 | GL [WN](https://erpref.com/920/Column/Detail/WN) | Fiscal Period - Weekly | Numeric | Generic Edit | 2 | 0 | NULL? | 
|  | 88 | GL [FNLP](https://erpref.com/920/Column/Detail/FNLP) | Closed Item - As Of Processing | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 89 | GL [OPSQ](https://erpref.com/920/Column/Detail/OPSQ) | Sequence Number - Operations | Numeric | Generic Edit | 5 | 2 | NULL? | 
|  | 90 | GL [JBCD](https://erpref.com/920/Column/Detail/JBCD) | Job Type (Craft) Code | String | UDC (06 G) | 6 | 0 | NULL? | 
|  | 91 | GL [JBST](https://erpref.com/920/Column/Detail/JBST) | Job Step | String | UDC (06 GS) | 4 | 0 | NULL? | 
|  | 92 | GL [HMCU](https://erpref.com/920/Column/Detail/HMCU) | Business Unit - Home | String | Generic Edit | 12 | 0 | NULL? | 
|  | 93 | GL [DOI](https://erpref.com/920/Column/Detail/DOI) | DOI Sub | Numeric | Generic Edit | 2 | 0 | NULL? | 
|  | 94 | GL [ALID](https://erpref.com/920/Column/Detail/ALID) | Outsider Lease or Well ID | String | Generic Edit | 25 | 0 | NULL? | 
|  | 95 | GL [ALTY](https://erpref.com/920/Column/Detail/ALTY) | ID Type | String | UDC (00 AL) | 2 | 0 | NULL? | 
|  | 96 | GL [DSVJ](https://erpref.com/920/Column/Detail/DSVJ) | Date - Service/Tax | Date | Generic Edit | 6 | 0 |  | 
|  | 97 | GL [TORG](https://erpref.com/920/Column/Detail/TORG) | Transaction Originator | String | Generic Edit | 10 | 0 | NULL? | 
|  | 98 | GL [REG#](https://erpref.com/920/Column/Detail/REG) | Registration Number | Numeric | Generic Edit | 8 | 0 | NULL? | 
|  | 99 | GL [PYID](https://erpref.com/920/Column/Detail/PYID) | Payment ID (Internal) | Numeric | Generic Edit | 15 | 0 | NULL? | 
|  | 100 | GL [USER](https://erpref.com/920/Column/Detail/USER) | User ID | String | Generic Edit | 10 | 0 | NULL? | 
|  | 101 | GL [PID](https://erpref.com/920/Column/Detail/PID) | Program ID | String | Generic Edit | 10 | 0 | NULL? | 
|  | 102 | GL [JOBN](https://erpref.com/920/Column/Detail/JOBN) | Work Station ID | String | Generic Edit | 10 | 0 | NULL? | 
|  | 103 | GL [UPMJ](https://erpref.com/920/Column/Detail/UPMJ) | Date - Updated | Date | Generic Edit | 6 | 0 |  | 
|  | 104 | GL [UPMT](https://erpref.com/920/Column/Detail/UPMT) | Time - Last Updated | Numeric | Generic Edit | 6 | 0 | NULL? | 
|  | 105 | GL [ABR1](https://erpref.com/920/Column/Detail/ABR1) | Managerial Analysis Code 1 | String | Generic Edit | 12 | 0 | NULL? | 
|  | 106 | GL [ABR2](https://erpref.com/920/Column/Detail/ABR2) | Managerial Analysis Code 2 | String | Generic Edit | 12 | 0 | NULL? | 
|  | 107 | GL [ABR3](https://erpref.com/920/Column/Detail/ABR3) | Managerial Analysis Code 3 | String | Generic Edit | 12 | 0 | NULL? | 
|  | 108 | GL [ABR4](https://erpref.com/920/Column/Detail/ABR4) | Managerial Analysis Code 4 | String | Generic Edit | 12 | 0 | NULL? | 
|  | 109 | GL [ABT1](https://erpref.com/920/Column/Detail/ABT1) | Managerial Analysis Type 1 | Character | UDC () | 1 | 0 | NULL? | 
|  | 110 | GL [ABT2](https://erpref.com/920/Column/Detail/ABT2) | Managerial Analysis Type 2 | Character | UDC () | 1 | 0 | NULL? | 
|  | 111 | GL [ABT3](https://erpref.com/920/Column/Detail/ABT3) | Managerial Analysis Type 3 | Character | UDC () | 1 | 0 | NULL? | 
|  | 112 | GL [ABT4](https://erpref.com/920/Column/Detail/ABT4) | Managerial Analysis Type 4 | Character | UDC () | 1 | 0 | NULL? | 
|  | 113 | GL [ITM](https://erpref.com/920/Column/Detail/ITM) | Item Number - Short | Numeric | Generic Edit | 8 | 0 | NULL? | 
|  | 114 | GL [PM01](https://erpref.com/920/Column/Detail/PM01) | Posting Code 1 - Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 115 | GL [PM02](https://erpref.com/920/Column/Detail/PM02) | Posting Code 2 - Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 116 | GL [PM03](https://erpref.com/920/Column/Detail/PM03) | Posting Code 3 - Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 117 | GL [PM04](https://erpref.com/920/Column/Detail/PM04) | Posting Code 4 - Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 118 | GL [PM05](https://erpref.com/920/Column/Detail/PM05) | Posting Code 5 - Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 119 | GL [PM06](https://erpref.com/920/Column/Detail/PM06) | Posting Code 6 - Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 120 | GL [PM07](https://erpref.com/920/Column/Detail/PM07) | Posting Code 7 - Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 121 | GL [PM08](https://erpref.com/920/Column/Detail/PM08) | Posting Code 8 - Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 122 | GL [PM09](https://erpref.com/920/Column/Detail/PM09) | Posting Code 9 - Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 123 | GL [PM10](https://erpref.com/920/Column/Detail/PM10) | Posting Code 10- Managerial Accounting . | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 124 | GL [BCRC](https://erpref.com/920/Column/Detail/BCRC) | Currency Code - Base | String | Generic Edit | 3 | 0 | NULL? | 
|  | 125 | GL [CRRM](https://erpref.com/920/Column/Detail/CRRM) | Currency Mode-Foreign or Domestic Entry | Character | UDC (H00 CY) | 1 | 0 | NULL? | 
|  | 126 | GL [PRGF](https://erpref.com/920/Column/Detail/PRGF) | Purge Flag | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 127 | GL [TXA1](https://erpref.com/920/Column/Detail/TXA1) | Tax Rate/Area | String | Generic Edit | 10 | 0 | NULL? | 
|  | 128 | GL [EXR1](https://erpref.com/920/Column/Detail/EXR1) | Tax Expl Code 1 | String | UDC (00 EX) | 2 | 0 | NULL? | 
|  | 129 | GL [TXITM](https://erpref.com/920/Column/Detail/TXITM) | Tax - Short Item Number | Numeric | Generic Edit | 8 | 0 | NULL? | 
|  | 130 | GL [ACTB](https://erpref.com/920/Column/Detail/ACTB) | Activity-Based Costing Activity Code | String | Generic Edit | 10 | 0 | NULL? | 
|  | 131 | GL [GPF1](https://erpref.com/920/Column/Detail/GPF1) | Inventory Flag | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 132 | GL [ACR](https://erpref.com/920/Column/Detail/ACR) | Amount - Currency | Numeric | Generic Edit | 15 | 2 | NULL? | 
|  | 133 | GL [DLNID](https://erpref.com/920/Column/Detail/DLNID) | DistributionLine Number | Numeric | Generic Edit | 6 | 3 | NULL? | 
|  | 134 | GL [CKNU](https://erpref.com/920/Column/Detail/CKNU) | Receipt Number | String | Generic Edit | 25 | 0 | NULL? | 
|  | 135 | GL [BUPC](https://erpref.com/920/Column/Detail/BUPC) | Burdening Posted Code | Character | Generic Edit | 1 | 0 | NULL? | 
|  | 136 | GL [AHBU](https://erpref.com/920/Column/Detail/AHBU) | Alternate Home Business Unit | String | Generic Edit | 12 | 0 | NULL? | 
|  | 137 | GL [EPGC](https://erpref.com/920/Column/Detail/EPGC) | Employee Pool Grouping Code | String | UDC (00 12) | 3 | 0 | NULL? | 
|  | 138 | GL [JPGC](https://erpref.com/920/Column/Detail/JPGC) | Job Pool Grouping Code | String | UDC (00 12) | 3 | 0 | NULL? | 
|  | 139 | GL [RC5](https://erpref.com/920/Column/Detail/RC5) | File Line Identifier 5.0 | Numeric | Generic Edit | 5 | 0 | NULL? | 
|  | 140 | GL [SFXE](https://erpref.com/920/Column/Detail/SFXE) | Pay Item Extension Number | Numeric | Generic Edit | 2 | 0 | NULL? | 
|  | 141 | GL [OFM](https://erpref.com/920/Column/Detail/OFM) | Auto Offset Method (S Y or B) | Character | Generic Edit | 1 | 0 | NULL? | 

Showing 1 to 141 of 141 entries

| Element | Alias | Description | Sequence | 
|---|---|---|---|

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | DCT | Document Type | Ascending | 
| 2 | DOC | Document (Voucher Invoice etc.) | Ascending | 
| 3 | KCO | Document Company | Ascending | 
| 4 | DGJ | Date - For G/L (and Voucher) - Julian | Descending | 
| 5 | JELN | Journal Entry Line Number | Ascending | 
| 6 | LT | Ledger Types | Ascending | 
| 7 | EXTL | Line Extension Code | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | POST | G/L Posted Code | Ascending | 
| 2 | ICUT | Batch Type | Ascending | 
| 3 | ICU | Batch Number | Ascending | 
| 4 | LT | Ledger Types | Ascending | 
| 5 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 
| 6 | DOC | Document (Voucher Invoice etc.) | Ascending | 
| 7 | KCO | Document Company | Ascending | 
| 8 | DCT | Document Type | Ascending | 
| 9 | JELN | Journal Entry Line Number | Ascending | 
| 10 | EXTL | Line Extension Code | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | RCND | Reconciled Code | Ascending | 
| 2 | AID | Account ID | Ascending | 
| 3 | LT | Ledger Types | Ascending | 
| 4 | DCT | Document Type | Ascending | 
| 5 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | POST | G/L Posted Code | Ascending | 
| 2 | AID | Account ID | Ascending | 
| 3 | LT | Ledger Types | Ascending | 
| 4 | CTRY | Century | Ascending | 
| 5 | FY | Fiscal Year | Ascending | 
| 6 | PN | Period Number - General Ledger | Ascending | 
| 7 | SBL | Subledger - G/L | Ascending | 
| 8 | SBLT | Subledger Type | Ascending | 
| 9 | CRCD | Currency Code - From | Ascending | 
| 10 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | POST | G/L Posted Code | Ascending | 
| 2 | AID | Account ID | Ascending | 
| 3 | LT | Ledger Types | Ascending | 
| 4 | CTRY | Century | Ascending | 
| 5 | FY | Fiscal Year | Ascending | 
| 6 | PN | Period Number - General Ledger | Ascending | 
| 7 | SBL | Subledger - G/L | Ascending | 
| 8 | SBLT | Subledger Type | Ascending | 
| 9 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 
| 10 | ASID | Serial Number | Ascending | 
| 11 | BRE | Batch Rear End Posted Code | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | POST | G/L Posted Code | Ascending | 
| 2 | AID | Account ID | Ascending | 
| 3 | LT | Ledger Types | Ascending | 
| 4 | CTRY | Century | Ascending | 
| 5 | FY | Fiscal Year | Ascending | 
| 6 | PN | Period Number - General Ledger | Ascending | 
| 7 | CRCD | Currency Code - From | Ascending | 
| 8 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | ICUT | Batch Type | Ascending | 
| 2 | ICU | Batch Number | Ascending | 
| 3 | DCT | Document Type | Ascending | 
| 4 | DOC | Document (Voucher Invoice etc.) | Ascending | 
| 5 | KCO | Document Company | Ascending | 
| 6 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | POST | G/L Posted Code | Ascending | 
| 2 | AID | Account ID | Ascending | 
| 3 | LT | Ledger Types | Ascending | 
| 4 | CTRY | Century | Ascending | 
| 5 | FY | Fiscal Year | Ascending | 
| 6 | PN | Period Number - General Ledger | Ascending | 
| 7 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | DCT | Document Type | Ascending | 
| 2 | DOC | Document (Voucher Invoice etc.) | Ascending | 
| 3 | KCO | Document Company | Ascending | 
| 4 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 
| 5 | LT | Ledger Types | Ascending | 
| 6 | EXTL | Line Extension Code | Ascending | 
| 7 | JELN | Journal Entry Line Number | Descending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | DCT | Document Type | Ascending | 
| 2 | EXA | Name - Alpha Explanation | Ascending | 
| 3 | DOC | Document (Voucher Invoice etc.) | Ascending | 
| 4 | KCO | Document Company | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | AID | Account ID | Ascending | 
| 2 | LT | Ledger Types | Ascending | 
| 3 | DGJ | Date - For G/L (and Voucher) - Julian | Descending | 
| 4 | CRCD | Currency Code - From | Ascending | 
| 5 | SBL | Subledger - G/L | Ascending | 
| 6 | SBLT | Subledger Type | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | DCT | Document Type | Ascending | 
| 2 | DOC | Document (Voucher Invoice etc.) | Ascending | 
| 3 | KCO | Document Company | Ascending | 
| 4 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 
| 5 | LT | Ledger Types | Ascending | 
| 6 | EXTL | Line Extension Code | Ascending | 
| 7 | JELN | Journal Entry Line Number | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | ASID | Serial Number | Ascending | 
| 2 | AID | Account ID | Ascending | 
| 3 | LT | Ledger Types | Ascending | 
| 4 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 
| 5 | DCT | Document Type | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | BC | Bill Code | Ascending | 
| 2 | LT | Ledger Types | Ascending | 
| 3 | MCU | Business Unit | Ascending | 
| 4 | OBJ | Object Account | Ascending | 
| 5 | SUB | Subsidiary | Ascending | 
| 6 | SBL | Subledger - G/L | Ascending | 
| 7 | SBLT | Subledger Type | Ascending | 
| 8 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | CO | Company | Ascending | 
| 2 | MCU | Business Unit | Ascending | 
| 3 | SUB | Subsidiary | Ascending | 
| 4 | OBJ | Object Account | Ascending | 
| 5 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 
| 6 | LT | Ledger Types | Ascending | 
| 7 | SBL | Subledger - G/L | Ascending | 
| 8 | SBLT | Subledger Type | Ascending | 
| 9 | POST | G/L Posted Code | Ascending | 
| 10 | DCT | Document Type | Ascending | 
| 11 | AN8 | Address Number | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | POST | G/L Posted Code | Ascending | 
| 2 | LT | Ledger Types | Ascending | 
| 3 | AID | Account ID | Ascending | 
| 4 | DGJ | Date - For G/L (and Voucher) - Julian | Descending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | AID | Account ID | Ascending | 
| 2 | R1 | Reference 1 - JE Voucher Invoice etc. | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | AID | Account ID | Ascending | 
| 2 | CTRY | Century | Ascending | 
| 3 | FY | Fiscal Year | Ascending | 
| 4 | FQ | Fiscal Quarter (Obsolete) | Ascending | 
| 5 | LT | Ledger Types | Ascending | 
| 6 | SBL | Subledger - G/L | Ascending | 
| 7 | SBLT | Subledger Type | Ascending | 
| 8 | CRCD | Currency Code - From | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | POST | G/L Posted Code | Ascending | 
| 2 | ICUT | Batch Type | Ascending | 
| 3 | ICU | Batch Number | Ascending | 
| 4 | LT | Ledger Types | Ascending | 
| 5 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 
| 6 | DOC | Document (Voucher Invoice etc.) | Ascending | 
| 7 | KCO | Document Company | Descending | 
| 8 | DCT | Document Type | Descending | 
| 9 | JELN | Journal Entry Line Number | Ascending | 
| 10 | EXTL | Line Extension Code | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | SBL | Subledger - G/L | Ascending | 
| 2 | SBLT | Subledger Type | Ascending | 
| 3 | LT | Ledger Types | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | AID | Account ID | Ascending | 
| 2 | CTRY | Century | Ascending | 
| 3 | FY | Fiscal Year | Ascending | 
| 4 | FQ | Fiscal Quarter (Obsolete) | Ascending | 
| 5 | LT | Ledger Types | Ascending | 
| 6 | SBLT | Subledger Type | Ascending | 
| 7 | SBL | Subledger - G/L | Ascending | 
| 8 | CRCD | Currency Code - From | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | ICUT | Batch Type | Ascending | 
| 2 | ICU | Batch Number | Ascending | 
| 3 | EXTL | Line Extension Code | Ascending | 
| 4 | POST | G/L Posted Code | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | AID | Account ID | Ascending | 
| 2 | LT | Ledger Types | Ascending | 
| 3 | DGJ | Date - For G/L (and Voucher) - Julian | Ascending | 
| 4 | DCT | Document Type | Ascending | 
| 5 | DOC | Document (Voucher Invoice etc.) | Ascending | 
| 6 | KCO | Document Company | Ascending | 
| 7 | SBL | Subledger - G/L | Ascending | 
| 8 | SBLT | Subledger Type | Ascending | 

| Element | Alias | Description | Sequence | 
|---|---|---|---|
| 1 | DCT | Document Type | Ascending | 
| 2 | DOC | Document (Voucher Invoice etc.) | Ascending | 
| 3 | KCO | Document Company | Ascending | 
| 4 | DGJ | Date - For G/L (and Voucher) - Julian | Descending | 
| 5 | LT | Ledger Types | Ascending | 

- All references to JDE, JD Edwards and Oracle logos are trademarks of Oracle Corporation USA and other territories whilst references to SAP and SAP logo are trademarks of SAP AG in Germany, EU, USA and other territories.
- **No warranty is provided to data provided by this site**. This website is not affiliated with, maintained, authorized, endorsed or sponsored by the Oracle Corporation, SAP AG Company or any of its affiliates.
