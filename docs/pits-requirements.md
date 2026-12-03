# PITS requirements (source baseline)

## Source

- Title: From Hoax to Hash: Designing Verifiable Public Communication as Infrastructure for Public Trust and Voice in Indonesia
- Authors: Amal Khairunnisa et al.
- Page header: BRIN 2026
- Location in source: Appendix A, Table 7 "Full Requirements Table" (page 13 of the PDF)
- Baseline: the "final requirement baseline" of 24 requirements (13 functional, 11 non-functional), as described in Section 5 of the source
- Version: not stated in the PDF (the file name ends in "-3"). Confirm and record the version manually: ______
- Transcribed on 2026-12-02. IDs, wording, types and priorities are reproduced exactly and have not been edited.

## ID notation

IDs are reproduced exactly as in the source (FR-01, NFR-01). The selection document cites them with the system prefix, as PITS-FR-xx and PITS-NFR-xx, following the convention in the NDTP Ecosystem Analysis and Requirements Framework (Section 6.1).

## Functional requirements (13)

| ID | Type | Requirement | Priority |
|---|---|---|---|
| FR-01 | Functional | Provide a web interface for public document verification. | Must |
| FR-02 | Functional | Provide a protected web interface for publisher document registration. | Must |
| FR-03 | Functional | Authenticate publishers through Keycloak before allowing document registration. | Must |
| FR-04 | Functional | Allow authenticated publishers to register documents. | Must |
| FR-05 | Functional | Generate a SHA-256 hash for each registered document. | Must |
| FR-06 | Functional | Store registry records containing document metadata and hash evidence. | Must |
| FR-07 | Functional | Store document-hash evidence on a blockchain ledger. | Must |
| FR-08 | Functional | Allow public verification without requiring authentication. | Must |
| FR-09 | Functional | Compare submitted documents against registered and blockchain-anchored evidence during verification. | Must |
| FR-10 | Functional | Detect document modifications through hash comparison. | Must |
| FR-11 | Functional | Prevent unauthorised document registration. | Must |
| FR-12 | Functional | Display registration and verification results, including available provenance evidence. | Should |
| FR-13 | Functional | Provide a dashboard for viewing registered document records. | Should |

## Non-functional requirements (11)

| ID | Type | Requirement | Priority |
|---|---|---|---|
| NFR-01 | Non-functional | Use cryptographic hashing to provide document-integrity verification. | Must |
| NFR-02 | Non-functional | Not modify or interpret submitted document content; submitted content is used only to generate cryptographic evidence. | Must |
| NFR-03 | Non-functional | Maintain consistency between registry evidence and blockchain-anchored evidence so that the two records can be cross-checked. | Must |
| NFR-04 | Non-functional | Enforce authentication and role-based access control for protected registration functionality. | Must |
| NFR-05 | Non-functional | Maintain traceability between registered documents, registry records, and blockchain transactions. | Must |
| NFR-06 | Non-functional | Be deployable within a controlled proof-of-concept environment without requiring production infrastructure. | Must |
| NFR-07 | Non-functional | Be containerised using Docker to support consistent and reproducible deployment and testing environments. | Should |
| NFR-08 | Non-functional | Maintain separation between presentation, business logic, authentication, storage, and blockchain components. | Should |
| NFR-09 | Non-functional | Provide clear and understandable verification results for technical and non-technical users. | Should |
| NFR-10 | Non-functional | Provide a consistent and usable web interface for public users and publishers. | Should |
| NFR-11 | Non-functional | Support maintainability through documented architecture, version control, and modular system design. | Should |

## Counts

| Type | Must | Should | Total |
|---|---|---|---|
| Functional | 11 (FR-01 to FR-11) | 2 (FR-12, FR-13) | 13 |
| Non-functional | 6 (NFR-01 to NFR-06) | 5 (NFR-07 to NFR-11) | 11 |
| Total | 17 | 7 | 24 |

## Requirement IDs referenced in the selection document (Chapters 2 to 4)

| ID | Referenced in | Exists in source |
|---|---|---|
| FR-05 | 2.3; 3.4 (EC-01) | Yes |
| FR-06 | 2.3 | Yes |
| FR-07 | 2.3; 3.4 (EC-02) | Yes |
| FR-08 | 2.3; 3.4 (EC-03) | Yes |
| FR-09 | 2.3; 3.4 (EC-02); 4.2.1 (C-02) | Yes |
| FR-10 | 2.3; 3.4 (EC-01) | Yes |
| FR-11 | 2.3; 3.4 (EC-06) | Yes |
| FR-12 | 2.3 | Yes |
| FR-01 to FR-11 | 3.4 (EC-07) | Yes (all eleven) |
| NFR-01 | 2.3; 3.4 (EC-01); 4.2.1 (C-01) | Yes |
| NFR-03 | 2.3; 3.4 (EC-04); 4.2.1 (C-02) | Yes |
| NFR-04 | 2.3; 3.4 (EC-06) | Yes |
| NFR-05 | 2.3; 3.4 (EC-05) | Yes |
| NFR-08 | 2.3; 4.2.1 (C-06) | Yes |
| NFR-11 | 2.3; 4.2.1 (C-06) | Yes |

Not referenced individually: FR-01 to FR-04 (only through the EC-07 range), FR-13, NFR-02, NFR-06, NFR-07, NFR-09, NFR-10.