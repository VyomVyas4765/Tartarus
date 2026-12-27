---
title: File Carving
slug: file-carving
tags: [steganography, forensics, file-carving, beginner]
---

# File Carving

## What Is File Carving?

File carving is a technique used to recover files directly from raw binary data. Unlike conventional file recovery methods, it does not depend on filenames or filesystem metadata. It is commonly used in digital forensics, data recovery and Capture the Flag (CTF) challenges. It can also help identify files hidden inside other files that appear normal when opened.

## How It Works

Different file formats have recognizable byte signatures, sometimes called magic bytes. A file carving tool scans binary data to identify these signatures. For example, `50 4B 03 04` is the hexadecimal signature of a ZIP local file header.

After finding a possible signature, the tool determines the candidate file boundaries using format-specific information, such as headers, file sizes or end markers. The identified data is then extracted and checked to determine whether it forms a valid file.

For example, an image may contain an embedded ZIP archive that is not visible when the image is opened normally. File carving can help locate and recover this archive, as illustrated below.

```text
        Image containing an embedded file
+----------------+----------------+-----------+
| Original image | ZIP archive    | Other data|
| data           | (hidden file)  |           |
+----------------+----------------+-----------+
                 ^                ^
             Start offset      End boundary
                        |
                  File carving
                        |
                        v
                 +-------------+
                 | Recovered   |
                 | archive.zip |
                 +-------------+
```

The carving tool identifies the embedded archive's signature and determines its boundaries before extracting and validating the recovered file.

## Detection Methods

Several tools can be used for file carving:

- **Hex editors:** Allow manual inspection of binary data and file signatures.
- **Binwalk:** Detects and can extract files embedded within other files.
- **Foremost:** Recovers files using known signatures and file structures.
- **PhotoRec:** Recovers files without relying on filesystem metadata.

## Limitations

File carving does not always guarantee successful recovery.

- False-positive signatures may lead to incorrect file identification.
- Fragmented or corrupted files can be difficult to recover.
- Incomplete recovery may produce unusable files.
- Original filenames and directory structures may be lost.

A detected signature alone does not prove that a complete and valid file is present.

## Finding It with Tartarus

The integration of Binwalk and Foremost is planned under issue #193.

The analyzer will detect and extract files embedded within uploaded images. Extraction must be performed safely, with limits on extracted data size, file count and recursion depth to prevent excessive resource usage.

## References

- [Binwalk](https://github.com/ReFirmLabs/binwalk)
- [Foremost](https://foremost.sourceforge.net/)
- [PhotoRec](https://www.cgsecurity.org/wiki/PhotoRec)
- [Tartarus Issue #193](https://github.com/opencodeiiita/Tartarus/issues/193)