# Data Flow & In-Memory Pipeline Specification
## SupraPDF Studio — Zero-Exfiltration & Transient Data Architecture
### Secure In-Memory Document Stream Processing & Atomic File Lifecycle

**Document Identifier:** ARCH-DATA-1.0.0  
**Version:** 1.0.0 "Verdant"  
**Publication Date:** October 2026  
**Author / Chief Architect:** Juan Cortés  
**Status:** Architecture Baseline  

---

## 1. Architectural Principles of In-Memory Processing

To guarantee enterprise compliance with corporate data protection standards and zero-exfiltration policies, **SupraPDF Studio** implements an in-memory document stream architecture governed by three core principles:

1. **In-Memory Transformation Pipeline:** Document manipulation (page merging, splitting, rasterization, cryptographic ciphering, and redaction) is performed in primary volatile memory (`RAM` / `io.BytesIO`) using compiled C++ buffers (`fitz.Document`, `pikepdf.Pdf`).
2. **Zero Disk-Leakage Policy:** The application does not write unencrypted, intermediate plaintext streams to generic operating system temporary directories (`%TEMP%` or `%TMP%`). Where transient buffering is required by underlying C libraries, files are isolated in memory-mapped handles or cleaned immediately upon process closure.
3. **Atomic Destination Persistence:** When exporting processed artifacts, files are written atomically to ensure data integrity, preventing corrupt, incomplete, or partially written files in the event of an abrupt system power loss.

---

## 2. End-to-End Document Data Flow Diagram

The diagram below illustrates the complete lifecycle of document bytes: from user ingestion through memory buffers, transformation engines, metadata scrubbers, and atomic disk persistence.

```mermaid
flowchart TD
    subgraph StorageIn ["1. Ingestion Layer (Local Disk)"]
        SourceFile["Source Documents (*.pdf, *.docx, *.xlsx, *.png)\n[Encrypted or Plaintext on NTFS/ReFS]"]
    end

    subgraph MemoryBuffer ["2. Volatile RAM Processing Layer (In-Memory Streams)"]
        StreamReader["File Stream Reader\n(Direct read into memory buffer / io.BytesIO)"]
        
        subgraph EngineMemory ["Active Document Objects in RAM"]
            FitzDoc["PyMuPDF Document Instance\n(fitz.open stream in C memory)"]
            PikeDoc["pikepdf Object Tree\n(QPDF memory model)"]
            PillowBuffer["Pillow Image Buffer\n(Raw RGBA/RGB byte array)"]
        end

        subgraph TransformationPhase ["In-Memory Transformations"]
            MergeOps["Page Tree Concatenation & Deduplication"]
            CompressOps["DCT Downsampling & Stream FlateDecode"]
            SecurityOps["AES-256 Block Ciphering & Key Derivation"]
            RedactOps["Destructive Byte Purge & Vector Burning"]
            ConvertOps["Office XML Parsing & Table Reconstruction"]
        end

        subgraph ScrubbingPhase ["Sanitization & Privacy Layer"]
            MetadataScrubber["Metadata Scrubber (auto_scrub_metadata)\n• Clears /Author, /Creator, /Producer\n• Removes /ModDate & /CreationDate\n• Purges XML Metadata Packet (XMP)"]
        end
    end

    subgraph StorageOut ["3. Atomic Persistence Layer (Destination Disk)"]
        AtomicWriter["Atomic File Writer\n(Write to temp target in same volume: .tmp)"]
        AtomicReplace["Atomic Rename / Replace\n(os.replace -> TargetFilename.pdf)"]
        FinalArtifact[("Clean Destination File\n[Downloads / User Configured Path]")]
        HistoryAudit[("SQLite Audit Transaction\n(%APPDATA%/SupraPDF_Studio/history.db)")]
    end

    %% Flow Connections
    SourceFile -->|"Read bytes (rb)"| StreamReader
    StreamReader --> FitzDoc & PikeDoc & PillowBuffer
    
    FitzDoc --> RedactOps & ConvertOps
    PikeDoc --> MergeOps & CompressOps & SecurityOps
    PillowBuffer --> CompressOps & ConvertOps

    MergeOps & CompressOps & SecurityOps & RedactOps & ConvertOps --> MetadataScrubber
    MetadataScrubber -->|"Serialized bytes (wb)"| AtomicWriter
    AtomicWriter -->|"Verify file closure & integrity"| AtomicReplace
    AtomicReplace --> FinalArtifact
    AtomicReplace -->|"Commit metadata & byte delta"| HistoryAudit
```

---

## 3. Transient Memory & Lifecycle State Machine

The document state machine ensures that document buffers remain strictly in memory and are systematically closed or unmapped as soon as the active tool panel completes its processing:

```mermaid
stateDiagram-v2
    [*] --> Ingested: User drops file or selects via dialog
    
    state Ingested {
        [*] --> ValidatingHeader
        ValidatingHeader --> MemoryMapping: Valid PDF/Office Header (magic bytes)
        ValidatingHeader --> Rejected: Invalid format or corrupt stream
    }

    state MemoryMapping {
        [*] --> ObjectTreeConstructed: pikepdf.Pdf.open / fitz.open(stream)
        ObjectTreeConstructed --> WorkerThreadAllocated: QThread dispatched
    }

    state Processing {
        [*] --> Transforming
        Transforming --> SanitizingMetadata: auto_scrub_metadata enabled
        Transforming --> OutputReady: scrubbing bypassed
        SanitizingMetadata --> OutputReady
    }

    state Persistence {
        [*] --> WritingTempStream
        WritingTempStream --> AtomicRenaming: File flush complete
        AtomicRenaming --> CommittedToDisk: Target file locked & replaced
    }

    Ingested --> Processing: Parameters submitted
    Processing --> Persistence: Export triggered
    Persistence --> PipelineHandoff: User continues flow in next tool
    Persistence --> Disposed: Operation complete or panel reset

    PipelineHandoff --> MemoryMapping: Re-ingest output file
    Disposed --> [*]: RAM buffer garbage collected
    Rejected --> [*]: Error logged to UI
```

---

## 4. Metadata Scrubbing & Zero-Exfiltration Guarantee

To prevent corporate identity leaks and tracking metadata from persisting in published documents, the system incorporates an automated forensic sanitizer (`auto_scrub_metadata`):

```mermaid
flowchart LR
    subgraph DirtyPDF ["Incoming / Processed PDF Stream"]
        AuthorField["/Author: 'John Doe, Legal Counsel'"]
        CreatorField["/Creator: 'Microsoft Word for Office 365'"]
        ProducerField["/Producer: 'macOS Version 14.5 Quartz PDF'"]
        DatesField["/CreationDate & /ModDate timestamps"]
        XMPTree["Embedded XMP Packet (UUIDs, Workstation IDs)"]
    end

    subgraph ScrubbingEngine ["Forensic Sanitizer (pikepdf / fitz)"]
        ClearDict["Clear /Info Dictionary entries"]
        DeleteXMP["Delete /Metadata object stream"]
        ResetDocID["Regenerate pseudo-random Document ID tuple"]
    end

    subgraph CleanPDF ["Sanitized Export Stream"]
        EmptyInfo["/Info: << /Producer 'SupraPDF Studio v1.0.0' >>"]
        ZeroXMP["XMP Metadata: Purged (0 bytes)"]
        NeutralID["Clean Deterministic Identifiers"]
    end

    DirtyPDF --> ClearDict & DeleteXMP & ResetDocID
    ClearDict & DeleteXMP & ResetDocID --> CleanPDF
```

---

## 5. Failure Recovery & Atomic Write Assurance

When writing documents to disk, file corruption can occur if the host system crashes, loses power, or runs out of disk space during `write()`. SupraPDF Studio implements atomic replace semantics:

1. **Temporary File Creation:** The output stream is written to a hidden sibling file within the destination folder:
   $$\text{target\_path}.\text{tmp\_uuid}$$
2. **Buffer Flush & Sync:** The stream is fully flushed (`flush()`) and OS-level file buffers are synchronized (`os.fsync()`).
3. **Atomic Replacement (`os.replace`):** The temporary file replaces the destination path atomically. On Windows NTFS/ReFS filesystems, `os.replace` maps to `MoveFileExW` with `MOVEFILE_REPLACE_EXISTING`, ensuring that the destination path is either completely replaced or remains untouched.
4. **Cleanup on Failure:** If an unhandled exception occurs prior to atomic replacement, a `try...finally` block immediately unlinks the temporary `.tmp` file, leaving zero orphaned fragments on disk.
